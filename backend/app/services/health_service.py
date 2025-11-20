"""
Health service for monitoring application health
"""

import logging
from typing import Dict, Any

from .vector_store_service import vector_store_service
from .embeddings_service import embeddings_service
from .llm_service import llm_service
from .search_orchestrator import search_orchestrator

logger = logging.getLogger(__name__)


class HealthService:
    """Service for health monitoring and initialization"""
    
    async def initialize_services(self) -> None:
        """Initialize all application services"""
        try:
            logger.info("Initializing services...")
            
            # Initialize embeddings service first
            await embeddings_service.initialize()
            
            # Initialize vector store service
            await vector_store_service.initialize()
            
            # Initialize LLM service
            await llm_service.initialize()
            
            logger.info("All services initialized successfully")
            
        except Exception as e:
            logger.error(f"Service initialization failed: {e}")
            raise
    
    async def get_detailed_health(self) -> Dict[str, Any]:
        """Get detailed health status of all services"""
        try:
            health_status = {
                "embeddings": await embeddings_service.get_health_status(),
                "vector_store": await vector_store_service.get_health_status(),
                "llm": await llm_service.get_health_status(),
                "search_orchestrator": await search_orchestrator.get_health_status()
            }
            
            # Determine overall status
            overall_status = "healthy"
            for service_health in health_status.values():
                if service_health.get("status") != "healthy":
                    overall_status = "degraded"
                    break
            
            return {
                "status": overall_status,
                "services": health_status
            }
            
        except Exception as e:
            logger.error(f"Health check failed: {e}")
            return {
                "status": "unhealthy",
                "error": str(e),
                "services": {}
            }
    
    async def cleanup_services(self) -> None:
        """Cleanup all services"""
        try:
            await vector_store_service.cleanup()
            await llm_service.cleanup()
            logger.info("All services cleaned up successfully")
        except Exception as e:
            logger.error(f"Service cleanup failed: {e}")


# Create service instance
health_service = HealthService()
