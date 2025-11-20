"""
FastAPI application for User Stories Search System
"""
import logging
import time
from typing import List, Dict, Any, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query, File, UploadFile, BackgroundTasks
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.requests import Request
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
import uvicorn
from pydantic import ValidationError

from config import settings
from models import SearchQuery, SearchResponse, UserStory, AnalysisRequest
from search_orchestrator import search_orchestrator
from services import vector_store_service

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    logger.info("Starting User Stories Search System...")
    
    # Startup
    try:
        # Perform health checks
        health_status = await search_orchestrator.health_check()
        if not health_status["overall"]:
            logger.warning("Some services are not healthy, but starting anyway")
        
        logger.info("Application started successfully")
        yield
        
    except Exception as e:
        logger.error(f"Startup failed: {e}")
        raise
    
    # Shutdown
    logger.info("Shutting down User Stories Search System...")


# Create FastAPI app
app = FastAPI(
    title="User Stories Search System",
    description="Production-ready search system with LangChain integration",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")


# API Routes
@app.get("/", response_class=HTMLResponse)
async def home(request: Request):
    """Home page"""
    return templates.TemplateResponse("index.html", {"request": request})


@app.get("/health")
async def health_check():
    """System health check"""
    try:
        health_status = await search_orchestrator.health_check()
        stats = await vector_store_service.get_collection_stats()
        
        return {
            "status": "healthy" if health_status["overall"] else "degraded",
            "services": health_status,
            "database": stats,
            "timestamp": time.time()
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=500, detail="Health check failed")


@app.post("/api/search", response_model=SearchResponse, response_model_by_alias=True)
async def search_stories(query: SearchQuery):
    """
    Search user stories
    
    - **query**: Search query text
    - **search_type**: Type of search (vector, bm25, hybrid)
    - **limit**: Maximum number of results
    - **threshold**: Optional similarity threshold
    """
    try:
        if not query.query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        response = await search_orchestrator.search_and_analyze(query)
        return response
        
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=f"Invalid query: {e}")
    except Exception as e:
        logger.error(f"Search failed: {e}")
        raise HTTPException(status_code=500, detail="Search failed")


@app.post("/api/search/compare")
async def compare_search_methods(
    query: str = Query(..., description="Search query"),
    limit: int = Query(4, description="Number of results per method")
):
    """
    Compare search results across all methods
    """
    try:
        if not query.strip():
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        comparison = await search_orchestrator.compare_search_methods(query, limit)
        return comparison
        
    except Exception as e:
        logger.error(f"Search comparison failed: {e}")
        raise HTTPException(status_code=500, detail="Search comparison failed")


@app.post("/api/analyze/linkage")
async def analyze_story_linkage(request: AnalysisRequest):
    """
    Analyze linkage between a new story and search results
    """
    try:
        analysis = await search_orchestrator.analyze_story_linkage(request)
        return {"analysis": analysis}
        
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=f"Invalid request: {e}")
    except Exception as e:
        logger.error(f"Linkage analysis failed: {e}")
        raise HTTPException(status_code=500, detail="Analysis failed")


@app.post("/api/stories")
async def add_story(story: UserStory):
    """Add a new user story to the vector store"""
    try:
        success = await vector_store_service.add_story(story)
        if success:
            return {"message": "Story added successfully", "story_id": story.story_id}
        else:
            raise HTTPException(status_code=500, detail="Failed to add story")
            
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=f"Invalid story data: {e}")
    except Exception as e:
        logger.error(f"Failed to add story: {e}")
        raise HTTPException(status_code=500, detail="Failed to add story")


@app.post("/api/stories/batch")
async def add_stories_batch(stories: List[UserStory]):
    """Add multiple stories in batch"""
    try:
        if not stories:
            raise HTTPException(status_code=400, detail="No stories provided")
        
        added_count = await vector_store_service.add_stories_batch(stories)
        return {
            "message": f"Added {added_count} out of {len(stories)} stories",
            "added_count": added_count,
            "total_count": len(stories)
        }
        
    except ValidationError as e:
        raise HTTPException(status_code=400, detail=f"Invalid stories data: {e}")
    except Exception as e:
        logger.error(f"Failed to add stories batch: {e}")
        raise HTTPException(status_code=500, detail="Failed to add stories")


@app.get("/api/stories/{story_id}", response_model=UserStory, response_model_by_alias=True)
async def get_story(story_id: str):
    """Get a specific story by ID"""
    try:
        story = await vector_store_service.get_story_by_id(story_id)
        if story:
            return story
        else:
            raise HTTPException(status_code=404, detail="Story not found")
            
    except Exception as e:
        logger.error(f"Failed to get story {story_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve story")


@app.delete("/api/stories/{story_id}")
async def delete_story(story_id: str):
    """Delete a story by ID"""
    try:
        success = await vector_store_service.delete_story(story_id)
        if success:
            return {"message": "Story deleted successfully"}
        else:
            raise HTTPException(status_code=404, detail="Story not found")
            
    except Exception as e:
        logger.error(f"Failed to delete story {story_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to delete story")


