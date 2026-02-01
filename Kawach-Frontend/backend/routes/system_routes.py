"""
System and Health Check routes
Endpoints for system health and status monitoring
"""

from fastapi import APIRouter, HTTPException, Depends
import logging
from http_client import HTTPClient, get_http_client, HTTPError
from service_clients import ServiceClients
from models import (
    SystemHealthResponse, HealthCheckResponse, ServiceHealth
)
from datetime import datetime
import asyncio
import time
import psutil

router = APIRouter()
logger = logging.getLogger(__name__)

async def get_service_clients() -> ServiceClients:
    """Dependency to get service clients"""
    http_client = await get_http_client()
    return ServiceClients(http_client)

# ===========================
# System Health
# ===========================

@router.get("/health", response_model=SystemHealthResponse)
async def system_health(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Check health of all Kawach services
    
    Returns:
        SystemHealthResponse: Health status of all services
    """
    try:
        logger.info("Checking system health")
        
        # Check health of all services
        health_checks = [
            ("Admin API", clients.admin_api.health()),
            ("Rule Generation", clients.rule_generation.health()),
            ("ML Inference", clients.ml_inference.health()),
            ("Async Inference", clients.async_inference.health()),
            ("Dataset Generator", clients.dataset_generator.health()),
            ("Model Retrain", clients.model_retrain.health()),
            ("Decision API", clients.decision_api.health()),
            ("Anomaly Engine", clients.anomaly_engine.health()),
            ("Feature Extractor", clients.feature_extractor.health()),
        ]
        
        services = []
        healthy_count = 0
        
        async def timed_check(name: str, coro):
            start = time.perf_counter()
            try:
                result = await coro
                latency_ms = int((time.perf_counter() - start) * 1000)
                return name, result, latency_ms, None
            except Exception as e:
                latency_ms = int((time.perf_counter() - start) * 1000)
                return name, e, latency_ms, str(e)
        
        # Execute all health checks concurrently and capture latency
        results = await asyncio.gather(
            *[timed_check(name, check) for name, check in health_checks]
        )
        
        for name, result, latency_ms, error_msg in results:
            if isinstance(result, Exception):
                logger.warning(f"Service {name} health check failed: {error_msg}")
                services.append(ServiceHealth(
                    name=name,
                    status="down",
                    latency_ms=latency_ms,
                    error=error_msg
                ))
            else:
                logger.debug(f"Service {name} is healthy")
                services.append(ServiceHealth(
                    name=name,
                    status="healthy",
                    latency_ms=latency_ms
                ))
                healthy_count += 1
        
        return SystemHealthResponse(
            status="healthy" if healthy_count >= len(services) - 1 else "degraded",
            timestamp=datetime.utcnow(),
            services=services,
            healthy_count=healthy_count,
            total_services=len(services)
        )
    except Exception as e:
        logger.error(f"Unexpected error in system_health: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to check system health")

# ===========================
# Master Backend Health
# ===========================

@router.get("/ready", response_model=HealthCheckResponse)
async def readiness_check(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Readiness check - ensures master backend can reach critical services
    
    Returns:
        HealthCheckResponse: Ready status
    """
    try:
        logger.info("Running readiness check")
        
        # Check critical services (admin API and rule generation)
        critical_checks = [
            clients.admin_api.health(),
            clients.rule_generation.health(),
            clients.ml_inference.health(),
        ]
        
        results = await asyncio.gather(
            *critical_checks,
            return_exceptions=True
        )
        
        # If any critical service failed, return not ready
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Critical service check failed: {str(result)}")
                raise HTTPException(
                    status_code=503,
                    detail="Critical service unavailable"
                )
        
        return HealthCheckResponse(
            status="ready",
            service="kawach-master-backend"
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in readiness_check: {str(e)}", exc_info=True)
        raise HTTPException(status_code=503, detail="Service not ready")

# ===========================
# Liveness Check
# ===========================

@router.get("/live", response_model=HealthCheckResponse)
async def liveness_check():
    """
    Liveness check - simple check that master backend is running
    
    Returns:
        HealthCheckResponse: Live status
    """
    return HealthCheckResponse(
        status="alive",
        service="kawach-master-backend"
    )

# ===========================
# Service Status
# ===========================

@router.get("/services/{service_name}")
async def get_service_status(
    service_name: str,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get status of a specific service
    
    Args:
        service_name: Name of the service (admin_api, rule_generation, ml_inference, etc.)
    
    Returns:
        Service status and metadata
    """
    try:
        logger.info(f"Checking status of service: {service_name}")
        
        service_map = {
            "admin_api": ("Admin API", clients.admin_api),
            "rule_generation": ("Rule Generation", clients.rule_generation),
            "ml_inference": ("ML Inference", clients.ml_inference),
            "async_inference": ("Async Inference", clients.async_inference),
            "dataset_generator": ("Dataset Generator", clients.dataset_generator),
            "model_retrain": ("Model Retrain", clients.model_retrain),
            "decision_api": ("Decision API", clients.decision_api),
            "anomaly_engine": ("Anomaly Engine", clients.anomaly_engine),
            "feature_extractor": ("Feature Extractor", clients.feature_extractor),
        }
        
        if service_name not in service_map:
            raise HTTPException(
                status_code=404,
                detail=f"Unknown service: {service_name}"
            )
        
        display_name, client = service_map[service_name]
        
        try:
            result = await client.health()
            return {
                "service": display_name,
                "status": "healthy",
                "data": result
            }
        except HTTPError as e:
            return {
                "service": display_name,
                "status": "unhealthy",
                "error": e.message,
                "status_code": e.status_code
            }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Unexpected error in get_service_status: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Version Info
# ===========================

@router.get("/version")
async def get_version_info():
    """
    Get version information
    
    Returns:
        Version details
    """
    return {
        "master_backend_version": "1.0.0",
        "specification_version": "1.0.0",
        "last_updated": "2026-01-01",
        "features": [
            "Admin API proxy",
            "Rule generation coordination",
            "ML inference integration",
            "System health monitoring",
            "Dashboard data aggregation"
        ]
    }


# ===========================
# System Metrics
# ===========================

@router.get("/metrics")
async def get_system_metrics():
    """
    Get real system metrics from the host machine
    Includes CPU, Memory, Disk, and Network information
    """
    try:
        # CPU metrics
        cpu_percent = psutil.cpu_percent(interval=1)
        cpu_count_physical = psutil.cpu_count(logical=False)
        cpu_count_logical = psutil.cpu_count(logical=True)
        
        # Load average (not available on Windows)
        try:
            load_avg = psutil.getloadavg()
        except AttributeError:
            # Windows doesn't support getloadavg, use CPU percent as approximation
            load_avg = (cpu_percent / 100.0, cpu_percent / 100.0, cpu_percent / 100.0)
        
        # Memory metrics
        memory = psutil.virtual_memory()
        total_memory_gb = memory.total / (1024 ** 3)
        used_memory_gb = memory.used / (1024 ** 3)
        memory_percent = memory.percent
        
        # Disk metrics
        disk = psutil.disk_usage('/')
        total_disk_gb = disk.total / (1024 ** 3)
        used_disk_gb = disk.used / (1024 ** 3)
        disk_percent = disk.percent
        
        # Network metrics
        net_io = psutil.net_io_counters()
        
        return {
            "timestamp": datetime.now().isoformat(),
            "cpu": {
                "percent": cpu_percent,
                "physical_cores": cpu_count_physical,
                "logical_cores": cpu_count_logical,
                "load_average": {
                    "1min": round(load_avg[0], 2),
                    "5min": round(load_avg[1], 2),
                    "15min": round(load_avg[2], 2)
                }
            },
            "memory": {
                "total_gb": round(total_memory_gb, 2),
                "used_gb": round(used_memory_gb, 2),
                "available_gb": round(memory.available / (1024 ** 3), 2),
                "percent": memory_percent
            },
            "disk": {
                "total_gb": round(total_disk_gb, 2),
                "used_gb": round(used_disk_gb, 2),
                "free_gb": round(disk.free / (1024 ** 3), 2),
                "percent": disk_percent
            },
            "network": {
                "bytes_sent": net_io.bytes_sent,
                "bytes_recv": net_io.bytes_recv,
                "packets_sent": net_io.packets_sent,
                "packets_recv": net_io.packets_recv
            }
        }
    except Exception as e:
        logger.error(f"Failed to get system metrics: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Failed to get system metrics: {str(e)}")
