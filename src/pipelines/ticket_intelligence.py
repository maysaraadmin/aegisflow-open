"""
Week 1: Unified Ticket Intelligence Pipeline
100% open source implementation
"""
import asyncio
from datetime import datetime, timedelta
from typing import List, Dict, Any
import pandas as pd
import logging

from ..connectors import (
    jira_client,
    zendesk_client,
    zoho_client,
    minio_client,
    postgres_client,
    redis_client
)
from ..models.unified_ticket import UnifiedTicket
from ..ai.simple_ai import ai_manager
from ..ai.anomaly_detection import AnomalyDetector
from ..ai.text_summarization import TextSummarizer
from ..ai.guardrails import AIGuardrails
from ..utils.idempotency import IdempotencyManager
from ..utils.monitoring import MetricsCollector
from ..storage.cache_manager import CacheManager
from ..config.settings import settings


class OpenSourceTicketPipeline:
    """Open source implementation of ticket intelligence"""
    
    def __init__(self):
        self.logger = logging.getLogger("pipeline.ticket_intelligence")
        self.metrics = MetricsCollector()
        self.idempotency = IdempotencyManager()
        self.cache = CacheManager()
        self.minio = minio_client.MinioManager()
        self.db = postgres_client.PostgresManager()
        self.redis = redis_client.RedisManager()
        
        # AI components
        self.ai_manager = ai_manager
        self.anomaly_detector = AnomalyDetector()
        self.text_summarizer = TextSummarizer()
        self.guardrails = AIGuardrails()
        
        # Source connectors
        self.sources = {
            "jira": jira_client.JiraClient(),
            "zendesk": zendesk_client.ZendeskClient(),
            "zoho": zoho_client.ZohoClient()
        }
    
    async def extract_tickets(self, days_back: int = 7) -> Dict[str, List]:
        """Extract tickets from all sources with idempotency"""
        since_date = datetime.utcnow() - timedelta(days=days_back)
        
        extracted = {}
        
        for source_name, client in self.sources.items():
            cache_key = f"extract_{source_name}_{since_date.date()}"
            
            # Check cache first
            cached = self.cache.get(cache_key)
            if cached:
                extracted[source_name] = cached
                self.metrics.increment(f"tickets.cached.{source_name}")
                self.logger.info(f"Using cached tickets for {source_name}")
                continue
            
            # Extract with idempotency
            try:
                tickets = await self.idempotency.execute(
                    operation=f"extract_{source_name}",
                    entity_id=f"tickets_{since_date.date()}",
                    func=client.get_tickets_since,
                    since_date=since_date
                )
                
                extracted[source_name] = tickets
                self.cache.set(cache_key, tickets, ttl=3600)  # 1 hour
                self.metrics.increment(f"tickets.extracted.{source_name}", len(tickets))
                self.logger.info(f"Extracted {len(tickets)} tickets from {source_name}")
                
            except Exception as e:
                self.metrics.increment(f"tickets.error.{source_name}")
                self.logger.error(f"Error extracting from {source_name}: {e}")
                extracted[source_name] = []
        
        return extracted
    
    def normalize_tickets(self, raw_tickets: Dict[str, List]) -> List[UnifiedTicket]:
        """Normalize tickets from all sources to unified schema"""
        unified_tickets = []
        
        for source_name, tickets in raw_tickets.items():
            for ticket in tickets:
                try:
                    if source_name == "jira":
                        unified = UnifiedTicket.from_jira(ticket)
                    elif source_name == "zendesk":
                        unified = UnifiedTicket.from_zendesk(ticket)
                    elif source_name == "zoho":
                        unified = UnifiedTicket.from_zoho(ticket)
                    else:
                        continue
                    
                    # Validate with guardrails
                    is_valid, issues = self.guardrails.validate_ticket_content(unified.dict())
                    if not is_valid:
                        self.logger.warning(f"Ticket validation failed: {issues}")
                        continue
                    
                    unified_tickets.append(unified)
                    
                except Exception as e:
                    self.metrics.increment("tickets.normalization_error")
                    self.logger.error(f"Normalization error: {e}")
        
        self.logger.info(f"Normalized {len(unified_tickets)} tickets")
        return unified_tickets
    
    def enrich_with_ai(self, tickets: List[UnifiedTicket]) -> List[UnifiedTicket]:
        """Enrich tickets with AI-generated tags and summaries"""
        if not settings.AI_ENRICHMENT_ENABLED:
            self.logger.info("AI enrichment is disabled")
            return tickets
        
        enriched = []
        
        for ticket in tickets:
            try:
                # Generate tags using local model
                text_for_ai = f"{ticket.title}\n\n{ticket.description}"
                tags = self.ai_manager.generate_tags(text_for_ai)
                
                # Validate tags
                is_valid, issues = self.guardrails.validate_tags(tags)
                if is_valid:
                    ticket.tags = tags
                else:
                    self.logger.warning(f"Tag validation failed: {issues}")
                    ticket.tags = ["general"]
                
                # Generate summary if description is long
                if len(ticket.description) > 500:
                    summary = self.text_summarizer.summarize_text(ticket.description)
                    ticket.summary = summary
                
                # Calculate priority score
                ticket.priority_score = self._calculate_priority_score(ticket)
                
                enriched.append(ticket)
                
            except Exception as e:
                self.logger.error(f"AI enrichment error: {e}")
                # Keep ticket without AI enrichment
                enriched.append(ticket)
        
        self.logger.info(f"AI enriched {len(enriched)} tickets")
        return enriched
    
    def _calculate_priority_score(self, ticket: UnifiedTicket) -> float:
        """Calculate priority score based on multiple factors"""
        score = 0.0
        
        # Source-based scoring
        source_weights = {"zendesk": 1.0, "jira": 0.8, "zoho": 0.6}
        score += source_weights.get(ticket.source, 0.5)
        
        # Tag-based scoring
        urgent_tags = {"critical", "blocker", "urgent", "security"}
        if any(tag in urgent_tags for tag in ticket.tags):
            score += 1.0
        
        # Length-based (longer might be more complex)
        if len(ticket.description) > 1000:
            score += 0.5
        
        # Age-based (older tickets get higher priority)
        if ticket.created_at:
            age_days = (datetime.utcnow() - ticket.created_at).days
            score += min(age_days * 0.1, 1.0)  # Max 1.0 for age
        
        return min(score, 5.0)  # Normalize to 0-5 scale
    
    async def detect_anomalies(self, tickets: List[UnifiedTicket]) -> List[Dict]:
        """Detect anomalous tickets using local AI"""
        if not settings.ANOMALY_DETECTION_ENABLED:
            self.logger.info("Anomaly detection is disabled")
            return []
        
        if not tickets:
            return []
        
        try:
            # Convert to dict for AI processing
            ticket_dicts = [ticket.dict() for ticket in tickets]
            
            # Multiple anomaly detection methods
            statistical_anomalies = self.anomaly_detector.detect_statistical_anomalies(ticket_dicts)
            cluster_anomalies = self.anomaly_detector.detect_cluster_anomalies(ticket_dicts)
            temporal_anomalies = self.anomaly_detector.detect_temporal_anomalies(ticket_dicts)
            
            # Combine results
            all_anomalies = self.anomaly_detector.combine_anomaly_results(
                statistical_anomalies, cluster_anomalies, temporal_anomalies
            )
            
            self.metrics.increment("anomalies.detected", len(all_anomalies))
            self.logger.info(f"Detected {len(all_anomalies)} anomalies")
            return all_anomalies
            
        except Exception as e:
            self.logger.error(f"Anomaly detection error: {e}")
            return []
    
    def generate_weekly_digest(self, tickets: List[UnifiedTicket], 
                              anomalies: List[Dict]) -> Dict:
        """Generate weekly digest report"""
        if not tickets:
            return {"error": "No tickets to analyze"}
        
        try:
            # Create summary statistics
            df = pd.DataFrame([t.dict() for t in tickets])
            
            digest = {
                "period": {
                    "start": (datetime.utcnow() - timedelta(days=7)).isoformat(),
                    "end": datetime.utcnow().isoformat()
                },
                "summary": {
                    "total_tickets": len(tickets),
                    "by_source": df["source"].value_counts().to_dict(),
                    "by_tag": self._count_tags(tickets),
                    "by_priority": df["priority"].value_counts().to_dict() 
                                   if "priority" in df.columns else {}
                },
                "top_issues": self._get_top_issues(tickets),
                "anomalies": {
                    "count": len(anomalies),
                    "examples": anomalies[:5]  # Top 5 anomalies
                },
                "trends": self._identify_trends(tickets),
                "executive_summary": self.text_summarizer.generate_executive_summary(tickets),
                "generated_at": datetime.utcnow().isoformat()
            }
            
            return digest
            
        except Exception as e:
            self.logger.error(f"Digest generation error: {e}")
            return {"error": str(e)}
    
    def _count_tags(self, tickets: List[UnifiedTicket]) -> Dict:
        """Count tag frequencies"""
        tag_counts = {}
        for ticket in tickets:
            for tag in ticket.tags:
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        return dict(sorted(tag_counts.items(), key=lambda x: x[1], reverse=True))
    
    def _get_top_issues(self, tickets: List[UnifiedTicket], limit: int = 10) -> List:
        """Get top issues by priority score"""
        sorted_tickets = sorted(tickets, key=lambda x: x.priority_score, reverse=True)
        return [
            {
                "id": t.ticket_id,
                "title": t.title,
                "source": t.source,
                "priority_score": t.priority_score,
                "tags": t.tags[:3]
            }
            for t in sorted_tickets[:limit]
        ]
    
    def _identify_trends(self, tickets: List[UnifiedTicket]) -> Dict:
        """Identify trends across tickets"""
        if not tickets:
            return {}
        
        try:
            # Simple trend detection
            df = pd.DataFrame([t.dict() for t in tickets])
            df['created_date'] = pd.to_datetime(df['created_at']).dt.date
            
            trends = {
                "daily_volume": df.groupby('created_date').size().to_dict(),
                "common_keywords": self._extract_keywords(" ".join(df['title'].tolist())),
                "rising_issues": self._detect_rising_issues(df)
            }
            
            return trends
            
        except Exception as e:
            self.logger.error(f"Trend identification error: {e}")
            return {}
    
    def _extract_keywords(self, text: str, top_n: int = 20) -> List[str]:
        """Extract common keywords using simple frequency analysis"""
        try:
            from collections import Counter
            import re
            
            # Simple word extraction
            words = re.findall(r'\b[a-zA-Z]{4,}\b', text.lower())
            stop_words = {"this", "that", "with", "from", "have", "when", "what", "will", "your", "they", "been", "said"}
            
            filtered = [w for w in words if w not in stop_words]
            return [word for word, _ in Counter(filtered).most_common(top_n)]
        except Exception as e:
            self.logger.error(f"Keyword extraction error: {e}")
            return []
    
    def _detect_rising_issues(self, df: pd.DataFrame) -> List[Dict]:
        """Detect issues with increasing frequency"""
        try:
            if 'created_date' not in df.columns or 'tags' not in df.columns:
                return []
            
            # Flatten tags and count by date
            tag_data = []
            for _, row in df.iterrows():
                for tag in row['tags']:
                    tag_data.append({
                        'date': row['created_date'],
                        'tag': tag
                    })
            
            if not tag_data:
                return []
            
            tag_df = pd.DataFrame(tag_data)
            tag_counts = tag_df.groupby(['date', 'tag']).size().unstack(fill_value=0)
            
            # Calculate 3-day moving average
            moving_avg = tag_counts.rolling(window=3, min_periods=1).mean()
            
            # Find tags with increasing trend
            rising_tags = []
            for tag in moving_avg.columns:
                if len(moving_avg[tag]) >= 3:
                    # Check if last value is 20% higher than first
                    first_val = moving_avg[tag].iloc[0]
                    last_val = moving_avg[tag].iloc[-1]
                    
                    if first_val > 0 and last_val / first_val > 1.2:
                        rising_tags.append({
                            "tag": tag,
                            "growth_percent": ((last_val - first_val) / first_val) * 100,
                            "current_volume": last_val
                        })
            
            return sorted(rising_tags, key=lambda x: x["growth_percent"], reverse=True)[:5]
            
        except Exception as e:
            self.logger.error(f"Rising issues detection error: {e}")
            return []
    
    async def run_pipeline(self) -> Dict[str, Any]:
        """Main pipeline execution method"""
        start_time = datetime.utcnow()
        
        try:
            self.logger.info("Starting ticket intelligence pipeline")
            self.metrics.increment("pipeline.runs")
            
            # 1. Extract tickets from all sources
            self.logger.info("Step 1: Extracting tickets...")
            raw_tickets = await self.extract_tickets(days_back=7)
            
            # 2. Store raw data in MinIO
            self.logger.info("Step 2: Storing raw data...")
            for source, tickets in raw_tickets.items():
                if tickets:
                    self.minio.store_ticket_data(source, tickets)
            
            # 3. Normalize to unified schema
            self.logger.info("Step 3: Normalizing tickets...")
            unified_tickets = self.normalize_tickets(raw_tickets)
            
            # 4. Enrich with AI
            self.logger.info("Step 4: Enriching with AI...")
            enriched_tickets = self.enrich_with_ai(unified_tickets)
            
            # 5. Store in PostgreSQL
            self.logger.info("Step 5: Storing in database...")
            await self.db.store_tickets([t.dict() for t in enriched_tickets])
            
            # 6. Detect anomalies
            self.logger.info("Step 6: Detecting anomalies...")
            anomalies = await self.detect_anomalies(enriched_tickets)
            
            # 7. Store anomalies
            if anomalies:
                await self.db.store_anomalies(anomalies)
            
            # 8. Generate weekly digest
            self.logger.info("Step 7: Generating digest...")
            digest = self.generate_weekly_digest(enriched_tickets, anomalies)
            
            # 9. Store digest in MinIO
            digest_path = f"digests/weekly/{start_time.date()}.json"
            self.minio.upload_json("tickets-processed", digest_path, digest)
            
            # 10. Write back tags to source systems (if configured)
            if settings.WRITE_BACK_ENABLED:
                self.logger.info("Step 8: Writing back tags...")
                await self._write_back_tags(enriched_tickets)
            
            # Calculate metrics
            duration = (datetime.utcnow() - start_time).total_seconds()
            self.metrics.timing("pipeline.duration", duration)
            
            result = {
                "status": "success",
                "tickets_processed": len(enriched_tickets),
                "anomalies_detected": len(anomalies),
                "duration_seconds": duration,
                "digest_url": self.minio.generate_presigned_url(
                    "tickets-processed", digest_path
                ),
                "timestamp": datetime.utcnow().isoformat()
            }
            
            self.metrics.increment("pipeline.success")
            self.logger.info(f"Pipeline completed successfully in {duration:.2f}s")
            return result
            
        except Exception as e:
            self.metrics.increment("pipeline.error")
            self.logger.error(f"Pipeline error: {e}")
            
            return {
                "status": "error",
                "error": str(e),
                "timestamp": datetime.utcnow().isoformat()
            }
    
    async def _write_back_tags(self, tickets: List[UnifiedTicket]):
        """Write back AI-generated tags to source systems"""
        for ticket in tickets:
            try:
                if ticket.source == "jira" and ticket.tags:
                    await self.sources["jira"].update_issue(
                        ticket.source_id,
                        {"labels": ticket.tags[:3]}
                    )
                elif ticket.source == "zendesk" and ticket.tags:
                    await self.sources["zendesk"].update_ticket(
                        int(ticket.source_id),
                        {"tags": ticket.tags[:3]}
                    )
            except Exception as e:
                self.logger.error(f"Write-back error for {ticket.ticket_id}: {e}")
