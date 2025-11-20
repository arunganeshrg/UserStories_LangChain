"""
Health check API endpoints
"""

from fastapi import APIRouter, HTTPException
from typing import Dict, Any
import logging

from ...models import HealthStatus
from ...services import health_service
from ...core.config import settings

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("/", response_model=HealthStatus)
async def health_check() -> HealthStatus:
    """Basic health check endpoint"""
    try:
        detailed_health = await health_service.get_detailed_health()
        
        return HealthStatus(
            status=detailed_health["status"],
            version="1.0.0",
            services=detailed_health.get("services", {})
        )
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unavailable")


@router.get("/services")
async def detailed_health_check() -> Dict[str, Any]:
    """Detailed health check with service-specific information"""
    try:
        return await health_service.get_detailed_health()
    except Exception as e:
        logger.error(f"Detailed health check failed: {e}")
        raise HTTPException(status_code=503, detail=str(e))


@router.get("/ready")
async def readiness_check() -> Dict[str, str]:
    """Kubernetes-style readiness probe"""
    try:
        health = await health_service.get_detailed_health()
        if health["status"] in ["healthy", "degraded"]:
            return {"status": "ready"}
        else:
            raise HTTPException(status_code=503, detail="Not ready")
    except Exception as e:
        logger.error(f"Readiness check failed: {e}")
        raise HTTPException(status_code=503, detail="Not ready")


@router.get("/live")
async def liveness_check() -> Dict[str, str]:
    """Kubernetes-style liveness probe"""
    return {"status": "alive"}
