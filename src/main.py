"""
Main FastAPI application for AegisFlow
"""
from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
from typing import Dict, Any
from datetime import datetime
import logging

from .config.settings import settings
from .config.logging_config import setup_logging
from .pipelines.ticket_intelligence import OpenSourceTicketPipeline
from .utils.monitoring import MetricsCollector
from .connectors.postgres_client import PostgresManager
from .connectors.redis_client import RedisManager


# Setup logging
setup_logging(settings.LOG_LEVEL)
logger = logging.getLogger(__name__)

# Initialize
app = FastAPI(
    title="AegisFlow",
    version="1.0.0",
    description="Pure Python Open Source Automation Platform"
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global instances
pipeline = OpenSourceTicketPipeline()
metrics = MetricsCollector()
db = PostgresManager()
redis = RedisManager()


@app.on_event("startup")
async def startup_event():
    """Initialize application on startup"""
    logger.info("Starting AegisFlow application")
    
    # Test database connection
    if db.health_check():
        logger.info("Database connection healthy")
    else:
        logger.error("Database connection failed")
    
    # Test Redis connection
    if redis.health_check():
        logger.info("Redis connection healthy")
    else:
        logger.error("Redis connection failed")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    logger.info("Shutting down AegisFlow application")


@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "AegisFlow - Open Source Automation Platform",
        "version": "1.0.0",
        "status": "running",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.get("/health")
async def health_check():
    """Health check endpoint"""
    db_healthy = db.health_check()
    redis_healthy = redis.health_check()
    
    health_status = {
        "status": "healthy" if db_healthy and redis_healthy else "unhealthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "database": "healthy" if db_healthy else "unhealthy",
            "redis": "healthy" if redis_healthy else "unhealthy"
        }
    }
    
    return health_status


@app.get("/metrics")
async def get_metrics():
    """Prometheus metrics endpoint"""
    from fastapi.responses import PlainTextResponse
    
    metrics_data = metrics.get_metrics()
    
    # Convert to Prometheus format
    prometheus_metrics = []
    
    # Counters
    for name, value in metrics_data.get("counters", {}).items():
        prometheus_metrics.append(f"aegisflow_counter_{name} {value}")
    
    # Gauges
    for name, value in metrics_data.get("gauges", {}).items():
        prometheus_metrics.append(f"aegisflow_gauge_{name} {value}")
    
    # Timings
    for name, stats in metrics_data.get("timings", {}).items():
        if stats:
            prometheus_metrics.append(f"aegisflow_timing_{name}_avg {stats.get('avg', 0)}")
            prometheus_metrics.append(f"aegisflow_timing_{name}_count {stats.get('count', 0)}")
    
    return PlainTextResponse("\n".join(prometheus_metrics))


