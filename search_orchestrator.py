"""
Search orchestrator to coordinate the complete search pipeline
"""
import time
import logging
from typing import List, Dict, Any, Optional
import asyncio

from models import SearchQuery, SearchResponse, SearchResult, AnalysisRequest
from services import vector_store_service, llm_service

logger = logging.getLogger(__name__)


class SearchOrchestrator:
    """Orchestrates the complete search and analysis pipeline"""
    
    def __init__(self):
        """Initialize the search orchestrator"""
        self.vector_store = vector_store_service
        self.llm = llm_service
    
    async def search_and_analyze(
        self, 
        query: SearchQuery, 
        include_analysis: bool = True
    ) -> SearchResponse:
        """
        Perform search and optionally include LLM analysis
        
        Args:
            query: SearchQuery object
            include_analysis: Whether to include LLM analysis
            
        Returns:
            SearchResponse with results and optional analysis
        """
        try:
            start_time = time.time()
            
            # Perform search
            results = await self.vector_store.search(query)
            
            # Generate analysis if requested and results exist
            analysis = None
            if include_analysis and results:
                try:
                    analysis = await self._generate_search_analysis(query.query, results)
                except Exception as e:
                    logger.warning(f"Failed to generate analysis: {e}")
                    analysis = "Analysis unavailable due to processing error."
            
            execution_time = time.time() - start_time
            
            response = SearchResponse(
                query=query.query,
                search_type=query.search_type,
                results=results,
                total_results=len(results),
                execution_time=execution_time,
                analysis=analysis
            )
            
            logger.info(
                f"Search completed: query='{query.query}', type={query.search_type}, "
                f"results={len(results)}, time={execution_time:.3f}s"
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Search orchestration failed: {e}")
            return SearchResponse(
                query=query.query,
                search_type=query.search_type,
                results=[],
                total_results=0,
                execution_time=0.0,
                analysis="Search failed due to system error."
            )
    
    async def analyze_story_linkage(self, request: AnalysisRequest) -> str:
        """
        Analyze linkage between a new story and search results
        
        Args:
            request: AnalysisRequest object
            
        Returns:
            Detailed analysis string
        """
        try:
            return await self.llm.analyze_user_story_linkage(
                request.new_story,
                request.search_results
            )
        except Exception as e:
            logger.error(f"Story linkage analysis failed: {e}")
            return "Linkage analysis failed due to processing error."
    
    async def compare_search_methods(
        self, 
        query: str, 
        limit: int = 4
    ) -> Dict[str, SearchResponse]:
        """
        Compare results across different search methods
        
        Args:
            query: Search query
            limit: Number of results per method
            
        Returns:
            Dictionary with results from each search method
        """
        try:
            # Create search queries for each method
            search_queries = [
                SearchQuery(query=query, search_type="vector", limit=limit),
                SearchQuery(query=query, search_type="bm25", limit=limit),
                SearchQuery(query=query, search_type="hybrid", limit=limit)
            ]
            
            # Run searches concurrently
            tasks = [
                self.search_and_analyze(sq, include_analysis=False) 
                for sq in search_queries
            ]
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            comparison = {}
            for i, result in enumerate(results):
                search_type = search_queries[i].search_type
                if isinstance(result, Exception):
                    logger.error(f"Search method {search_type} failed: {result}")
                    comparison[search_type] = SearchResponse(
                        query=query,
                        search_type=search_type,
                        results=[],
                        total_results=0,
                        execution_time=0.0,
                        analysis=f"Search failed: {result}"
                    )
                else:
                    comparison[search_type] = result
            
            return comparison
            
        except Exception as e:
            logger.error(f"Search method comparison failed: {e}")
            return {}
    
    async def _generate_search_analysis(
        self, 
        query: str, 
        results: List[SearchResult]
    ) -> str:
        """Generate analysis of search results"""
        try:
            # For now, use the linkage analysis prompt
            # In a real system, you might have different analysis types
            return await self.llm.analyze_user_story_linkage(query, results)
        except Exception as e:
            logger.error(f"Failed to generate search analysis: {e}")
            return "Analysis unavailable."
    
    async def get_similar_stories(
        self, 
        story_text: str, 
        limit: int = 5,
        exclude_story_id: Optional[str] = None
    ) -> List[SearchResult]:
        """
        Find stories similar to the given story text
        
        Args:
            story_text: Text of the story to find similarities for
            limit: Maximum number of similar stories to return
            exclude_story_id: Story ID to exclude from results
            
        Returns:
            List of similar stories
        """
        try:
            # Use hybrid search for best results
            query = SearchQuery(
                query=story_text,
                search_type="hybrid",
                limit=limit + (1 if exclude_story_id else 0)
            )
            
            results = await self.vector_store.search(query)
            
            # Filter out the excluded story
            if exclude_story_id:
                results = [r for r in results if r.story.story_id != exclude_story_id]
                results = results[:limit]
            
            return results
            
        except Exception as e:
            logger.error(f"Failed to find similar stories: {e}")
            return []
    
    async def batch_analyze_stories(
        self, 
        story_texts: List[str]
    ) -> List[Dict[str, Any]]:
        """
        Analyze multiple stories in batch
        
        Args:
            story_texts: List of story texts to analyze
            
        Returns:
            List of analysis results
        """
        try:
            # Process stories concurrently
            tasks = []
            for text in story_texts:
                task = asyncio.create_task(self._analyze_single_story(text))
                tasks.append(task)
            
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            analyses = []
            for i, result in enumerate(results):
                if isinstance(result, Exception):
                    logger.error(f"Analysis failed for story {i}: {result}")
                    analyses.append({
                        "story_index": i,
                        "error": str(result),
                        "summary": None,
                        "metadata": {},
                        "similar_stories": []
                    })
                else:
                    analyses.append(result)
            
            return analyses
            
        except Exception as e:
            logger.error(f"Batch analysis failed: {e}")
            return []
    
    async def _analyze_single_story(self, story_text: str) -> Dict[str, Any]:
        """Analyze a single story"""
        try:
            # Run analysis tasks concurrently
            tasks = [
                self.llm.generate_story_summary(story_text),
                self.llm.extract_story_metadata(story_text),
                self.get_similar_stories(story_text, limit=3)
            ]
            
            summary, metadata, similar_stories = await asyncio.gather(*tasks)
            
            return {
                "summary": summary,
                "metadata": metadata,
                "similar_stories": [
                    {
                        "story_id": r.story.story_id,
                        "text": r.story.text[:200] + "..." if len(r.story.text) > 200 else r.story.text,
                        "score": r.score
                    } 
                    for r in similar_stories
                ],
                "error": None
            }
            
        except Exception as e:
            logger.error(f"Single story analysis failed: {e}")
            return {
                "summary": None,
                "metadata": {},
                "similar_stories": [],
                "error": str(e)
            }
    
    async def health_check(self) -> Dict[str, bool]:
        """
        Check health of all services
        
        Returns:
            Dictionary with health status of each service
        """
        try:
            # Check all services concurrently
            tasks = [
                self.vector_store.health_check(),
                self.llm.health_check()
            ]
            
            vector_store_health, llm_health = await asyncio.gather(*tasks, return_exceptions=True)
            
            return {
                "vector_store": vector_store_health if not isinstance(vector_store_health, Exception) else False,
                "llm": llm_health if not isinstance(llm_health, Exception) else False,
                "overall": all([
                    vector_store_health if not isinstance(vector_store_health, Exception) else False,
                    llm_health if not isinstance(llm_health, Exception) else False
                ])
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "vector_store": False,
                "llm": False,
                "overall": False
            }


# Global search orchestrator instance
search_orchestrator = SearchOrchestrator()
