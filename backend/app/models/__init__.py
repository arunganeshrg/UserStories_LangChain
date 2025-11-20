"""
Pydantic models for the User Stories Search System
"""

from pydantic import BaseModel, Field, field_validator
from typing import List, Optional, Dict, Any, Union
from datetime import datetime
from enum import Enum


class SearchType(str, Enum):
    """Available search types"""
    VECTOR = "vector"
    BM25 = "bm25"
    HYBRID = "hybrid"


class Priority(str, Enum):
    """Story priority levels"""
    LOW = "Low"
    MEDIUM = "Medium" 
    HIGH = "High"
    CRITICAL = "Critical"
    P1 = "P1"  # Support existing data
    P2 = "P2"
    P3 = "P3"
    P4 = "P4"


class Risk(str, Enum):
    """Story risk levels"""
    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    CRITICAL = "Critical"  # Add Critical to match existing data


class UserStory(BaseModel):
    """User story model"""
    story_id: str = Field(..., description="Unique story identifier")
    text: str = Field(..., description="Story text content")
    summary: str = Field(default="", description="Story summary")
    analysis_summary: Optional[str] = Field(default=None, description="LLM analysis summary")
    project_name: str = Field(default="", description="Project name")
    priority: Priority = Field(default=Priority.MEDIUM, description="Story priority")
    risk: Risk = Field(default=Risk.LOW, description="Story risk level")
    domain: Optional[str] = Field(default=None, description="Business domain")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    created_at: Optional[Union[datetime, str]] = Field(default=None, description="Creation timestamp")
    updated_at: Optional[Union[datetime, str]] = Field(default=None, description="Last update timestamp")
    
    model_config = {"use_enum_values": True, "json_encoders": {datetime: lambda v: v.isoformat() if v else None}}


class SearchQuery(BaseModel):
    """Search query model"""
    query: str = Field(..., description="Search query text", min_length=1, max_length=1000)
    search_type: SearchType = Field(default=SearchType.HYBRID, description="Type of search to perform")
    limit: int = Field(default=10, description="Maximum number of results", ge=1, le=50)
    threshold: Optional[float] = Field(default=None, description="Minimum score threshold", ge=0.0, le=1.0)
    include_analysis: bool = Field(default=True, description="Whether to include LLM analysis")
    vector_weight: float = Field(default=0.6, description="Weight for vector search in hybrid mode", ge=0.0, le=1.0)
    bm25_weight: float = Field(default=0.4, description="Weight for BM25 search in hybrid mode", ge=0.0, le=1.0)
    
    # Meta filters
    priority_filter: Optional[List[str]] = Field(default=None, description="Filter by priority levels")
    risk_filter: Optional[List[str]] = Field(default=None, description="Filter by risk levels")
    project_filter: Optional[List[str]] = Field(default=None, description="Filter by project names")
    domain_filter: Optional[List[str]] = Field(default=None, description="Filter by domains")
    
    @field_validator('bm25_weight')
    def validate_bm25_weight(cls, v, info):
        """Ensure weights sum to 1.0 for hybrid search"""
        if info.data.get('vector_weight') is not None:
            vector_weight = info.data.get('vector_weight', 0.6)
            if abs(vector_weight + v - 1.0) > 0.001:
                raise ValueError('vector_weight and bm25_weight must sum to 1.0')
        return v


class SearchResult(BaseModel):
    """Search result model"""
    story: UserStory = Field(..., description="The user story")
    score: float = Field(..., description="Relevance score", ge=0.0)
    search_type: str = Field(..., description="Search method used")
    rank: int = Field(..., description="Result ranking", ge=1)
    
    model_config = {"use_enum_values": True}


class SearchResponse(BaseModel):
    """Complete search response model"""
    results: List[SearchResult] = Field(..., description="Search results")
    total_results: int = Field(..., description="Total number of results")
    query: str = Field(..., description="Original query")
    search_type: str = Field(..., description="Search method used")
    execution_time: float = Field(..., description="Search execution time in seconds")
    llm_analysis: Optional[str] = Field(default=None, description="LLM analysis of results")
    
    model_config = {"use_enum_values": True}


class AnalysisRequest(BaseModel):
    """Analysis request model"""
    stories: List[UserStory] = Field(..., description="Stories to analyze", max_items=20)
    query: str = Field(..., description="Analysis context query")
    
    @field_validator('stories')
    def validate_stories(cls, v):
        """Ensure we have stories to analyze"""
        if not v:
            raise ValueError('At least one story is required for analysis')
        return v


class HealthStatus(BaseModel):
    """Health check response model"""
    status: str = Field(..., description="Overall status")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Check timestamp")
    version: str = Field(default="1.0.0", description="Application version")
    services: Dict[str, Any] = Field(default_factory=dict, description="Service statuses")


class ErrorResponse(BaseModel):
    """Error response model"""
    error: str = Field(..., description="Error message")
    detail: Optional[str] = Field(default=None, description="Error details")
    timestamp: datetime = Field(default_factory=datetime.utcnow, description="Error timestamp")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat()
        }
