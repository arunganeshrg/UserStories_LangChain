"""
Core configuration settings for the application
"""

import os
from typing import List, Optional
from pydantic import field_validator
from pydantic_settings import BaseSettings
from enum import Enum


class Environment(str, Enum):
    DEVELOPMENT = "development"
    PRODUCTION = "production"
    TESTING = "testing"


class Settings(BaseSettings):
    """Application settings"""
    
    # Application
    app_name: str = "User Stories Search System"
    environment: Environment = Environment.DEVELOPMENT
    debug: bool = True
    host: str = "0.0.0.0"
    port: int = 8000
    allowed_hosts: List[str] = ["*"]
    cors_origins: List[str] = ["*"]
    
    # Security
    secret_key: str = "your-secret-key-change-in-production"
    access_token_expire_minutes: int = 30
    
    # MongoDB Atlas
    mongodb_atlas_uri: str
    mongodb_database: str = "user_stories"
    mongodb_collection: str = "stories"
    
    # Search Indexes
    vector_index_name: str = "vector_search_index"
    bm25_index_name: str = "bm25_search_index"
    use_atlas_text_search: bool = True
    
    # AI Services
    mistral_api_key: str
    mistral_model: str = "mistral-embed"
    vector_dimensions: int = 1024
    
    groq_api_key: str
    groq_model: str = "llama-3.1-8b-instant"
    groq_api_url: str = "https://api.groq.com/openai/v1/chat/completions"
    
    # Search Settings
    search_results_limit: int = 50  # From .env
    default_search_limit: int = 10
    max_search_limit: int = 50
    default_vector_weight: float = 0.6
    default_bm25_weight: float = 0.4
    
    # App Configuration (from .env)
    app_host: str = "0.0.0.0"
    app_port: int = 8000
    
    # Rate Limiting
    rate_limit_enabled: bool = True
    rate_limit_requests: int = 100
    rate_limit_period: int = 3600  # 1 hour
    
    # Logging
    log_level: str = "INFO"
    log_file: Optional[str] = None
    
    @field_validator("environment", mode="before")
    def validate_environment(cls, v):
        if isinstance(v, str):
            return Environment(v.lower())
        return v
    
    @field_validator("cors_origins", mode="before")
    def assemble_cors_origins(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(",")]
        return v
    
    @field_validator("allowed_hosts", mode="before")
    def assemble_allowed_hosts(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(",")]
        return v
    
    model_config = {"env_file": ".env", "case_sensitive": False}


# Create settings instance
settings = Settings()
