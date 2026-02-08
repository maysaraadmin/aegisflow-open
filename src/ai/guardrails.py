"""
AI guardrails and safety checks for ticket processing
"""
import re
from typing import List, Dict, Optional, Tuple
import logging


class AIGuardrails:
    """Safety and quality checks for AI-generated content"""
    
    def __init__(self):
        self.logger = logging.getLogger("ai.guardrails")
        
        # Sensitive information patterns
        self.sensitive_patterns = {
            'email': r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',
            'phone': r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b',
            'ssn': r'\b\d{3}-\d{2}-\d{4}\b',
            'credit_card': r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b',
            'api_key': r'\b[A-Za-z0-9]{32,}\b',
            'password': r'\b(?=.*[A-Za-z])(?=.*\d)[A-Za-z\d]{8,}\b',
            'ip_address': r'\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b'
        }
        
        # Toxic/harmful content patterns
        self.toxic_patterns = [
            r'\b(hate|kill|harm|violence|threat)\b',
            r'\b(curse|swear|profanity)\b',
            r'\b(discriminat|racist|sexist)\b'
        ]
        
        # Quality thresholds
        self.min_text_length = 10
        self.max_text_length = 10000
        self.max_tags_per_ticket = 10
    
    def sanitize_text(self, text: str) -> str:
        """Sanitize text by removing sensitive information"""
        if not text:
            return text
        
        try:
            sanitized = text
            
            # Remove sensitive information
            for pattern_type, pattern in self.sensitive_patterns.items():
                if pattern_type in ['email', 'phone', 'ssn', 'credit_card', 'api_key']:
                    sanitized = re.sub(pattern, f'[REDACTED_{pattern_type.upper()}]', sanitized, flags=re.IGNORECASE)
                elif pattern_type == 'ip_address':
                    sanitized = re.sub(pattern, '[REDACTED_IP]', sanitized)
            
            # Remove excessive whitespace
            sanitized = re.sub(r'\s+', ' ', sanitized).strip()
            
            return sanitized
            
        except Exception as e:
            self.logger.error(f"Text sanitization error: {e}")
            return text
    
    def validate_ticket_content(self, ticket: Dict) -> Tuple[bool, List[str]]:
        """Validate ticket content for quality and safety"""
        issues = []
        
        try:
            # Check required fields
            if not ticket.get('title'):
                issues.append("Missing title")
            elif len(ticket['title']) < self.min_text_length:
                issues.append("Title too short")
            elif len(ticket['title']) > 500:
                issues.append("Title too long")
            
            if not ticket.get('description'):
                issues.append("Missing description")
            elif len(ticket['description']) < self.min_text_length:
                issues.append("Description too short")
            elif len(ticket['description']) > self.max_text_length:
                issues.append("Description too long")
            
            # Check for toxic content
            title = ticket.get('title', '')
            description = ticket.get('description', '')
            combined_text = f"{title} {description}".lower()
            
            for pattern in self.toxic_patterns:
                if re.search(pattern, combined_text):
                    issues.append("Potentially harmful content detected")
                    break
            
            # Check tags
            tags = ticket.get('tags', [])
            if len(tags) > self.max_tags_per_ticket:
                issues.append(f"Too many tags ({len(tags)} > {self.max_tags_per_ticket})")
            
            # Check for valid source
            valid_sources = ['jira', 'zendesk', 'zoho']
            if ticket.get('source') not in valid_sources:
                issues.append(f"Invalid source: {ticket.get('source')}")
            
            return len(issues) == 0, issues
            
        except Exception as e:
            self.logger.error(f"Ticket validation error: {e}")
            return False, ["Validation error occurred"]
    
    def validate_ai_output(self, content: str, content_type: str = "text") -> Tuple[bool, List[str]]:
        """Validate AI-generated content"""
        issues = []
        
        try:
            if not content:
                issues.append("Empty content")
                return False, issues
            
            # Length checks
            if len(content) < self.min_text_length:
                issues.append("Content too short")
            
            if content_type == "summary" and len(content) > 500:
                issues.append("Summary too long")
            elif content_type == "tags" and len(content.split(',')) > 5:
                issues.append("Too many tags generated")
            
            # Check for repetitive content
            words = content.split()
            if len(words) > 10:
                unique_words = set(words)
                repetition_ratio = len(unique_words) / len(words)
                if repetition_ratio < 0.3:
                    issues.append("Highly repetitive content")
            
            # Check for placeholder content
            placeholders = ['...', 'N/A', 'None', 'null', 'undefined']
            if any(placeholder in content for placeholder in placeholders):
                issues.append("Contains placeholder content")
            
            return len(issues) == 0, issues
            
        except Exception as e:
            self.logger.error(f"AI output validation error: {e}")
            return False, ["Validation error occurred"]
    
    def filter_sensitive_data(self, data: Dict) -> Dict:
        """Filter sensitive data from dictionary"""
        filtered = data.copy()
        
        try:
            # Remove or redact sensitive fields
            sensitive_fields = ['password', 'token', 'key', 'secret', 'credential']
            
            for key in list(filtered.keys()):
                key_lower = key.lower()
                if any(sensitive in key_lower for sensitive in sensitive_fields):
                    filtered[key] = '[REDACTED]'
                elif isinstance(filtered[key], str):
                    filtered[key] = self.sanitize_text(filtered[key])
            
            # Handle nested dictionaries
            for key, value in filtered.items():
                if isinstance(value, dict):
                    filtered[key] = self.filter_sensitive_data(value)
                elif isinstance(value, list):
                    filtered[key] = [
                        self.filter_sensitive_data(item) if isinstance(item, dict) 
                        else self.sanitize_text(item) if isinstance(item, str)
                        else item
                        for item in value
                    ]
            
            return filtered
            
        except Exception as e:
            self.logger.error(f"Sensitive data filtering error: {e}")
            return data
    
    def check_content_safety(self, text: str) -> Tuple[bool, float]:
        """Check content safety score (0-1, higher is safer)"""
        if not text:
            return True, 1.0
        
        try:
            safety_score = 1.0
            text_lower = text.lower()
            
            # Check for sensitive information
            for pattern_type, pattern in self.sensitive_patterns.items():
                matches = re.findall(pattern, text, re.IGNORECASE)
                if matches:
                    safety_score -= 0.1 * len(matches)
            
            # Check for toxic content
            for pattern in self.toxic_patterns:
                if re.search(pattern, text_lower):
                    safety_score -= 0.2
            
            # Check for unusual patterns
            if len(text) < 10:
                safety_score -= 0.1
            
            # Ensure score is between 0 and 1
            safety_score = max(0.0, min(1.0, safety_score))
            
            return safety_score > 0.7, safety_score
            
        except Exception as e:
            self.logger.error(f"Content safety check error: {e}")
            return True, 1.0
    
    def validate_tags(self, tags: List[str]) -> Tuple[bool, List[str]]:
        """Validate generated tags"""
        issues = []
        
        try:
            if not tags:
                issues.append("No tags generated")
                return False, issues
            
            if len(tags) > self.max_tags_per_ticket:
                issues.append(f"Too many tags: {len(tags)}")
            
            # Check tag quality
            for tag in tags:
                if len(tag) < 2:
                    issues.append(f"Tag too short: {tag}")
                elif len(tag) > 50:
                    issues.append(f"Tag too long: {tag}")
                elif not re.match(r'^[a-zA-Z0-9\-_\s]+$', tag):
                    issues.append(f"Invalid tag format: {tag}")
            
            # Check for duplicates
            if len(tags) != len(set(tags)):
                issues.append("Duplicate tags found")
            
            return len(issues) == 0, issues
            
        except Exception as e:
            self.logger.error(f"Tag validation error: {e}")
            return False, ["Tag validation error"]
