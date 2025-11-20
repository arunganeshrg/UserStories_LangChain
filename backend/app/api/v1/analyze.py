"""
Analysis API endpoints
"""

from fastapi import APIRouter, HTTPException
from typing import List
import logging

from ...models import AnalysisRequest, UserStory
from ...services import llm_service

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/analyze", tags=["Analysis"])


@router.post("/stories")
async def analyze_stories(request: AnalysisRequest) -> dict:
    """
    Analyze a collection of user stories
    
    - **stories**: List of user stories to analyze (max 20)
    - **query**: Context or specific analysis request
    """
    try:
        if len(request.stories) > 20:
            raise HTTPException(
                status_code=400, 
                detail="Maximum 20 stories allowed per analysis request"
            )
        
        analysis = await llm_service.analyze_stories(request)
        
        return {
            "analysis": analysis,
            "stories_analyzed": len(request.stories),
            "query": request.query
        }
    except Exception as e:
        logger.error(f"Story analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/story")
async def analyze_single_story(story: UserStory, query: str = "General analysis") -> dict:
    """
    Analyze a single user story
    
    - **story**: User story to analyze
    - **query**: Specific analysis request or context
    """
    try:
        request = AnalysisRequest(stories=[story], query=query)
        analysis = await llm_service.analyze_stories(request)
        
        return {
            "analysis": analysis,
            "story_id": story.story_id,
            "query": query
        }
    except Exception as e:
        logger.error(f"Single story analysis failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
