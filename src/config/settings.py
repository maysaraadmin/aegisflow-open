"""
Configuration settings for AegisFlow
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""
    
    # Environment
    ENVIRONMENT: str = "development"
    LOG_LEVEL: str = "INFO"
    
    # Database
    DATABASE_URL: str = "sqlite:///./aegisflow.db"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # MinIO
    MINIO_ENDPOINT: str = "localhost:9000"
    MINIO_ACCESS_KEY: Optional[str] = None
    MINIO_SECRET_KEY: Optional[str] = None
    MINIO_SECURE: bool = False
    
    # AI Configuration
    AI_MODEL_CACHE_DIR: str = "./data/models"
    AI_DEVICE: str = "auto"  # auto, cpu, cuda
    
    # External APIs
    JIRA_URL: Optional[str] = None
    JIRA_USERNAME: Optional[str] = None
    JIRA_API_TOKEN: Optional[str] = None
    
    ZENDESK_SUBDOMAIN: Optional[str] = None
    ZENDESK_EMAIL: Optional[str] = None
    ZENDESK_API_TOKEN: Optional[str] = None
    
    ZOHO_CLIENT_ID: Optional[str] = None
    ZOHO_CLIENT_SECRET: Optional[str] = None
    ZOHO_REFRESH_TOKEN: Optional[str] = None
    
    GOOGLE_CREDENTIALS_FILE: Optional[str] = None
    GOOGLE_SPREADSHEET_ID: Optional[str] = None
    
    # Prefect
    PREFECT_API_URL: str = "http://localhost:4200/api"
    
    # Monitoring
    PROMETHEUS_PORT: int = 9090
    GRAFANA_PORT: int = 3000
    
    # Feature Flags
    WRITE_BACK_ENABLED: bool = False
    ANOMALY_DETECTION_ENABLED: bool = True
    AI_ENRICHMENT_ENABLED: bool = True
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Global settings instance
settings = Settings()
