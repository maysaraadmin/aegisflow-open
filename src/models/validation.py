"""
Validation utilities for data models
"""
from typing import List, Dict, Any
from pydantic import ValidationError


class ValidationError(Exception):
    """Custom validation error"""
    pass


def validate_ticket_data(ticket_data: Dict) -> List[str]:
    """Validate ticket data and return list of errors"""
    errors = []
    
    # Required fields
    required_fields = ["ticket_id", "source", "title", "description"]
    for field in required_fields:
        if field not in ticket_data or not ticket_data[field]:
            errors.append(f"Missing required field: {field}")
    
    # Validate source
    valid_sources = ["jira", "zendesk", "zoho"]
    if ticket_data.get("source") not in valid_sources:
        errors.append(f"Invalid source: {ticket_data.get('source')}")
    
    # Validate dates
    date_fields = ["created_at", "updated_at", "resolved_at"]
    for field in date_fields:
        if field in ticket_data and ticket_data[field]:
            try:
                if isinstance(ticket_data[field], str):
                    datetime.fromisoformat(ticket_data[field].replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                errors.append(f"Invalid date format for {field}")
    
    return errors


def validate_finance_data(finance_data: Dict) -> List[str]:
    """Validate finance record data and return list of errors"""
    errors = []
    
    # Required fields
    required_fields = ["record_id", "source", "transaction_type", "amount", "description"]
    for field in required_fields:
        if field not in finance_data or not finance_data[field]:
            errors.append(f"Missing required field: {field}")
    
    # Validate amount
    if "amount" in finance_data:
        try:
            amount = float(finance_data["amount"])
            if amount < 0:
                errors.append("Amount cannot be negative")
        except (ValueError, TypeError):
            errors.append("Invalid amount format")
    
    # Validate transaction type
    valid_types = ["income", "expense", "transfer"]
    if finance_data.get("transaction_type") not in valid_types:
        errors.append(f"Invalid transaction type: {finance_data.get('transaction_type')}")
    
    return errors


def sanitize_text(text: str, max_length: int = 10000) -> str:
    """Sanitize text input"""
    if not text:
        return ""
    
    # Remove null bytes and control characters
    text = "".join(char for char in text if ord(char) >= 32 or char in "\n\r\t")
    
    # Truncate if too long
    if len(text) > max_length:
        text = text[:max_length] + "..."
    
    return text.strip()


def validate_email(email: str) -> bool:
    """Basic email validation"""
    if not email:
        return False
    
    email = email.strip()
    if "@" not in email or "." not in email:
        return False
    
    parts = email.split("@")
    if len(parts) != 2 or not parts[0] or not parts[1]:
        return False
    
    return True
