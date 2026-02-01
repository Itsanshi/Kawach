"""
Dataset Generator API routes
Endpoints for ML training dataset management
"""

from fastapi import APIRouter, HTTPException, Query, Depends, Path
import logging
from http_client import HTTPClient, get_http_client, HTTPError
from service_clients import ServiceClients
from models import (
    DatasetsListResponse, DatasetEntriesResponse, DatasetInfo,
    LogRequestData, UpdateClassificationRequest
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
async def dataset_generator_health(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get dataset generator API health status
    
    Returns:
        Health status including dataset count and processed requests
    """
    try:
        logger.info("Checking dataset generator health")
        result = await clients.dataset_generator.health()
        return result
    except HTTPError as e:
        logger.error(f"Dataset generator health check failed: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in dataset_generator_health: {str(e)}", exc_info=True)
        raise HTTPException(status_code=503, detail="Dataset generator service unavailable")


# ===========================
# List Datasets
# ===========================

@router.get("/", response_model=DatasetsListResponse)
async def list_datasets(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    List all available generated datasets
    
    Returns:
        DatasetsListResponse: List of available datasets with metadata
    """
    try:
        logger.info("Fetching available datasets")
        
        result = await clients.dataset_generator.list_datasets()
        
        datasets = [
            DatasetInfo(
                name=d.get("name", ""),
                date=d.get("date", ""),
                rows=d.get("rows", 0),
                path=d.get("path", ""),
                classification_counts=d.get("classification_counts")
            )
            for d in result.get("datasets", [])
        ]
        
        return DatasetsListResponse(datasets=datasets)
    except HTTPError as e:
        logger.error(f"Failed to fetch datasets: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in list_datasets: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# Get Dataset Entries
# ===========================

@router.get("/{date}")
async def get_dataset_entries(
    date: str = Path(..., description="Date in YYYY-MM-DD format", pattern=r"^\d{4}-\d{2}-\d{2}$"),
    limit: int = Query(100, ge=1, le=1000, description="Maximum entries to return"),
    offset: int = Query(0, ge=0, description="Offset for pagination"),
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get dataset entries for a specific date with pagination
    
    Args:
        date: Date in YYYY-MM-DD format
        limit: Maximum number of entries to return (default: 100)
        offset: Offset for pagination (default: 0)
    
    Returns:
        dict: Dataset entries with pagination info from core system
    """
    try:
        logger.info(f"Fetching dataset entries for {date} (limit={limit}, offset={offset})")
        
        result = await clients.dataset_generator.get_dataset_entries(date, limit, offset)
        
        # Forward response directly from core system
        return result
    except HTTPError as e:
        if e.status_code == 404:
            logger.warning(f"Dataset not found for date: {date}")
            raise HTTPException(status_code=404, detail=f"Dataset for {date} not found")
        logger.error(f"Failed to fetch dataset entries: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_dataset_entries: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# Log Request
# ===========================

@router.post("/log-request")
async def log_request(
    request: LogRequestData,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Log a raw HTTP request for dataset generation
    
    Args:
        request: LogRequestData with HTTP request details
    
    Returns:
        Status of the log operation
    """
    try:
        logger.info(f"Logging request {request.request_id} for dataset generation")
        
        result = await clients.dataset_generator.log_request(request.model_dump())
        
        return {
            "status": result.get("status", "logged"),
            "request_id": result.get("request_id", request.request_id)
        }
    except HTTPError as e:
        logger.error(f"Failed to log request: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in log_request: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# Update Classification
# ===========================

@router.post("/update-classification")
async def update_classification(
    request: UpdateClassificationRequest,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Update the classification for a request after decision is made
    
    Args:
        request: UpdateClassificationRequest with request_id and classification
    
    Returns:
        Status of the update operation
    """
    try:
        logger.info(f"Updating classification for {request.request_id} to {request.classification}")
        
        result = await clients.dataset_generator.update_classification(
            request.request_id,
            request.classification
        )
        
        return {
            "status": result.get("status", "updated"),
            "request_id": result.get("request_id", request.request_id)
        }
    except HTTPError as e:
        if e.status_code == 404:
            logger.warning(f"Request not found: {request.request_id}")
            raise HTTPException(status_code=404, detail="Request not found")
        logger.error(f"Failed to update classification: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in update_classification: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")
