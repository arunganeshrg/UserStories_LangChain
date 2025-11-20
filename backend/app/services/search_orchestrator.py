"""
Search orchestrator service for coordinating search operations and analysis
"""

import time
import logging
from typing import List, Optional

from ..models import SearchQuery, SearchResponse, SearchResult
from .vector_store_service import vector_store_service
from .llm_service import llm_service

logger = logging.getLogger(__name__)


class SearchOrchestrator:
    """Orchestrates search operations and analysis"""
    
    def __init__(self):
        self.vector_store = vector_store_service
        self.llm = llm_service
    
    async def search_and_analyze(
        self,
        query: SearchQuery,
        include_analysis: bool = True
    ) -> SearchResponse:
        """Perform search and optionally include LLM analysis"""
        try:
            start_time = time.time()
            
            # Perform search
            results = await self.vector_store.search(query)
            
            # Generate analysis if requested and results exist
            analysis = None
            if include_analysis and results:
                try:
                    stories = [r.story for r in results]
                    analysis = await self.llm.analyze_search_results(query.query, stories)
                except Exception as e:
                    logger.warning(f"Failed to generate analysis: {e}")
                    analysis = "Analysis temporarily unavailable"
            
            execution_time = time.time() - start_time
            
            return SearchResponse(
                results=results,
                total_results=len(results),
                query=query.query,
                search_type=query.search_type,
                execution_time=execution_time,
                llm_analysis=analysis
            )
            
        except Exception as e:
            logger.error(f"Search and analyze failed: {e}")
            raise
    
    async def search_only(self, query: SearchQuery) -> List[SearchResult]:
        """Perform search without analysis"""
        return await self.vector_store.search(query)
    
    async def get_health_status(self) -> dict:
        """Get orchestrator health status"""
        try:
            vector_health = await self.vector_store.get_health_status()
            llm_health = await self.llm.get_health_status()
            
            overall_status = "healthy"
            if vector_health.get("status") != "healthy" or llm_health.get("status") != "healthy":
                overall_status = "degraded"
            
            return {
                "status": overall_status,
                "vector_store": vector_health,
                "llm": llm_health
            }
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e)
            }


# Create service instance
search_orchestrator = SearchOrchestrator()
