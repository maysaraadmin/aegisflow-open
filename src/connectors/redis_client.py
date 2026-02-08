"""
Redis client for caching and queue management
"""
import redis
import json
from typing import Any, Optional, List, Dict
import logging
from datetime import timedelta

from ..config.settings import settings


class RedisManager:
    """Redis cache and queue manager"""
    
    def __init__(self):
        self.logger = logging.getLogger("storage.redis")
        self.redis_url = settings.REDIS_URL
        self.client = None
        self._connect()
    
    def _connect(self):
        """Connect to Redis"""
        try:
            self.client = redis.from_url(self.redis_url, decode_responses=True)
            # Test connection
            self.client.ping()
            self.logger.info("Redis connection established")
        except Exception as e:
            self.logger.error(f"Failed to connect to Redis: {e}")
            raise
    
    def set(self, key: str, value: Any, ttl: int = None) -> bool:
        """Set a key-value pair"""
        try:
            if isinstance(value, (dict, list)):
                value = json.dumps(value, default=str)
            
            if ttl:
                return self.client.setex(key, ttl, value)
            else:
                return self.client.set(key, value)
        except Exception as e:
            self.logger.error(f"Redis set error: {e}")
            return False
    
    def get(self, key: str) -> Optional[Any]:
        """Get a value by key"""
        try:
            value = self.client.get(key)
            if value is None:
                return None
            
            # Try to parse as JSON
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value
                
        except Exception as e:
            self.logger.error(f"Redis get error: {e}")
            return None
    
    def delete(self, key: str) -> bool:
        """Delete a key"""
        try:
            return bool(self.client.delete(key))
        except Exception as e:
            self.logger.error(f"Redis delete error: {e}")
            return False
    
    def exists(self, key: str) -> bool:
        """Check if key exists"""
        try:
            return bool(self.client.exists(key))
        except Exception as e:
            self.logger.error(f"Redis exists error: {e}")
            return False
    
    def set_cache(self, cache_key: str, data: Any, ttl: int = 3600) -> bool:
        """Set cache with TTL"""
        return self.set(cache_key, data, ttl)
    
    def get_cache(self, cache_key: str) -> Optional[Any]:
        """Get cached data"""
        return self.get(cache_key)
    
    def enqueue(self, queue_name: str, item: Any) -> bool:
        """Add item to queue"""
        try:
            if isinstance(item, (dict, list)):
                item = json.dumps(item, default=str)
            return self.client.lpush(queue_name, item)
        except Exception as e:
            self.logger.error(f"Redis enqueue error: {e}")
            return False
    
    def dequeue(self, queue_name: str, timeout: int = 0) -> Optional[Any]:
        """Remove and return item from queue"""
        try:
            result = self.client.brpop(queue_name, timeout)
            if result:
                _, item = result
                try:
                    return json.loads(item)
                except json.JSONDecodeError:
                    return item
            return None
        except Exception as e:
            self.logger.error(f"Redis dequeue error: {e}")
            return None
    
    def queue_size(self, queue_name: str) -> int:
        """Get queue size"""
        try:
            return self.client.llen(queue_name)
        except Exception as e:
            self.logger.error(f"Redis queue size error: {e}")
            return 0
    
    def increment(self, key: str, amount: int = 1) -> int:
        """Increment counter"""
        try:
            return self.client.incrby(key, amount)
        except Exception as e:
            self.logger.error(f"Redis increment error: {e}")
            return 0
    
    def get_counter(self, key: str) -> int:
        """Get counter value"""
        try:
            value = self.client.get(key)
            return int(value) if value else 0
        except Exception as e:
            self.logger.error(f"Redis get counter error: {e}")
            return 0
    
    def set_hash(self, hash_name: str, mapping: Dict[str, Any]) -> bool:
        """Set hash fields"""
        try:
            # Convert complex values to JSON
            json_mapping = {}
            for k, v in mapping.items():
                if isinstance(v, (dict, list)):
                    json_mapping[k] = json.dumps(v, default=str)
                else:
                    json_mapping[k] = str(v)
            
            return bool(self.client.hset(hash_name, mapping=json_mapping))
        except Exception as e:
            self.logger.error(f"Redis set hash error: {e}")
            return False
    
    def get_hash(self, hash_name: str) -> Dict[str, Any]:
        """Get all hash fields"""
        try:
            data = self.client.hgetall(hash_name)
            result = {}
            for k, v in data.items():
                try:
                    result[k] = json.loads(v)
                except json.JSONDecodeError:
                    result[k] = v
            return result
        except Exception as e:
            self.logger.error(f"Redis get hash error: {e}")
            return {}
    
    def set_hash_field(self, hash_name: str, field: str, value: Any) -> bool:
        """Set single hash field"""
        try:
            if isinstance(value, (dict, list)):
                value = json.dumps(value, default=str)
            return bool(self.client.hset(hash_name, field, value))
        except Exception as e:
            self.logger.error(f"Redis set hash field error: {e}")
            return False
    
    def get_hash_field(self, hash_name: str, field: str) -> Optional[Any]:
        """Get single hash field"""
        try:
            value = self.client.hget(hash_name, field)
            if value is None:
                return None
            
            try:
                return json.loads(value)
            except json.JSONDecodeError:
                return value
        except Exception as e:
            self.logger.error(f"Redis get hash field error: {e}")
            return None
    
    def health_check(self) -> bool:
        """Check Redis health"""
        try:
            return self.client.ping()
        except Exception as e:
            self.logger.error(f"Redis health check failed: {e}")
            return False
    
    def clear_pattern(self, pattern: str) -> int:
        """Clear keys matching pattern"""
        try:
            keys = self.client.keys(pattern)
            if keys:
                return self.client.delete(*keys)
            return 0
        except Exception as e:
            self.logger.error(f"Redis clear pattern error: {e}")
            return 0
