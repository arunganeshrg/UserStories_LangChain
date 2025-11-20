"""
Search API endpoints
"""

from fastapi import APIRouter, HTTPException, Depends
from typing import List
import logging

from ...models import SearchQuery, SearchResponse, SearchResult, ErrorResponse
from ...services import search_orchestrator, vector_store_service
from ...core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/search", tags=["Search"])


@router.get("/filters")
async def get_filter_options():
    """
    Get available filter options for metadata filtering
    Returns unique values for priority, risk, project_name, and domain
    """
    try:
        filters = await vector_store_service.get_available_filters()
        return {
            "priorities": filters.get("priorities", []),
            "risks": filters.get("risks", []),
            "projects": filters.get("projects", []),
            "domains": filters.get("domains", [])
        }
    except Exception as e:
        logger.error(f"Failed to get filter options: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/", response_model=SearchResponse)
async def search_stories(query: SearchQuery) -> SearchResponse:
    """
    Unified search endpoint supporting vector, BM25, and hybrid search
    
    - **query**: Search query text
    - **search_type**: Type of search (vector, bm25, hybrid)
    - **limit**: Maximum number of results (1-50)
    - **threshold**: Minimum score threshold (optional)
    - **include_analysis**: Whether to include LLM analysis
    - **vector_weight**: Weight for vector search in hybrid mode
    - **bm25_weight**: Weight for BM25 search in hybrid mode
    """
    try:
        response = await search_orchestrator.search_and_analyze(
            query, 
            include_analysis=query.include_analysis
        )
        return response
    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/vector", response_model=List[SearchResult])
async def vector_search(
    query: str,
    limit: int = 10,
    threshold: float = None
) -> List[SearchResult]:
    """Vector similarity search using embeddings"""
    try:
        search_query = SearchQuery(
            query=query,
            search_type="vector",
            limit=min(limit, settings.max_search_limit),
            threshold=threshold,
            include_analysis=False
        )
        return await search_orchestrator.search_only(search_query)
    except Exception as e:
        logger.error(f"Vector search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/bm25", response_model=List[SearchResult])
async def bm25_search(
    query: str,
    limit: int = 10,
    threshold: float = None
) -> List[SearchResult]:
    """BM25 keyword search"""
    try:
        search_query = SearchQuery(
            query=query,
            search_type="bm25",
            limit=min(limit, settings.max_search_limit),
            threshold=threshold,
            include_analysis=False
        )
        return await search_orchestrator.search_only(search_query)
    except Exception as e:
        logger.error(f"BM25 search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/hybrid", response_model=List[SearchResult])
async def hybrid_search(
    query: str,
    limit: int = 10,
    vector_weight: float = 0.6,
    bm25_weight: float = 0.4,
    threshold: float = None
) -> List[SearchResult]:
    """Hybrid search combining vector and BM25 methods"""
    try:
        # Ensure weights sum to 1.0
        total_weight = vector_weight + bm25_weight
        if abs(total_weight - 1.0) > 0.001:
            vector_weight = vector_weight / total_weight
            bm25_weight = bm25_weight / total_weight
        
        search_query = SearchQuery(
            query=query,
            search_type="hybrid",
            limit=min(limit, settings.max_search_limit),
            threshold=threshold,
            vector_weight=vector_weight,
            bm25_weight=bm25_weight,
            include_analysis=False
        )
        return await search_orchestrator.search_only(search_query)
    except Exception as e:
        logger.error(f"Hybrid search failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
