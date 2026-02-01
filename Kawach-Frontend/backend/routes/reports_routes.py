"""
Reports API Routes
Proxy routes for reports data from external service
"""

from fastapi import APIRouter, Query, HTTPException
from typing import Optional
from http_client import get_http_client
from config import config

router = APIRouter()

# Base URL for reports service - uses Admin API which serves reports
REPORTS_SERVICE_URL = config.ADMIN_API_BASE_URL


@router.get("/summary")
async def get_reports_summary():
    """
    Get summary of all reports including async detections, datasets, and requests
    
    Proxies: {ADMIN_API_URL}/reports/summary
    """
    try:
        http_client = await get_http_client()
        response = await http_client.get(f"{REPORTS_SERVICE_URL}/reports/summary")
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch reports summary: {str(e)}")


@router.get("/async-detections")
async def get_async_detections(
    date: Optional[str] = Query(None, description="Date in YYYY-MM-DD format"),
    limit: Optional[int] = Query(100, description="Maximum number of detections to return")
):
    """
    Get async detection data for a specific date
    
    Proxies: {ADMIN_API_URL}/reports/async-detections
    
    Args:
        date: Date in YYYY-MM-DD format (defaults to today)
        limit: Maximum number of detections to return (default: 100)
    """
    try:
        http_client = await get_http_client()
        params = {}
        if date:
            params["date"] = date
        if limit:
            params["limit"] = limit
            
        response = await http_client.get(
            f"{REPORTS_SERVICE_URL}/reports/async-detections",
            params=params
        )
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch async detections: {str(e)}")


@router.get("/datasets")
async def get_datasets():
    """
    Get list of all datasets with metadata
    
    Proxies: {ADMIN_API_URL}/reports/datasets
    """
    try:
        http_client = await get_http_client()
        response = await http_client.get(f"{REPORTS_SERVICE_URL}/reports/datasets")
        return response
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch datasets: {str(e)}")
