"""
General utility functions and helpers
"""
import json
import uuid
from datetime import datetime
from typing import Any, Dict, List, Optional, Union
import logging
import hashlib
import re


def generate_uuid() -> str:
    """Generate a UUID string"""
    return str(uuid.uuid4())


def serialize_datetime(obj: Any) -> str:
    """Serialize datetime objects to JSON"""
    if isinstance(obj, datetime):
        return obj.isoformat()
    raise TypeError(f"Object of type {type(obj)} is not JSON serializable")


def safe_json_dumps(obj: Any, indent: int = 2) -> str:
    """Safely serialize object to JSON"""
    try:
        return json.dumps(obj, indent=indent, default=serialize_datetime)
    except Exception as e:
        logging.error(f"JSON serialization error: {e}")
        return json.dumps({"error": "Serialization failed"})


def safe_json_loads(json_str: str) -> Any:
    """Safely parse JSON string"""
    try:
        return json.loads(json_str)
    except Exception as e:
        logging.error(f"JSON parsing error: {e}")
        return None


def generate_hash(text: str, algorithm: str = "md5") -> str:
    """Generate hash of text"""
    try:
        if algorithm.lower() == "md5":
            return hashlib.md5(text.encode()).hexdigest()
        elif algorithm.lower() == "sha256":
            return hashlib.sha256(text.encode()).hexdigest()
        else:
            raise ValueError(f"Unsupported hash algorithm: {algorithm}")
    except Exception as e:
        logging.error(f"Hash generation error: {e}")
        return ""


def truncate_text(text: str, max_length: int = 100, suffix: str = "...") -> str:
    """Truncate text to specified length"""
    if not text or len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix


def clean_text(text: str) -> str:
    """Clean and normalize text"""
    if not text:
        return ""
    
    # Remove extra whitespace
    text = re.sub(r'\s+', ' ', text)
    
    # Remove control characters
    text = ''.join(char for char in text if ord(char) >= 32 or char in '\n\r\t')
    
    # Strip whitespace
    text = text.strip()
    
    return text


def extract_emails(text: str) -> List[str]:
    """Extract email addresses from text"""
    pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    return re.findall(pattern, text)


def extract_urls(text: str) -> List[str]:
    """Extract URLs from text"""
    pattern = r'https?://(?:[-\w.])+(?:[:\d]+)?(?:/(?:[\w/_.])*(?:\?(?:[\w&=%.])*)?(?:#(?:\w*))?)?'
    return re.findall(pattern, text)


def format_file_size(size_bytes: int) -> str:
    """Format file size in human readable format"""
    if size_bytes == 0:
        return "0 B"
    
    size_names = ["B", "KB", "MB", "GB", "TB"]
    i = 0
    while size_bytes >= 1024 and i < len(size_names) - 1:
        size_bytes /= 1024.0
        i += 1
    
    return f"{size_bytes:.1f} {size_names[i]}"


def format_duration(seconds: float) -> str:
    """Format duration in human readable format"""
    if seconds < 60:
        return f"{seconds:.1f}s"
    elif seconds < 3600:
        minutes = seconds / 60
        return f"{minutes:.1f}m"
    else:
        hours = seconds / 3600
        return f"{hours:.1f}h"


def parse_duration(duration_str: str) -> float:
    """Parse duration string to seconds"""
    pattern = r'(\d+\.?\d*)([smh])'
    match = re.match(pattern, duration_str.lower())
    
    if not match:
        return 0.0
    
    value = float(match.group(1))
    unit = match.group(2)
    
    if unit == 's':
        return value
    elif unit == 'm':
        return value * 60
    elif unit == 'h':
        return value * 3600
    
    return 0.0


def flatten_dict(d: Dict, parent_key: str = '', sep: str = '.') -> Dict:
    """Flatten nested dictionary"""
    items = []
    
    for k, v in d.items():
        new_key = f"{parent_key}{sep}{k}" if parent_key else k
        
        if isinstance(v, dict):
            items.extend(flatten_dict(v, new_key, sep=sep).items())
        else:
            items.append((new_key, v))
    
    return dict(items)


def unflatten_dict(d: Dict, sep: str = '.') -> Dict:
    """Unflatten dictionary"""
    result = {}
    
    for key, value in d.items():
        parts = key.split(sep)
        current = result
        
        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]
        
        current[parts[-1]] = value
    
    return result


