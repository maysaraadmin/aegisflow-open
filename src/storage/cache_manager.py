"""
Cache management for AegisFlow
"""
from typing import Any, Optional, Dict, List
import logging
import json
from datetime import datetime, timedelta

from ..connectors.redis_client import RedisManager


class CacheManager:
    """Redis-based cache manager"""
    
    def __init__(self):
        self.logger = logging.getLogger("storage.cache")
        self.redis = RedisManager()
    
    def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        try:
            return self.redis.get(key)
        except Exception as e:
            self.logger.error(f"Cache get error for key {key}: {e}")
            return None
    
    def set(self, key: str, value: Any, ttl: int = 3600) -> bool:
        """Set value in cache with TTL"""
        try:
            return self.redis.set(key, value, ttl)
        except Exception as e:
            self.logger.error(f"Cache set error for key {key}: {e}")
            return False
    
    def delete(self, key: str) -> bool:
        """Delete key from cache"""
        try:
            return self.redis.delete(key)
        except Exception as e:
            self.logger.error(f"Cache delete error for key {key}: {e}")
            return False
    
    def exists(self, key: str) -> bool:
        """Check if key exists in cache"""
        try:
            return self.redis.exists(key)
        except Exception as e:
            self.logger.error(f"Cache exists error for key {key}: {e}")
            return False
    
    def get_or_set(self, key: str, fallback_func, ttl: int = 3600) -> Any:
        """Get value from cache or set using fallback function"""
        value = self.get(key)
        if value is not None:
            return value
        
        # Execute fallback function
        try:
            if callable(fallback_func):
                value = fallback_func()
                self.set(key, value, ttl)
                return value
            else:
                return fallback_func
        except Exception as e:
            self.logger.error(f"Cache get_or_set error for key {key}: {e}")
            return None
    
    def cache_tickets(self, source: str, tickets: List[Dict], ttl: int = 3600) -> bool:
        """Cache tickets from a source"""
        cache_key = f"tickets:{source}:{datetime.utcnow().date()}"
        return self.set(cache_key, tickets, ttl)
    
    def get_cached_tickets(self, source: str, date: datetime = None) -> Optional[List[Dict]]:
        """Get cached tickets from a source"""
        if date is None:
            date = datetime.utcnow().date()
        
        cache_key = f"tickets:{source}:{date}"
        return self.get(cache_key)
    
    def cache_ai_results(self, text_hash: str, result: Dict, ttl: int = 86400) -> bool:
        """Cache AI processing results"""
        cache_key = f"ai_results:{text_hash}"
        return self.set(cache_key, result, ttl)
    
    def get_cached_ai_results(self, text_hash: str) -> Optional[Dict]:
        """Get cached AI results"""
        cache_key = f"ai_results:{text_hash}"
        return self.get(cache_key)
    
    def cache_anomaly_results(self, batch_hash: str, anomalies: List[Dict], ttl: int = 3600) -> bool:
        """Cache anomaly detection results"""
        cache_key = f"anomalies:{batch_hash}"
        return self.set(cache_key, anomalies, ttl)
    
    def get_cached_anomaly_results(self, batch_hash: str) -> Optional[List[Dict]]:
        """Get cached anomaly results"""
        cache_key = f"anomalies:{batch_hash}"
        return self.get(cache_key)
    
    def invalidate_pattern(self, pattern: str) -> int:
        """Invalidate cache keys matching pattern"""
        try:
            return self.redis.clear_pattern(f"*{pattern}*")
        except Exception as e:
            self.logger.error(f"Cache invalidate pattern error for {pattern}: {e}")
            return 0
    
    def get_cache_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        try:
            # Get Redis info
            info = self.redis.client.info()
            
            return {
                "redis_memory_used": info.get("used_memory_human"),
                "redis_connected_clients": info.get("connected_clients"),
                "redis_total_commands_processed": info.get("total_commands_processed"),
                "timestamp": datetime.utcnow().isoformat()
            }
        except Exception as e:
            self.logger.error(f"Cache stats error: {e}")
            return {}
    
    def cleanup_expired(self) -> int:
        """Clean up expired cache entries"""
        # Redis handles TTL automatically, but we can clean up specific patterns
        patterns_to_clean = [
            "tickets:*",
            "ai_results:*",
            "anomalies:*"
        ]
        
        total_cleaned = 0
        for pattern in patterns_to_clean:
            total_cleaned += self.invalidate_pattern(pattern)
        
        self.logger.info(f"Cleaned up {total_cleaned} cache entries")
        return total_cleaned
    
    def warm_cache(self, sources: List[str]) -> bool:
        """Warm up cache with recent data"""
        try:
            for source in sources:
                # Cache recent tickets
                cache_key = f"tickets:{source}:recent"
                self.set(cache_key, {"warmed": True}, ttl=300)  # 5 minutes
            
            self.logger.info(f"Cache warmed for sources: {sources}")
            return True
        except Exception as e:
            self.logger.error(f"Cache warm error: {e}")
            return False
