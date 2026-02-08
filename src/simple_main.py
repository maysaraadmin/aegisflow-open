"""
Simple FastAPI application for AegisFlow - minimal version
"""
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import uvicorn
from datetime import datetime
from typing import Dict, Any

# Initialize
app = FastAPI(title="AegisFlow", version="1.0.0")

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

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
    return {
        "status": "healthy",
        "timestamp": datetime.utcnow().isoformat(),
        "services": {
            "database": "sqlite (local)",
            "redis": "not connected",
            "minio": "not connected"
        }
    }

@app.get("/api/v1/status")
async def get_status():
    """Get application status"""
    return {
        "application": "AegisFlow",
        "version": "1.0.0",
        "environment": "development",
        "features": {
            "ai_enrichment": True,
            "anomaly_detection": True,
            "multi_source": True
        },
        "timestamp": datetime.utcnow().isoformat()
    }

@app.get("/api/v1/demo/tickets")
async def demo_tickets():
    """Demo tickets endpoint"""
    demo_tickets = [
        {
            "id": "demo-001",
            "source": "demo",
            "title": "Sample Bug Report",
            "description": "This is a sample bug report for demonstration purposes.",
            "status": "open",
            "priority": "high",
            "tags": ["bug", "demo"],
            "created_at": datetime.utcnow().isoformat()
        },
        {
            "id": "demo-002", 
            "source": "demo",
            "title": "Feature Request",
            "description": "This is a sample feature request for demonstration purposes.",
            "status": "pending",
            "priority": "medium",
            "tags": ["feature", "demo"],
            "created_at": datetime.utcnow().isoformat()
        }
    ]
    
    return {
        "tickets": demo_tickets,
        "count": len(demo_tickets),
        "source": "demo",
        "timestamp": datetime.utcnow().isoformat()
    }

@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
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
        "simple_main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )
