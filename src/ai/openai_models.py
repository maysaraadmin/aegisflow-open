"""
Open Source AI models for ticket processing
Uses Hugging Face transformers running locally
"""
import os
from typing import List, Dict, Any
import numpy as np
from transformers import (
    pipeline,
    AutoTokenizer,
    AutoModelForSequenceClassification,
    AutoModelForSeq2SeqLM
)
from sentence_transformers import SentenceTransformer
import torch
import logging

from ..config.settings import settings


class LocalAIManager:
    """Manager for local open-source AI models"""
    
    def __init__(self):
        self.logger = logging.getLogger("ai.local")
        
        # Device configuration
        device_setting = settings.AI_DEVICE.lower()
        if device_setting == "cuda" and torch.cuda.is_available():
            self.device = torch.device("cuda")
        elif device_setting == "cpu":
            self.device = torch.device("cpu")
        else:
            self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        self.logger.info(f"Using AI device: {self.device}")
        
        self.models_loaded = False
        self.taxonomy = [
            "bug", "feature-request", "billing-issue", 
            "account-access", "performance", "security",
            "data-issue", "integration-error", "ui-ux"
        ]
        
        # Model cache directory
        self.cache_dir = settings.AI_MODEL_CACHE_DIR
        os.makedirs(self.cache_dir, exist_ok=True)
    
    def load_models(self):
        """Load all models on first use"""
        if self.models_loaded:
            return
            
        self.logger.info("Loading local AI models...")
        
        try:
            # 1. Zero-shot classifier for tagging
            self.classifier = pipeline(
                "zero-shot-classification",
                model="facebook/bart-large-mnli",  # Apache 2.0
                device=0 if self.device.type == "cuda" else -1,
                cache_dir=self.cache_dir
            )
            
            # 2. Text summarization
            self.summarizer = pipeline(
                "summarization",
                model="google/pegasus-xsum",  # Apache 2.0
                device=0 if self.device.type == "cuda" else -1,
                cache_dir=self.cache_dir
            )
            
            # 3. Embeddings for similarity
            self.embedder = SentenceTransformer(
                "all-MiniLM-L6-v2",  # Apache 2.0
                device=str(self.device),
                cache_folder=self.cache_dir
            )
            
            # 4. Anomaly detection model
            self.anomaly_tokenizer = AutoTokenizer.from_pretrained(
                "microsoft/deberta-v3-base",  # MIT
                cache_dir=self.cache_dir
            )
            self.anomaly_model = AutoModelForSequenceClassification.from_pretrained(
                "microsoft/deberta-v3-base",
                num_labels=2,
                cache_dir=self.cache_dir
            ).to(self.device)
            
            self.models_loaded = True
            self.logger.info("Models loaded successfully")
            
        except Exception as e:
            self.logger.error(f"Error loading models: {e}")
            raise
    
    def generate_tags(self, text: str, threshold: float = 0.7) -> List[str]:
        """Generate tags using zero-shot classification"""
        self.load_models()
        
        if not text or len(text.strip()) < 10:
            return ["untagged"]
        
        try:
            # Truncate text if too long
            if len(text) > 1024:
                text = text[:1024] + "..."
            
            result = self.classifier(
                text,
                candidate_labels=self.taxonomy,
                multi_label=True,
                hypothesis_template="This text is about {}."
            )
            
            # Filter by confidence threshold
            tags = [
                label for label, score in zip(result['labels'], result['scores'])
                if score >= threshold
            ]
            
            return tags[:3] if tags else ["general"]
            
        except Exception as e:
            self.logger.error(f"Tagging error: {e}")
            return ["error"]
    
    def summarize_text(self, text: str, max_length: int = 150) -> str:
        """Summarize ticket descriptions"""
        self.load_models()
        
        if len(text) < 100:
            return text
        
        try:
            # Truncate if too long for model
            if len(text) > 1024:
                text = text[:1024] + "..."
            
            summary = self.summarizer(
                text,
                max_length=max_length,
                min_length=30,
                do_sample=False
            )
            return summary[0]['summary_text']
        except Exception as e:
            self.logger.error(f"Summarization error: {e}")
            return text[:200] + "..."
    
    def detect_anomalies(self, tickets: List[Dict]) -> List[Dict]:
        """Detect anomalous tickets using embeddings and clustering"""
        self.load_models()
        
        if not tickets:
            return []
        
        try:
            # Extract text features
            texts = [f"{t.get('title', '')} {t.get('description', '')}" 
                    for t in tickets]
            
            # Filter out empty texts
            valid_indices = [i for i, text in enumerate(texts) if text.strip()]
            valid_texts = [texts[i] for i in valid_indices]
            
            if not valid_texts:
                return []
            
            # Create embeddings
            embeddings = self.embedder.encode(valid_texts, show_progress_bar=False)
            
            # Use isolation forest for anomaly detection
            from sklearn.ensemble import IsolationForest
            
            clf = IsolationForest(contamination=0.1, random_state=42)
            predictions = clf.fit_predict(embeddings)
            
            # Mark anomalies (-1 = anomaly, 1 = normal)
            anomalies = []
            for i, (valid_idx, pred) in enumerate(zip(valid_indices, predictions)):
                if pred == -1:
                    ticket = tickets[valid_idx].copy()
                    ticket['anomaly_score'] = float(clf.score_samples([embeddings[i]])[0])
                    ticket['anomaly_reason'] = self._explain_anomaly(ticket)
                    anomalies.append(ticket)
            
            self.logger.info(f"Detected {len(anomalies)} anomalies out of {len(tickets)} tickets")
            return anomalies
            
        except Exception as e:
            self.logger.error(f"Anomaly detection error: {e}")
            return []
    
    def _explain_anomaly(self, ticket: Dict) -> str:
        """Generate human-readable explanation for anomaly"""
        reasons = []
        
        # Check for common anomaly patterns
        text = f"{ticket.get('title', '')} {ticket.get('description', '')}"
        text_lower = text.lower()
        
        if len(text) > 1000:
            reasons.append("unusually long description")
        
        if 'error' in text_lower and 'stack trace' in text_lower:
            reasons.append("contains detailed error stack trace")
        
        if any(word in text_lower for word in ['urgent', 'asap', 'critical', 'blocker']):
            reasons.append("contains urgency markers")
        
        # Check for unusual tag combinations
        tags = ticket.get('tags', [])
        if len(tags) > 5:
            reasons.append("many tags assigned")
        
        if 'security' in tags and 'bug' in tags:
            reasons.append("security bug combination")
        
        return ", ".join(reasons) if reasons else "pattern deviation"
    
    def generate_taxonomy(self, tickets: List[Dict]) -> Dict[str, List[str]]:
        """Generate hierarchical taxonomy from ticket clusters"""
        self.load_models()
        
        if not tickets:
            return {}
        
        try:
            # Extract and embed ticket texts
            texts = [f"{t.get('title', '')}: {t.get('description', '')[:500]}" 
                    for t in tickets]
            
            # Filter out empty texts
            valid_texts = [text for text in texts if text.strip()]
            
            if len(valid_texts) < 5:
                return {"general": ["all tickets"]}
            
            embeddings = self.embedder.encode(valid_texts, show_progress_bar=False)
            
            # Perform clustering
            from sklearn.cluster import KMeans
            n_clusters = min(10, len(valid_texts) // 5)
            
            if n_clusters < 2:
                return {"general": ["all tickets"]}
            
            kmeans = KMeans(n_clusters=n_clusters, random_state=42)
            clusters = kmeans.fit_predict(embeddings)
            
            # Generate cluster labels using most common tags
            taxonomy = {}
            for cluster_id in range(n_clusters):
                cluster_indices = [i for i, cluster in enumerate(clusters) if cluster == cluster_id]
                cluster_tickets = [tickets[i] for i in cluster_indices]
                
                if cluster_tickets:
                    # Get most frequent tags in cluster
                    all_tags = []
                    for ticket in cluster_tickets:
                        tags = self.generate_tags(
                            f"{ticket.get('title', '')} {ticket.get('description', '')}"
                        )
                        all_tags.extend(tags)
                    
                    from collections import Counter
                    top_tags = [tag for tag, _ in Counter(all_tags).most_common(3)]
                    
                    cluster_name = f"cluster_{cluster_id}"
                    if top_tags:
                        cluster_name = top_tags[0]
                    
                    taxonomy[cluster_name] = top_tags
            
            return taxonomy
            
        except Exception as e:
            self.logger.error(f"Taxonomy generation error: {e}")
            return {"error": ["taxonomy generation failed"]}
    
    def calculate_similarity(self, text1: str, text2: str) -> float:
        """Calculate similarity between two texts"""
        self.load_models()
        
        try:
            embeddings = self.embedder.encode([text1, text2])
            from sklearn.metrics.pairwise import cosine_similarity
            similarity = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
            return float(similarity)
        except Exception as e:
            self.logger.error(f"Similarity calculation error: {e}")
            return 0.0
    
    def find_similar_tickets(self, query_ticket: Dict, candidate_tickets: List[Dict], 
                            top_k: int = 5) -> List[Dict]:
        """Find most similar tickets to a query ticket"""
        self.load_models()
        
        if not candidate_tickets:
            return []
        
        try:
            query_text = f"{query_ticket.get('title', '')} {query_ticket.get('description', '')}"
            candidate_texts = [
                f"{t.get('title', '')} {t.get('description', '')}" 
                for t in candidate_tickets
            ]
            
            # Create embeddings
            all_texts = [query_text] + candidate_texts
            embeddings = self.embedder.encode(all_texts, show_progress_bar=False)
            
            query_embedding = embeddings[0:1]
            candidate_embeddings = embeddings[1:]
            
            # Calculate similarities
            from sklearn.metrics.pairwise import cosine_similarity
            similarities = cosine_similarity(query_embedding, candidate_embeddings)[0]
            
            # Get top-k most similar
            top_indices = np.argsort(similarities)[::-1][:top_k]
            
            similar_tickets = []
            for idx in top_indices:
                ticket = candidate_tickets[idx].copy()
                ticket['similarity_score'] = float(similarities[idx])
                similar_tickets.append(ticket)
            
            return similar_tickets
            
        except Exception as e:
            self.logger.error(f"Similar ticket search error: {e}")
            return []


# Singleton instance
ai_manager = LocalAIManager()