@app.post("/api/v1/pipelines/ticket-intelligence/run")
async def run_ticket_pipeline(background_tasks: BackgroundTasks):
    """Run the ticket intelligence pipeline"""
    try:
        # Run in background
        background_tasks.add_task(pipeline.run_pipeline)
        
        return {
            "status": "started",
            "message": "Pipeline started in background",
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to start pipeline: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/pipelines/ticket-intelligence/status")
async def get_pipeline_status():
    """Get pipeline status"""
    try:
        health = metrics.get_health_status()
        
        return {
            "last_run": metrics.get_counter("pipeline.runs"),
            "success_count": metrics.get_counter("pipeline.success"),
            "error_count": metrics.get_counter("pipeline.error"),
            "success_rate": health["metrics"]["success_rate"],
            "avg_duration": health["metrics"]["avg_pipeline_duration"],
            "health_status": health["status"],
            "timestamp": datetime.utcnow().isoformat()
        }
    except Exception as e:
        logger.error(f"Failed to get pipeline status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/tickets/summary")
async def get_tickets_summary(days: int = 7):
    """Get ticket summary for the last N days"""
    try:
        if days < 1 or days > 30:
            raise HTTPException(status_code=400, detail="Days must be between 1 and 30")
        
        # Get recent tickets
        tickets = await db.get_tickets(limit=100)
        
        # Calculate summary
        summary = {
            "period_days": days,
            "total_tickets": len(tickets),
            "by_source": {},
            "by_status": {},
            "by_priority": {},
            "avg_priority_score": 0.0,
            "anomalies_count": 0
        }
        
        if tickets:
            # Group by source
            for ticket in tickets:
                source = ticket.get("source", "unknown")
                summary["by_source"][source] = summary["by_source"].get(source, 0) + 1
                
                status = ticket.get("status", "unknown")
                summary["by_status"][status] = summary["by_status"].get(status, 0) + 1
                
                priority = ticket.get("priority", "unknown")
                summary["by_priority"][priority] = summary["by_priority"].get(priority, 0) + 1
            
            # Calculate average priority score
            priority_scores = [t.get("priority_score", 0) for t in tickets if t.get("priority_score")]
            if priority_scores:
                summary["avg_priority_score"] = sum(priority_scores) / len(priority_scores)
            
            # Get anomaly count
            anomalies = await db.get_anomalies(days_back=days)
            summary["anomalies_count"] = len(anomalies)
        
        return summary
        
    except Exception as e:
        logger.error(f"Failed to get tickets summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/tickets")
async def get_tickets(source: str = None, status: str = None, limit: int = 50):
    """Get tickets with optional filtering"""
    try:
        if limit < 1 or limit > 1000:
            raise HTTPException(status_code=400, detail="Limit must be between 1 and 1000")
        
        tickets = await db.get_tickets(source=source, status=status, limit=limit)
        
        return {
            "tickets": tickets,
            "count": len(tickets),
            "filters": {
                "source": source,
                "status": status,
                "limit": limit
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to get tickets: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/anomalies")
async def get_anomalies(days_back: int = 7):
    """Get recent anomalies"""
    try:
        if days_back < 1 or days_back > 30:
            raise HTTPException(status_code=400, detail="Days back must be between 1 and 30")
        
        anomalies = await db.get_anomalies(days_back=days_back)
        
        return {
            "anomalies": anomalies,
            "count": len(anomalies),
            "days_back": days_back,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to get anomalies: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/stats")
async def get_system_stats():
    """Get system statistics"""
    try:
        # Get database stats
        ticket_stats = await db.get_ticket_stats()
        
        # Get metrics
        health = metrics.get_health_status()
        
        stats = {
            "pipeline": health["metrics"],
            "tickets": {
                "total_processed": metrics.get_counter("pipeline.tickets_processed"),
                "recent_stats": ticket_stats
            },
            "ai": {
                "tags_generated": metrics.get_counter("ai.tags_generated"),
                "summaries_generated": metrics.get_counter("ai.summaries_generated"),
                "anomalies_detected": metrics.get_counter("ai.anomalies_detected")
            },
            "sources": {
                "jira": {
                    "extracted": metrics.get_counter("tickets.extracted.jira"),
                    "cached": metrics.get_counter("tickets.cached.jira"),
                    "errors": metrics.get_counter("tickets.error.jira")
                },
                "zendesk": {
                    "extracted": metrics.get_counter("tickets.extracted.zendesk"),
                    "cached": metrics.get_counter("tickets.cached.zendesk"),
                    "errors": metrics.get_counter("tickets.error.zendesk")
                },
                "zoho": {
                    "extracted": metrics.get_counter("tickets.extracted.zoho"),
                    "cached": metrics.get_counter("tickets.cached.zoho"),
                    "errors": metrics.get_counter("tickets.error.zoho")
                }
            },
            "timestamp": datetime.utcnow().isoformat()
        }
        
        return stats
        
    except Exception as e:
        logger.error(f"Failed to get system stats: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/v1/cache/clear")
async def clear_cache(pattern: str = None):
    """Clear cache entries"""
    try:
        from .storage.cache_manager import CacheManager
        
        cache = CacheManager()
        
        if pattern:
            cleared_count = cache.invalidate_pattern(pattern)
        else:
            cleared_count = cache.cleanup_expired()
        
        return {
            "status": "success",
            "cleared_entries": cleared_count,
            "pattern": pattern,
            "timestamp": datetime.utcnow().isoformat()
        }
        
    except Exception as e:
        logger.error(f"Failed to clear cache: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/v1/config")
async def get_config():
    """Get public configuration"""
    return {
        "features": {
            "ai_enrichment": settings.AI_ENRICHMENT_ENABLED,
            "anomaly_detection": settings.ANOMALY_DETECTION_ENABLED,
            "write_back": settings.WRITE_BACK_ENABLED
        },
        "environment": settings.ENVIRONMENT,
        "ai_device": settings.AI_DEVICE,
        "timestamp": datetime.utcnow().isoformat()
    }


@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    metrics.increment("http.errors")
    logger.error(f"Unhandled exception: {exc}")
    
    return JSONResponse(
        status_code=500,
        content={
            "error": str(exc),
            "path": request.url.path,
            "timestamp": datetime.utcnow().isoformat()
        }
    )


if __name__ == "__main__":
    uvicorn.run(
        "src.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.ENVIRONMENT == "development"
    )
