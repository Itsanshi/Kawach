"""
Async Inference API routes
Endpoints for DDoS and PortScan detection
"""

from fastapi import APIRouter, HTTPException, Query, Depends
import logging
from http_client import HTTPClient, get_http_client, HTTPError
from service_clients import ServiceClients
from models import (
    RecentDetectionsResponse, AlertsResponse,
    ManualInferenceRequest, ManualInferenceResponse,
    DetectionResult
)

router = APIRouter()
logger = logging.getLogger(__name__)


async def get_service_clients() -> ServiceClients:
    """Dependency to get service clients"""
    http_client = await get_http_client()
    return ServiceClients(http_client)


# ===========================
# Health Check
# ===========================

@router.get("/health")
async def async_inference_health(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get async inference API health status
    
    Returns:
        Health status including loaded models and detection count
    """
    try:
        logger.info("Checking async inference health")
        result = await clients.async_inference.health()
        return result
    except HTTPError as e:
        logger.error(f"Async inference health check failed: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in async_inference_health: {str(e)}", exc_info=True)
        raise HTTPException(status_code=503, detail="Async inference service unavailable")


# ===========================
# Recent Detections
# ===========================

@router.get("/detections/recent", response_model=RecentDetectionsResponse)
async def get_recent_detections(
    limit: int = Query(10, ge=1, le=100, description="Number of recent detections to return"),
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get recent async detection results
    
    Args:
        limit: Maximum number of detections to return (default: 10)
    
    Returns:
        RecentDetectionsResponse: List of recent detections with total count
    """
    try:
        logger.info(f"Fetching recent detections (limit={limit})")
        
        result = await clients.async_inference.get_recent_detections(limit)
        
        return RecentDetectionsResponse(
            detections=result.get("detections", []),
            total=result.get("total", 0)
        )
    except HTTPError as e:
        logger.error(f"Failed to fetch recent detections: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_recent_detections: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# Alerts
# ===========================

@router.get("/detections/alerts", response_model=AlertsResponse)
async def get_alerts(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get only attack detections (alerts)
    
    Returns:
        AlertsResponse: List of alerts with total count
    """
    try:
        logger.info("Fetching detection alerts")
        
        result = await clients.async_inference.get_alerts()
        
        return AlertsResponse(
            alerts=result.get("alerts", []),
            total_alerts=result.get("total_alerts", 0)
        )
    except HTTPError as e:
        logger.error(f"Failed to fetch alerts: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_alerts: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# Manual Inference
# ===========================

@router.post("/inference/manual", response_model=ManualInferenceResponse)
async def manual_inference(
    request: ManualInferenceRequest,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Trigger inference manually with provided Zeek flow features (for testing)
    
    Args:
        request: ManualInferenceRequest with Zeek flow features
    
    Returns:
        ManualInferenceResponse: DDoS and PortScan detection results
    """
    try:
        logger.info("Triggering manual inference")
        
        result = await clients.async_inference.manual_inference(request.features)
        
        return ManualInferenceResponse(
            ddos_detection=DetectionResult(
                prediction=result["ddos_detection"]["prediction"],
                confidence=result["ddos_detection"]["confidence"],
                probabilities=result["ddos_detection"]["probabilities"],
                is_attack=result["ddos_detection"]["is_attack"]
            ),
            portscan_detection=DetectionResult(
                prediction=result["portscan_detection"]["prediction"],
                confidence=result["portscan_detection"]["confidence"],
                probabilities=result["portscan_detection"]["probabilities"],
                is_attack=result["portscan_detection"]["is_attack"]
            ),
            alert=result.get("alert", False)
        )
    except HTTPError as e:
        logger.error(f"Failed to perform manual inference: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except KeyError as e:
        logger.error(f"Invalid response structure from async inference: {str(e)}")
        raise HTTPException(status_code=500, detail="Invalid response from inference service")
    except Exception as e:
        logger.error(f"Unexpected error in manual_inference: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")
