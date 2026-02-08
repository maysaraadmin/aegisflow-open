"""
Text summarization utilities for ticket processing
"""
from typing import List, Dict, Optional
import logging
from transformers import pipeline
import torch

from ..config.settings import settings


class TextSummarizer:
    """Text summarization using local models"""
    
    def __init__(self):
        self.logger = logging.getLogger("ai.summarizer")
        self.summarizer = None
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    
    def load_model(self):
        """Load the summarization model"""
        if self.summarizer is not None:
            return
        
        try:
            self.summarizer = pipeline(
                "summarization",
                model="google/pegasus-xsum",
                device=0 if self.device.type == "cuda" else -1,
                cache_dir=settings.AI_MODEL_CACHE_DIR
            )
            self.logger.info("Summarization model loaded")
        except Exception as e:
            self.logger.error(f"Failed to load summarization model: {e}")
            raise
    
    def summarize_text(self, text: str, max_length: int = 150, min_length: int = 30) -> str:
        """Summarize a single text"""
        if not text or len(text.strip()) < 50:
            return text
        
        self.load_model()
        
        try:
            # Truncate if too long
            if len(text) > 1024:
                text = text[:1024] + "..."
            
            summary = self.summarizer(
                text,
                max_length=max_length,
                min_length=min_length,
                do_sample=False
            )
            return summary[0]['summary_text']
        except Exception as e:
            self.logger.error(f"Summarization error: {e}")
            return text[:200] + "..."
    
    def summarize_tickets_batch(self, tickets: List[Dict], max_length: int = 100) -> List[Dict]:
        """Summarize multiple tickets in batch"""
        summarized = []
        
        for ticket in tickets:
            try:
                description = ticket.get('description', '')
                if len(description) > 500:  # Only summarize long descriptions
                    summary = self.summarize_text(description, max_length)
                    ticket_copy = ticket.copy()
                    ticket_copy['summary'] = summary
                    summarized.append(ticket_copy)
                else:
                    ticket_copy = ticket.copy()
                    ticket_copy['summary'] = description
                    summarized.append(ticket_copy)
            except Exception as e:
                self.logger.error(f"Error summarizing ticket: {e}")
                summarized.append(ticket)
        
        return summarized
    
    def extract_key_points(self, text: str, num_points: int = 5) -> List[str]:
        """Extract key points from text (simplified extractive summarization)"""
        if not text:
            return []
        
        try:
            # Simple extractive summarization based on sentence importance
            sentences = text.split('. ')
            
            # Filter out very short sentences
            sentences = [s.strip() for s in sentences if len(s.strip()) > 20]
            
            if len(sentences) <= num_points:
                return sentences
            
            # Simple scoring based on length and keywords
            keywords = ['error', 'issue', 'problem', 'bug', 'urgent', 'critical', 'fail']
            
            scored_sentences = []
            for sentence in sentences:
                score = len(sentence)  # Longer sentences might be more important
                
                # Bonus for keywords
                for keyword in keywords:
                    if keyword.lower() in sentence.lower():
                        score += 20
                
                scored_sentences.append((sentence, score))
            
            # Sort by score and take top sentences
            scored_sentences.sort(key=lambda x: x[1], reverse=True)
            key_points = [s[0] for s in scored_sentences[:num_points]]
            
            return key_points
            
        except Exception as e:
            self.logger.error(f"Key point extraction error: {e}")
            return []
    
    def generate_executive_summary(self, tickets: List[Dict]) -> str:
        """Generate an executive summary of multiple tickets"""
        if not tickets:
            return "No tickets to summarize."
        
        try:
            # Collect key information
            total_tickets = len(tickets)
            
            # Count by status
            status_counts = {}
            priority_counts = {}
            source_counts = {}
            
            for ticket in tickets:
                status = ticket.get('status', 'unknown')
                priority = ticket.get('priority', 'unknown')
                source = ticket.get('source', 'unknown')
                
                status_counts[status] = status_counts.get(status, 0) + 1
                priority_counts[priority] = priority_counts.get(priority, 0) + 1
                source_counts[source] = source_counts.get(source, 0) + 1
            
            # Get top issues by priority
            sorted_tickets = sorted(
                tickets, 
                key=lambda x: x.get('priority_score', 0), 
                reverse=True
            )
            top_issues = sorted_tickets[:3]
            
            # Build summary
            summary_parts = []
            summary_parts.append(f"Analysis of {total_tickets} tickets:")
            
            # Status breakdown
            if status_counts:
                status_summary = ", ".join([f"{count} {status}" for status, count in status_counts.items()])
                summary_parts.append(f"Status: {status_summary}")
            
            # Priority breakdown
            if priority_counts:
                priority_summary = ", ".join([f"{count} {priority}" for priority, count in priority_counts.items()])
                summary_parts.append(f"Priority: {priority_summary}")
            
            # Source breakdown
            if source_counts:
                source_summary = ", ".join([f"{count} from {source}" for source, count in source_counts.items()])
                summary_parts.append(f"Sources: {source_summary}")
            
            # Top issues
            if top_issues:
                summary_parts.append("\nTop Issues:")
                for i, ticket in enumerate(top_issues, 1):
                    title = ticket.get('title', 'No title')[:50]
                    summary_parts.append(f"{i}. {title}...")
            
            return "\n".join(summary_parts)
            
        except Exception as e:
            self.logger.error(f"Executive summary generation error: {e}")
            return f"Summary generation failed for {len(tickets)} tickets."
