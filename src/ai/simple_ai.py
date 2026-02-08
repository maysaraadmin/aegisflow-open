"""
Simple AI manager for basic functionality without heavy dependencies
"""
from typing import List, Dict, Any
import re
from collections import Counter


class SimpleAIManager:
    """Simple AI manager for basic functionality"""
    
    def __init__(self):
        self.models_loaded = False
        self.taxonomy = [
            "bug", "feature-request", "billing-issue", 
            "account-access", "performance", "security",
            "data-issue", "integration-error", "ui-ux"
        ]
        
    def load_models(self):
        """Load models (placeholder for now)"""
        self.models_loaded = True
        print("Simple AI models loaded successfully")
    
    def generate_tags(self, text: str, threshold: float = 0.7) -> List[str]:
        """Generate tags using simple keyword matching"""
        self.load_models()
        
        if not text or len(text.strip()) < 10:
            return ["untagged"]
        
        text_lower = text.lower()
        tags = []
        
        # Simple keyword matching
        keyword_map = {
            "bug": ["bug", "error", "crash", "broken", "not working", "issue"],
            "feature-request": ["feature", "enhancement", "improvement", "add", "new"],
            "billing-issue": ["billing", "payment", "invoice", "charge", "cost"],
            "account-access": ["login", "access", "password", "account", "authentication"],
            "performance": ["slow", "performance", "lag", "timeout", "speed"],
            "security": ["security", "vulnerability", "hack", "unauthorized", "permission"],
            "data-issue": ["data", "missing", "incorrect", "corrupt", "sync"],
            "integration-error": ["integration", "api", "connection", "third-party"],
            "ui-ux": ["ui", "ux", "interface", "design", "usability"]
        }
        
        for tag, keywords in keyword_map.items():
            if any(keyword in text_lower for keyword in keywords):
                tags.append(tag)
        
        return tags[:3] if tags else ["general"]
    
    def summarize_text(self, text: str, max_length: int = 150) -> str:
        """Simple text summarization"""
        self.load_models()
        
        if len(text) < 100:
            return text
        
        # Simple extractive summarization
        sentences = re.split(r'[.!?]+', text)
        sentences = [s.strip() for s in sentences if s.strip()]
        
        if len(sentences) <= 2:
            return text
        
        # Return first few sentences as summary
        summary = '. '.join(sentences[:2])
        if len(summary) > max_length:
            summary = summary[:max_length-3] + "..."
        
        return summary
    
    def detect_anomalies(self, tickets: List[Dict]) -> List[Dict]:
        """Simple anomaly detection based on heuristics"""
        self.load_models()
        
        if not tickets:
            return []
        
        anomalies = []
        
        for ticket in tickets:
            anomaly_score = 0.0
            reasons = []
            
            text = f"{ticket.get('title', '')} {ticket.get('description', '')}"
            
            # Check for unusual length
            if len(text) > 2000:
                anomaly_score += 0.3
                reasons.append("unusually long description")
            
            # Check for urgency markers
            urgent_words = ["urgent", "asap", "critical", "blocker", "emergency"]
            if any(word in text.lower() for word in urgent_words):
                anomaly_score += 0.2
                reasons.append("contains urgency markers")
            
            # Check for error patterns
            error_patterns = ["stack trace", "exception", "fatal error", "system crash"]
            if any(pattern in text.lower() for pattern in error_patterns):
                anomaly_score += 0.4
                reasons.append("contains technical error details")
            
            # Mark as anomaly if score is high
            if anomaly_score >= 0.5:
                ticket_copy = ticket.copy()
                ticket_copy['anomaly_score'] = anomaly_score
                ticket_copy['anomaly_reason'] = ", ".join(reasons) if reasons else "pattern deviation"
                anomalies.append(ticket_copy)
        
        return anomalies
    
    def generate_taxonomy(self, tickets: List[Dict]) -> Dict[str, List[str]]:
        """Generate simple taxonomy from tickets"""
        self.load_models()
        
        if not tickets:
            return {}
        
        # Count tags
        all_tags = []
        for ticket in tickets:
            text = f"{ticket.get('title', '')} {ticket.get('description', '')}"
            tags = self.generate_tags(text)
            all_tags.extend(tags)
        
        # Create simple taxonomy
        tag_counts = Counter(all_tags)
        taxonomy = {}
        
        for tag, count in tag_counts.most_common(10):
            if count > 1:  # Only include tags that appear more than once
                taxonomy[tag] = [tag]
        
        return taxonomy


# Create singleton instance
ai_manager = SimpleAIManager()
