"""
User Stories Search System - Main FastAPI Application
Production-ready backend with proper structure and error handling
"""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from contextlib import asynccontextmanager
import logging
import sys
import os

# Add the backend directory to Python path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.api.v1 import router as api_router
from app.core.config import settings
from app.core.logging import setup_logging
from app.services import health_service

# Setup logging
setup_logging()
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    # Startup
    logger.info("🚀 Starting User Stories Search System...")
    try:
        # Initialize services
        await health_service.initialize_services()
        logger.info("✅ All services initialized successfully")
        yield
    except Exception as e:
        logger.error(f"❌ Failed to initialize services: {e}")
        raise
    finally:
        # Shutdown
        logger.info("🔄 Shutting down User Stories Search System...")
        await health_service.cleanup_services()
        logger.info("✅ Application shutdown complete")


def create_application() -> FastAPI:
    """Create and configure the FastAPI application"""
    
    app = FastAPI(
        title="User Stories Search System",
        description="Production-ready search system with vector, BM25, and hybrid search capabilities",
        version="1.0.0",
        docs_url="/api/docs" if settings.environment != "production" else None,
        redoc_url="/api/redoc" if settings.environment != "production" else None,
        lifespan=lifespan
    )
    
    # Security middleware
    if settings.environment == "production":
        app.add_middleware(
            TrustedHostMiddleware, 
            allowed_hosts=settings.allowed_hosts
        )
    
    # CORS middleware
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    
    # Compression middleware
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    
    # Include API routes
    app.include_router(
        api_router,
        prefix="/api/v1",
        tags=["API v1"]
    )
    
    # Backward compatibility - include same routes without version prefix
    app.include_router(
        api_router,
        prefix="/api",
        tags=["API (Legacy)"]
    )
    
    @app.get("/", tags=["Root"])
    async def root():
        """Root endpoint"""
        return {
            "message": "User Stories Search System API",
            "version": "1.0.0",
            "docs": "/api/docs",
            "health": "/api/v1/health"
        }
    
    @app.get("/health", tags=["Health"])
    async def health():
        """Quick health check"""
        return {"status": "healthy", "service": "User Stories Search System"}
    
    return app


# Create the application instance
app = create_application()


if __name__ == "__main__":
    import uvicorn
    
    uvicorn.run(
        "main:app",
        host=settings.host,
        port=settings.port,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        access_log=True
    )
