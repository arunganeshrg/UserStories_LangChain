"""
LLM service for generating analysis and insights using Groq
"""

import logging
import httpx
from typing import List, Optional, Dict, Any

from ..core.config import settings
from ..models import UserStory, AnalysisRequest

logger = logging.getLogger(__name__)


class LLMService:
    """Service for LLM-based analysis and insights"""
    
    def __init__(self):
        self._client: Optional[httpx.AsyncClient] = None
        self._initialized: bool = False
    
    async def initialize(self) -> None:
        """Initialize the LLM service"""
        if self._initialized:
            return
        
        try:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(60.0),
                headers={"Authorization": f"Bearer {settings.groq_api_key}"}
            )
            self._initialized = True
            logger.info("LLM service initialized successfully")
        except Exception as e:
            logger.error(f"Failed to initialize LLM service: {e}")
            raise
    
    async def analyze_search_results(
        self, 
        query: str, 
        stories: List[UserStory],
        max_stories: int = 10
    ) -> str:
        """Generate analysis of search results"""
        if not self._initialized:
            await self.initialize()
        
        # Limit stories for analysis
        stories_to_analyze = stories[:max_stories]
        
        # Prepare context
        context = self._prepare_analysis_context(query, stories_to_analyze)
        
        # Generate analysis
        try:
            response = await self._call_llm(
                system_prompt=self._get_analysis_system_prompt(),
                user_prompt=context
            )
            return response
        except Exception as e:
            logger.error(f"Failed to generate search analysis: {e}")
            return f"Analysis temporarily unavailable: {str(e)}"
    
    async def analyze_stories(self, request: AnalysisRequest) -> str:
        """Analyze a collection of user stories"""
        if not self._initialized:
            await self.initialize()
        
        try:
            context = self._prepare_stories_analysis_context(request.query, request.stories)
            response = await self._call_llm(
                system_prompt=self._get_stories_analysis_system_prompt(),
                user_prompt=context
            )
            return response
        except Exception as e:
            logger.error(f"Failed to analyze stories: {e}")
            return f"Analysis temporarily unavailable: {str(e)}"
    
    def _prepare_analysis_context(self, query: str, stories: List[UserStory]) -> str:
        """Prepare context for search results analysis"""
        context_parts = [
            f"Search Query: {query}",
            f"Number of Results: {len(stories)}",
            "",
            "User Stories Found:"
        ]
        
        for i, story in enumerate(stories[:5], 1):  # Limit to top 5 for context
            context_parts.extend([
                f"",
                f"{i}. Story ID: {story.story_id}",
                f"   Project: {story.project_name}",
                f"   Priority: {story.priority}",
                f"   Risk: {story.risk}",
                f"   Text: {story.text[:200]}..."
            ])
        
        return "\n".join(context_parts)
    
    def _prepare_stories_analysis_context(self, query: str, stories: List[UserStory]) -> str:
        """Prepare context for stories analysis"""
        context_parts = [
            f"Analysis Request: {query}",
            f"Number of Stories: {len(stories)}",
            "",
            "Stories to Analyze:"
        ]
        
        for i, story in enumerate(stories, 1):
            context_parts.extend([
                f"",
                f"{i}. Story ID: {story.story_id}",
                f"   Project: {story.project_name}",
                f"   Priority: {story.priority}",
                f"   Risk: {story.risk}",
                f"   Text: {story.text}"
            ])
        
        return "\n".join(context_parts)
    
    def _get_analysis_system_prompt(self) -> str:
        """Get system prompt for search results analysis"""
        return """You are a business analyst expert in user story analysis. 

Analyze the search results and provide insights about:
1. Common themes and patterns
2. Priority distribution
3. Risk assessment
4. Project coverage
5. Recommendations for the user

Keep your response concise (max 300 words) and actionable. 
Focus on insights that would help a product manager or business analyst."""
    
    def _get_stories_analysis_system_prompt(self) -> str:
        """Get system prompt for stories analysis"""
        return """You are a senior business analyst specializing in user story analysis.

Provide a comprehensive analysis covering:
1. Story quality and completeness
2. Acceptance criteria suggestions
3. Dependencies and relationships
4. Risk factors and mitigation
5. Priority recommendations
6. Technical considerations

Be specific and actionable in your recommendations."""
    
    async def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        """Make API call to Groq LLM"""
        payload = {
            "model": settings.groq_model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            "temperature": 0.3,
            "max_tokens": 1000,
            "stream": False
        }
        
        response = await self._client.post(
            settings.groq_api_url,
            json=payload
        )
        response.raise_for_status()
        
        data = response.json()
        return data["choices"][0]["message"]["content"]
    
    async def get_health_status(self) -> Dict[str, Any]:
        """Get service health status"""
        try:
            if not self._initialized:
                return {"status": "unhealthy", "error": "Not initialized"}
            
            # Test with a simple request
            test_response = await self._call_llm(
                system_prompt="You are a helpful assistant.",
                user_prompt="Say 'OK' if you can respond."
            )
            
            return {
                "status": "healthy" if "OK" in test_response else "degraded",
                "model": settings.groq_model,
                "initialized": self._initialized
            }
        except Exception as e:
            return {
                "status": "unhealthy",
                "error": str(e),
                "initialized": self._initialized
            }
    
    async def cleanup(self) -> None:
        """Cleanup resources"""
        try:
            if self._client:
                await self._client.aclose()
                logger.info("LLM service client closed")
        except Exception as e:
            logger.error(f"Error during LLM service cleanup: {e}")


# Create service instance
llm_service = LLMService()
