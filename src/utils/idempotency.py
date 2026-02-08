"""
Idempotency management for preventing duplicate operations
"""
import hashlib
import json
import uuid
from datetime import datetime
from typing import Any, Dict, Optional, Callable
import logging

from ..connectors.redis_client import RedisManager


class IdempotencyManager:
    """Manager for idempotent operations"""
    
    def __init__(self):
        self.logger = logging.getLogger("utils.idempotency")
        self.redis = RedisManager()
        self.default_ttl = 86400  # 24 hours
    
    def _generate_operation_key(self, operation: str, entity_id: str, params: Dict = None) -> str:
        """Generate unique key for operation"""
        key_data = {
            "operation": operation,
            "entity_id": entity_id,
            "params": params or {}
        }
        
        # Create hash
        key_string = json.dumps(key_data, sort_keys=True, default=str)
        hash_value = hashlib.md5(key_string.encode()).hexdigest()
        
        return f"idempotency:{operation}:{entity_id}:{hash_value}"
    
    async def execute(self, operation: str, entity_id: str, func: Callable, 
                     *args, **kwargs) -> Any:
        """Execute function with idempotency"""
        operation_key = self._generate_operation_key(operation, entity_id, kwargs)
        
        # Check if operation was already completed
        existing_result = self.redis.get(operation_key)
        if existing_result is not None:
            self.logger.info(f"Returning cached result for {operation_key}")
            return existing_result
        
        # Execute the function
        try:
            result = await func(*args, **kwargs)
            
            # Cache the result
            self.redis.set(operation_key, result, ttl=self.default_ttl)
            
            self.logger.info(f"Executed and cached {operation_key}")
            return result
            
        except Exception as e:
            self.logger.error(f"Error executing {operation_key}: {e}")
            raise
    
    def mark_completed(self, operation: str, entity_id: str, result: Any = None):
        """Mark operation as completed"""
        operation_key = self._generate_operation_key(operation, entity_id)
        self.redis.set(operation_key, result or True, ttl=self.default_ttl)
    
    def is_completed(self, operation: str, entity_id: str) -> bool:
        """Check if operation was completed"""
        operation_key = self._generate_operation_key(operation, entity_id)
        return self.redis.exists(operation_key)
    
    def clear_operation(self, operation: str, entity_id: str):
        """Clear operation record"""
        operation_key = self._generate_operation_key(operation, entity_id)
        self.redis.delete(operation_key)
    
    def cleanup_expired(self):
        """Clean up expired idempotency records"""
        # Redis handles TTL automatically
        pass
