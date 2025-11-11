"""
Health check and system routes
"""
from fastapi import APIRouter
from datetime import datetime

from api.models.responses import HealthResponse

router = APIRouter(prefix="/api/v1", tags=["System"])


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """
    Health check endpoint
    
    Returns:
        System health status
    """
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        services={
            "api": "running",
            "vector_store": "available",
            "llm": "configured"
        }
    )


@router.get("/version")
async def get_version():
    """
    Get API version
    
    Returns:
        API version information
    """
    return {
        "version": "1.0.0",
        "name": "RAGenius API",
        "description": "REST API for RAGenius - AI Research Assistant"
    }
