"""
Health Check and Monitoring Routes

FastAPI routes for health checks, metrics, and monitoring.
"""
from fastapi import APIRouter, Response
from typing import Dict, Any

from core.health import health_check, get_readiness_probe, get_liveness_probe
from monitoring.metrics import metrics_collector

router = APIRouter(tags=["monitoring"])


@router.get("/health", summary="Health Check")
async def health() -> Dict[str, Any]:
    """
    Comprehensive health check
    
    Returns system health status with detailed component checks.
    """
    return health_check.check_health()


@router.get("/health/ready", summary="Readiness Probe")
async def readiness() -> Dict[str, Any]:
    """
    Kubernetes readiness probe
    
    Indicates if the service is ready to accept traffic.
    Critical components must be healthy.
    """
    return get_readiness_probe()


@router.get("/health/live", summary="Liveness Probe")
async def liveness() -> Dict[str, Any]:
    """
    Kubernetes liveness probe
    
    Indicates if the service is alive and running.
    If this fails, Kubernetes will restart the pod.
    """
    return get_liveness_probe()


@router.get("/metrics", summary="Prometheus Metrics")
async def metrics() -> Response:
    """
    Export metrics in Prometheus format
    
    Used by Prometheus to scrape application metrics.
    """
    metrics_text = metrics_collector.export_prometheus()
    return Response(
        content=metrics_text,
        media_type="text/plain; version=0.0.4; charset=utf-8"
    )


@router.get("/metrics/json", summary="Metrics as JSON")
async def metrics_json() -> Dict[str, Any]:
    """
    Get metrics as JSON
    
    Useful for debugging and custom monitoring dashboards.
    """
    return metrics_collector.get_metrics()