def merge_dicts(*dicts: Dict) -> Dict:
    """Merge multiple dictionaries"""
    result = {}
    
    for d in dicts:
        if isinstance(d, dict):
            result.update(d)
    
    return result


def chunk_list(lst: List, chunk_size: int) -> List[List]:
    """Split list into chunks"""
    chunks = []
    
    for i in range(0, len(lst), chunk_size):
        chunks.append(lst[i:i + chunk_size])
    
    return chunks


def remove_duplicates(lst: List) -> List:
    """Remove duplicates from list while preserving order"""
    seen = set()
    result = []
    
    for item in lst:
        if item not in seen:
            seen.add(item)
            result.append(item)
    
    return result


def deep_get(d: Dict, keys: str, default: Any = None) -> Any:
    """Get value from nested dictionary using dot notation"""
    keys = keys.split('.')
    current = d
    
    try:
        for key in keys:
            current = current[key]
        return current
    except (KeyError, TypeError):
        return default


def deep_set(d: Dict, keys: str, value: Any) -> None:
    """Set value in nested dictionary using dot notation"""
    keys = keys.split('.')
    current = d
    
    for key in keys[:-1]:
        if key not in current:
            current[key] = {}
        current = current[key]
    
    current[keys[-1]] = value


def is_valid_json(json_str: str) -> bool:
    """Check if string is valid JSON"""
    try:
        json.loads(json_str)
        return True
    except (ValueError, TypeError):
        return False


def normalize_text(text: str) -> str:
    """Normalize text (lowercase, remove accents, etc.)"""
    if not text:
        return ""
    
    # Convert to lowercase
    text = text.lower()
    
    # Remove accents (simplified)
    import unicodedata
    text = unicodedata.normalize('NFKD', text)
    text = ''.join(c for c in text if not unicodedata.combining(c))
    
    # Remove special characters except spaces
    text = re.sub(r'[^a-z0-9\s]', '', text)
    
    # Remove extra spaces
    text = re.sub(r'\s+', ' ', text).strip()
    
    return text


def calculate_similarity(text1: str, text2: str) -> float:
    """Calculate simple text similarity using Jaccard similarity"""
    if not text1 or not text2:
        return 0.0
    
    # Tokenize
    words1 = set(normalize_text(text1).split())
    words2 = set(normalize_text(text2).split())
    
    # Calculate Jaccard similarity
    intersection = words1.intersection(words2)
    union = words1.union(words2)
    
    if not union:
        return 0.0
    
    return len(intersection) / len(union)


def get_env_var(name: str, default: Any = None, cast_type: type = str) -> Any:
    """Get environment variable with type casting"""
    import os
    
    value = os.getenv(name, default)
    
    if value is None:
        return default
    
    try:
        if cast_type == bool:
            return value.lower() in ('true', '1', 'yes', 'on')
        elif cast_type == int:
            return int(value)
        elif cast_type == float:
            return float(value)
        elif cast_type == list:
            return [item.strip() for item in value.split(',')]
        else:
            return cast_type(value)
    except (ValueError, TypeError):
        logging.warning(f"Failed to cast env var {name} to {cast_type}")
        return default


def retry_on_failure(max_attempts: int = 3, delay: float = 1.0):
    """Simple retry decorator"""
    def decorator(func):
        def wrapper(*args, **kwargs):
            last_exception = None
            
            for attempt in range(max_attempts):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    last_exception = e
                    if attempt < max_attempts - 1:
                        import time
                        time.sleep(delay)
            
            raise last_exception
        
        return wrapper
    return decorator


def validate_date_string(date_str: str, format: str = "%Y-%m-%d") -> bool:
    """Validate date string format"""
    try:
        datetime.strptime(date_str, format)
        return True
    except ValueError:
        return False


def get_current_timestamp() -> str:
    """Get current timestamp in ISO format"""
    return datetime.utcnow().isoformat()


def mask_sensitive_info(text: str, mask_char: str = "*") -> str:
    """Mask sensitive information in text"""
    # Mask emails
    text = re.sub(r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b', 
                   lambda m: mask_char * len(m.group()), text)
    
    # Mask phone numbers
    text = re.sub(r'\b\d{3}[-.]?\d{3}[-.]?\d{4}\b', 
                   lambda m: mask_char * len(m.group()), text)
    
    # Mask credit cards
    text = re.sub(r'\b\d{4}[-\s]?\d{4}[-\s]?\d{4}[-\s]?\d{4}\b', 
                   lambda m: mask_char * len(m.group()), text)
    
    return text
