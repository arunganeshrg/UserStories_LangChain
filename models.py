"""
Data models for the User Stories Search System
"""
from typing import Optional, List, Dict, Any, Literal, Union
from pydantic import BaseModel, Field
from datetime import datetime


class UserStory(BaseModel):
    """User Story data model"""
    story_id: str = Field(..., alias="storyId", description="Unique identifier for the user story")
    text: str = Field(..., description="The full text of the user story")
    summary: Optional[str] = Field(None, description="Brief summary of the story")
    analysis_summary: Optional[str] = Field(None, alias="analysisSummary", description="Analysis summary of the story")
    project_name: Optional[str] = Field(None, alias="projectName", description="Associated project name")
    priority: Optional[str] = Field(None, description="Story priority level")
    risk: Optional[str] = Field(None, description="Risk assessment")
    domain: Optional[str] = Field(None, description="Domain or category")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    embedding: Optional[List[float]] = Field(None, description="Vector embedding of the story")
    created_at: Union[datetime, str] = Field(default_factory=lambda: datetime.utcnow().isoformat(), alias="createdAt")
    updated_at: Union[datetime, str] = Field(default_factory=lambda: datetime.utcnow().isoformat(), alias="updatedAt")

    class Config:
        validate_by_name = True
        populate_by_name = True


class SearchQuery(BaseModel):
    """Search query model"""
    query: str = Field(..., description="Search query text")
    search_type: Literal["vector", "bm25", "hybrid"] = Field(
        "hybrid", 
        description="Type of search to perform"
    )
    limit: int = Field(10, description="Maximum number of results to return")
    threshold: Optional[float] = Field(None, description="Similarity threshold for filtering")


class SearchResult(BaseModel):
    """Search result model"""
    story: UserStory
    score: float = Field(..., description="Relevance score")
    search_type: str = Field(..., description="Type of search that produced this result")
    rank: int = Field(..., description="Rank in search results")


class SearchResponse(BaseModel):
    """Complete search response model"""
    query: str
    search_type: str
    results: List[SearchResult]
    total_results: int
    execution_time: float
    analysis: Optional[str] = Field(None, description="LLM analysis of the results")


class LinkageAnalysis(BaseModel):
    """User story linkage analysis result"""
    linked_stories: List[Dict[str, Any]]
    functional_dependencies: List[Dict[str, Any]]
    data_relationships: List[Dict[str, Any]]
    workflow_overlaps: List[Dict[str, Any]]
    compliance_alignments: List[Dict[str, Any]]
    integration_touchpoints: List[Dict[str, Any]]
    overall_confidence: float
    improvement_areas: List[str]


class AnalysisRequest(BaseModel):
    """Request model for story analysis"""
    new_story: str = Field(..., description="The new user story to analyze")
    search_results: List[SearchResult] = Field(..., description="Related stories from search")
    analysis_type: Literal["linkage", "dependency", "similarity"] = Field(
        "linkage", 
        description="Type of analysis to perform"
    )