@app.post("/api/stories/upload")
async def upload_stories_file(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...)
):
    """Upload stories from a CSV or JSON file"""
    try:
        if not file.filename.endswith(('.csv', '.json')):
            raise HTTPException(
                status_code=400, 
                detail="Only CSV and JSON files are supported"
            )
        
        # Process file in background
        background_tasks.add_task(process_uploaded_file, file)
        
        return {
            "message": "File upload initiated",
            "filename": file.filename,
            "status": "processing"
        }
        
    except Exception as e:
        logger.error(f"File upload failed: {e}")
        raise HTTPException(status_code=500, detail="File upload failed")


@app.get("/api/stories/similar/{story_id}")
async def get_similar_stories(
    story_id: str,
    limit: int = Query(5, description="Maximum number of similar stories")
):
    """Get stories similar to a specific story"""
    try:
        # Get the original story
        story = await vector_store_service.get_story_by_id(story_id)
        if not story:
            raise HTTPException(status_code=404, detail="Story not found")
        
        # Find similar stories
        similar_stories = await search_orchestrator.get_similar_stories(
            story.text, 
            limit=limit, 
            exclude_story_id=story_id
        )
        
        return {
            "original_story": story,
            "similar_stories": similar_stories
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to get similar stories for {story_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to find similar stories")


@app.get("/api/stats")
async def get_system_stats():
    """Get system statistics"""
    try:
        stats = await vector_store_service.get_collection_stats()
        health = await search_orchestrator.health_check()
        
        return {
            "database": stats,
            "services": health,
            "timestamp": time.time()
        }
        
    except Exception as e:
        logger.error(f"Failed to get system stats: {e}")
        raise HTTPException(status_code=500, detail="Failed to retrieve statistics")


@app.get("/api/debug/collection")
async def debug_collection():
    """Debug endpoint to check collection structure"""
    try:
        debug_info = await vector_store_service.debug_collection_structure()
        return debug_info
    except Exception as e:
        logger.error(f"Debug collection failed: {e}")
        raise HTTPException(status_code=500, detail="Debug failed")


@app.post("/api/debug/fix-story-ids")
async def fix_missing_story_ids():
    """Fix documents with missing story IDs"""
    try:
        result = await vector_store_service.fix_missing_story_ids()
        return result
    except Exception as e:
        logger.error(f"Fix story IDs failed: {e}")
        raise HTTPException(status_code=500, detail="Fix failed")


@app.get("/api/debug/sample-docs")
async def get_sample_docs():
    """Get sample documents to debug the story_id issue"""
    try:
        debug_info = await vector_store_service.get_sample_documents()
        return debug_info
    except Exception as e:
        logger.error(f"Get sample docs failed: {e}")
        raise HTTPException(status_code=500, detail="Debug failed")


@app.get("/api/debug/vector-search-raw")
async def test_vector_search_raw():
    """Test vector search with debug output"""
    try:
        test_query = "doctor dashboard"
        result = await vector_store_service.debug_vector_search(test_query)
        return result
    except Exception as e:
        logger.error(f"Vector search debug failed: {e}")
        raise HTTPException(status_code=500, detail="Debug failed")


async def process_uploaded_file(file: UploadFile):
    """Background task to process uploaded file"""
    try:
        import json
        import pandas as pd
        from io import StringIO
        
        # Read file content
        content = await file.read()
        
        if file.filename.endswith('.csv'):
            # Process CSV
            df = pd.read_csv(StringIO(content.decode('utf-8')))
            stories_data = df.to_dict('records')
        else:
            # Process JSON
            stories_data = json.loads(content.decode('utf-8'))
        
        # Convert to UserStory objects
        stories = []
        for i, data in enumerate(stories_data):
            try:
                # Create story with default values for missing fields
                story_data = {
                    "story_id": data.get("story_id", f"upload_{int(time.time())}_{i}"),
                    "text": data.get("text", data.get("description", "")),
                    "summary": data.get("summary"),
                    "project_name": data.get("project_name"),
                    "priority": data.get("priority"),
                    "risk": data.get("risk"),
                    "metadata": data.get("metadata", {})
                }
                story = UserStory(**story_data)
                stories.append(story)
            except Exception as e:
                logger.warning(f"Failed to parse story {i}: {e}")
                continue
        
        # Add stories to vector store
        if stories:
            added_count = await vector_store_service.add_stories_batch(stories)
            logger.info(f"File processing completed: {added_count}/{len(stories)} stories added")
        else:
            logger.warning("No valid stories found in uploaded file")
            
    except Exception as e:
        logger.error(f"File processing failed: {e}")


# Error handlers
@app.exception_handler(404)
async def not_found_handler(request: Request, exc: HTTPException):
    """Handle 404 errors"""
    return JSONResponse(
        status_code=404,
        content={"detail": "Resource not found"}
    )


@app.exception_handler(500)
async def internal_error_handler(request: Request, exc: Exception):
    """Handle internal server errors"""
    logger.error(f"Internal server error: {exc}")
    return JSONResponse(
        status_code=500,
        content={"detail": "Internal server error"}
    )


if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.debug,
        log_level="info"
    )
