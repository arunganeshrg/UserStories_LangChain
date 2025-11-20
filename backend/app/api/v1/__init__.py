"""
API v1 router configuration
"""

from fastapi import APIRouter

from .search import router as search_router
from .health import router as health_router
from .analyze import router as analyze_router

# Create main API router
router = APIRouter()

# Include sub-routers
router.include_router(search_router)
router.include_router(health_router)
router.include_router(analyze_router)
