"""
Configuration module for the User Stories Search System
"""
import os
from typing import Optional
from pydantic_settings import BaseSettings
from pydantic import Field


class Settings(BaseSettings):
    """Application settings"""
    
    # MongoDB Configuration
    mongodb_atlas_uri: str = Field(..., env="MONGODB_ATLAS_URI")
    mongodb_database: str = Field("rag_userstories", env="MONGODB_DATABASE")
    mongodb_collection: str = Field("stories", env="MONGODB_COLLECTION")
    
    # API Keys
    mistral_api_key: str = Field(..., env="MISTRAL_API_KEY")
    groq_api_key: str = Field(..., env="GROQ_API_KEY")
    
    # Vector Search Configuration
    vector_index_name: str = Field("Vector_Index", env="VECTOR_INDEX_NAME")
    vector_dimensions: int = Field(1024, env="VECTOR_DIMENSIONS")
    
    # BM25 Search Configuration
    bm25_index_name: str = Field("BM25_Index", env="BM25_INDEX_NAME")
    use_atlas_text_search: bool = Field(True, env="USE_ATLAS_TEXT_SEARCH")  # Use Atlas Search vs in-memory BM25
    
    # General Search Configuration
    search_results_limit: int = Field(4, env="SEARCH_RESULTS_LIMIT")
    
    # App Configuration
    app_host: str = Field("0.0.0.0", env="APP_HOST")
    app_port: int = Field(8000, env="APP_PORT")
    debug: bool = Field(True, env="DEBUG")
    
    # Embedding Configuration
    embedding_model: str = "mistral-embed"
    embedding_endpoint: str = "https://api.mistral.ai/v1/"
    
    # LLM Configuration
    llm_model: str = "llama-3.1-8b-instant"
    llm_temperature: float = 0.1
    llm_max_tokens: Optional[int] = None
    
    class Config:
        env_file = ".env"
        case_sensitive = False


# Global settings instance
settings = Settings()
