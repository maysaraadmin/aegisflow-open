"""
Security utilities for AegisFlow
"""
import hashlib
import hmac
import secrets
from typing import Optional, Dict, Any
import logging
import re
from datetime import datetime, timedelta


class SecurityManager:
    """Security utilities and helpers"""
    
    def __init__(self):
        self.logger = logging.getLogger("utils.security")
    
    def generate_api_key(self, length: int = 32) -> str:
        """Generate a secure API key"""
        return secrets.token_urlsafe(length)
    
    def hash_password(self, password: str, salt: Optional[str] = None) -> tuple:
        """Hash password with salt"""
        if salt is None:
            salt = secrets.token_hex(16)
        
        password_hash = hashlib.pbkdf2_hmac(
            'sha256',
            password.encode('utf-8'),
            salt.encode('utf-8'),
            100000  # iterations
        )
        
        return password_hash.hex(), salt
    
    def verify_password(self, password: str, stored_hash: str, salt: str) -> bool:
        """Verify password against stored hash"""
        password_hash, _ = self.hash_password(password, salt)
        return hmac.compare_digest(password_hash, stored_hash)
    
    def sanitize_input(self, text: str) -> str:
        """Sanitize user input"""
        if not text:
            return ""
        
        # Remove potential XSS
        text = re.sub(r'<script.*?>.*?</script>', '', text, flags=re.IGNORECASE | re.DOTALL)
        text = re.sub(r'<.*?>', '', text)
        
        # Remove SQL injection patterns
        sql_patterns = [
            r'(?i)\b(union|select|insert|update|delete|drop|create|alter|exec|execute)\b',
            r'(?i)(\'|\'\'|;|--|\/\*|\*\/)',
            r'(?i)(or|and)\s+\d+\s*=\s*\d+',
            r'(?i)(or|and)\s+\'\w+\'\s*=\s*\'\w+\''
        ]
        
        for pattern in sql_patterns:
            text = re.sub(pattern, '', text)
        
        # Limit length
        text = text[:10000]
        
        return text.strip()
    
    def validate_email(self, email: str) -> bool:
        """Validate email format"""
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))
    
    def validate_url(self, url: str) -> bool:
        """Validate URL format"""
        pattern = r'^https?:\/\/(www\.)?[-a-zA-Z0-9@:%._\+~#=]{1,256}\.[a-zA-Z0-9()]{1,6}\b([-a-zA-Z0-9()@:%_\+.~#?&//=]*)$'
        return bool(re.match(pattern, url))
    
    def encrypt_sensitive_data(self, data: str, key: str) -> str:
        """Simple encryption for sensitive data (for demo purposes)"""
        # In production, use proper encryption like Fernet
        from cryptography.fernet import Fernet
        
        try:
            f = Fernet(key.encode())
            encrypted_data = f.encrypt(data.encode())
            return encrypted_data.decode()
        except ImportError:
            self.logger.warning("cryptography not installed, using simple encoding")
            # Fallback to simple encoding (not secure for production)
            encoded = data.encode()
            return encoded.hex()
        except Exception as e:
            self.logger.error(f"Encryption error: {e}")
            return data
    
    def decrypt_sensitive_data(self, encrypted_data: str, key: str) -> str:
        """Decrypt sensitive data"""
        # In production, use proper decryption
        from cryptography.fernet import Fernet
        
        try:
            f = Fernet(key.encode())
            decrypted_data = f.decrypt(encrypted_data.encode())
            return decrypted_data.decode()
        except ImportError:
            self.logger.warning("cryptography not installed, using simple decoding")
            # Fallback to simple decoding (not secure for production)
            return bytes.fromhex(encrypted_data).decode()
        except Exception as e:
            self.logger.error(f"Decryption error: {e}")
            return encrypted_data
    
    def generate_session_token(self, user_id: str, expires_in_hours: int = 24) -> Dict[str, Any]:
        """Generate a session token"""
        expires_at = datetime.utcnow() + timedelta(hours=expires_in_hours)
        token_data = {
            "user_id": user_id,
            "token": secrets.token_urlsafe(32),
            "expires_at": expires_at.isoformat(),
            "created_at": datetime.utcnow().isoformat()
        }
        
        return token_data
    
    def validate_session_token(self, token_data: Dict[str, Any]) -> bool:
        """Validate session token"""
        try:
            expires_at = datetime.fromisoformat(token_data["expires_at"])
            return datetime.utcnow() < expires_at
        except (KeyError, ValueError):
            return False
    
    def mask_sensitive_data(self, data: str, mask_char: str = "*", visible_chars: int = 4) -> str:
        """Mask sensitive data showing only first and last few characters"""
        if len(data) <= visible_chars * 2:
            return mask_char * len(data)
        
        return data[:visible_chars] + mask_char * (len(data) - visible_chars * 2) + data[-visible_chars:]
    
    def check_rate_limit(self, identifier: str, max_requests: int, time_window_minutes: int) -> bool:
        """Check if rate limit is exceeded (simplified implementation)"""
        # In production, use Redis or database for tracking
        # This is a simplified in-memory version
        
        if not hasattr(self, '_rate_limits'):
            self._rate_limits = {}
        
        now = datetime.utcnow()
        key = f"{identifier}:{now.strftime('%Y-%m-%d %H:%M')}"
        
        if key not in self._rate_limits:
            self._rate_limits[key] = 0
        
        self._rate_limits[key] += 1
        
        # Clean old entries
        cutoff_time = now - timedelta(minutes=time_window_minutes)
        self._rate_limits = {
            k: v for k, v in self._rate_limits.items()
            if datetime.strptime(k.split(':')[1], '%Y-%m-%d %H:%M') > cutoff_time
        }
        
        return self._rate_limits[key] <= max_requests
    
    def audit_log(self, action: str, user_id: str, resource: str, details: Dict[str, Any] = None):
        """Log security audit events"""
        audit_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "action": action,
            "user_id": user_id,
            "resource": resource,
            "details": details or {},
            "ip_address": "unknown"  # Would be populated from request
        }
        
        self.logger.info(f"AUDIT: {audit_entry}")
        
        # In production, store in secure audit log system
        return audit_entry
    
    def generate_csrf_token(self) -> str:
        """Generate CSRF token"""
        return secrets.token_urlsafe(32)
    
    def validate_csrf_token(self, token: str, expected_token: str) -> bool:
        """Validate CSRF token"""
        return hmac.compare_digest(token, expected_token)
    
    def check_permission(self, user_permissions: list, required_permission: str) -> bool:
        """Check if user has required permission"""
        return required_permission in user_permissions
    
    def sanitize_filename(self, filename: str) -> str:
        """Sanitize filename to prevent path traversal"""
        # Remove path separators
        filename = filename.replace('..', '').replace('/', '').replace('\\', '')
        
        # Remove dangerous characters
        filename = re.sub(r'[<>:"|?*]', '', filename)
        
        # Limit length
        filename = filename[:255]
        
        # Ensure it's not empty
        if not filename:
            filename = "file"
        
        return filename
