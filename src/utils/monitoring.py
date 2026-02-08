"""
Monitoring and metrics collection for AegisFlow
"""
import time
from typing import Dict, Any, Optional
from datetime import datetime
import logging
from collections import defaultdict, deque

from ..connectors.redis_client import RedisManager


class MetricsCollector:
    """Metrics collection and monitoring"""
    
    def __init__(self):
        self.logger = logging.getLogger("utils.monitoring")
        self.redis = RedisManager()
        
        # In-memory metrics for quick access
        self.counters = defaultdict(int)
        self.timings = defaultdict(lambda: deque(maxlen=1000))
        self.gauges = defaultdict(float)
    
    def increment(self, metric_name: str, value: int = 1):
        """Increment a counter metric"""
        self.counters[metric_name] += value
        
        # Also store in Redis for persistence
        redis_key = f"metrics:counter:{metric_name}"
        self.redis.increment(redis_key, value)
    
    def timing(self, metric_name: str, duration: float):
        """Record a timing metric"""
        self.timings[metric_name].append(duration)
        
        # Store recent timing in Redis
        redis_key = f"metrics:timing:{metric_name}"
        self.redis.enqueue(redis_key, {
            "timestamp": datetime.utcnow().isoformat(),
            "duration": duration
        })
        
        # Keep only recent values in Redis
        self.redis.ltrim(redis_key, 0, 999)
    
    def gauge(self, metric_name: str, value: float):
        """Set a gauge metric"""
        self.gauges[metric_name] = value
        
        # Store in Redis
        redis_key = f"metrics:gauge:{metric_name}"
        self.redis.set(redis_key, value, ttl=3600)
    
    def get_counter(self, metric_name: str) -> int:
        """Get counter value"""
        return self.counters.get(metric_name, 0)
    
    def get_timing_stats(self, metric_name: str) -> Dict[str, float]:
        """Get timing statistics"""
        timings = list(self.timings[metric_name])
        
        if not timings:
            return {}
        
        return {
            "count": len(timings),
            "min": min(timings),
            "max": max(timings),
            "avg": sum(timings) / len(timings),
            "median": sorted(timings)[len(timings) // 2]
        }
    
    def get_gauge(self, metric_name: str) -> float:
        """Get gauge value"""
        return self.gauges.get(metric_name, 0.0)
    
    def get_all_metrics(self) -> Dict[str, Any]:
        """Get all metrics"""
        return {
            "counters": dict(self.counters),
            "timings": {name: self.get_timing_stats(name) for name in self.timings},
            "gauges": dict(self.gauges),
            "timestamp": datetime.utcnow().isoformat()
        }
    
    def get_metrics(self) -> str:
        """Get metrics in Prometheus format"""
        lines = []
        
        # Counters
        for name, value in self.counters.items():
            lines.append(f"aegisflow_counter_{name} {value}")
        
        # Gauges
        for name, value in self.gauges.items():
            lines.append(f"aegisflow_gauge_{name} {value}")
        
        # Timing averages
        for name in self.timings:
            stats = self.get_timing_stats(name)
            if stats:
                lines.append(f"aegisflow_timing_{name}_avg {stats['avg']}")
                lines.append(f"aegisflow_timing_{name}_count {stats['count']}")
        
        return "\n".join(lines)
    
    def reset_metrics(self):
        """Reset all metrics"""
        self.counters.clear()
        self.timings.clear()
        self.gauges.clear()
        
        # Clear Redis metrics
        patterns = [
            "metrics:counter:*",
            "metrics:timing:*", 
            "metrics:gauge:*"
        ]
        
        for pattern in patterns:
            self.redis.clear_pattern(pattern)
    
    def record_pipeline_run(self, duration: float, tickets_processed: int, 
                          anomalies_detected: int, status: str):
        """Record pipeline execution metrics"""
        self.increment("pipeline.runs")
        self.timing("pipeline.duration", duration)
        self.gauge("pipeline.tickets_processed", tickets_processed)
        self.gauge("pipeline.anomalies_detected", anomalies_detected)
        
        if status == "success":
            self.increment("pipeline.success")
        else:
            self.increment("pipeline.error")
    
    def record_source_metrics(self, source: str, tickets_extracted: int, 
                            tickets_cached: int, errors: int):
        """Record source-specific metrics"""
        self.increment(f"tickets.extracted.{source}", tickets_extracted)
        self.increment(f"tickets.cached.{source}", tickets_cached)
        self.increment(f"tickets.error.{source}", errors)
    
    def record_ai_metrics(self, tags_generated: int, summaries_generated: int,
                         anomalies_detected: int):
        """Record AI processing metrics"""
        self.increment("ai.tags_generated", tags_generated)
        self.increment("ai.summaries_generated", summaries_generated)
        self.increment("ai.anomalies_detected", anomalies_detected)
    
    def get_health_status(self) -> Dict[str, Any]:
        """Get system health status"""
        recent_runs = list(self.timings["pipeline.duration"])[-10:]
        
        health = {
            "status": "healthy",
            "timestamp": datetime.utcnow().isoformat(),
            "metrics": {
                "total_pipeline_runs": self.get_counter("pipeline.runs"),
                "success_rate": self._calculate_success_rate(),
                "avg_pipeline_duration": sum(recent_runs) / len(recent_runs) if recent_runs else 0,
                "recent_errors": self.get_counter("pipeline.error")
            }
        }
        
        # Determine health status
        if health["metrics"]["success_rate"] < 0.8:
            health["status"] = "degraded"
        elif health["metrics"]["recent_errors"] > 5:
            health["status"] = "unhealthy"
        
        return health
    
    def _calculate_success_rate(self) -> float:
        """Calculate pipeline success rate"""
        total_runs = self.get_counter("pipeline.runs")
        successful_runs = self.get_counter("pipeline.success")
        
        if total_runs == 0:
            return 1.0
        
        return successful_runs / total_runs
