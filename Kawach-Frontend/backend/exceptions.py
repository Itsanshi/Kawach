"""
Custom exceptions and error handling utilities
Centralized exception definitions used throughout the backend
"""

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse
import logging
from typing import Optional, Dict, Any

logger = logging.getLogger(__name__)

# ===========================
# Custom Exceptions
# ===========================

class KawachException(Exception):
    """Base exception for Kawach backend"""
    
    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)

class ServiceUnavailableError(KawachException):
    """Raised when an external service is unavailable"""
    
    def __init__(self, service_name: str, message: Optional[str] = None):
        msg = message or f"Service '{service_name}' is unavailable"
        super().__init__(msg, 503)
        self.service_name = service_name

class InvalidRequestError(KawachException):
    """Raised when request data is invalid"""
    
    def __init__(self, message: str, details: Optional[Dict[str, Any]] = None):
        super().__init__(message, 400)
        self.details = details or {}

class ResourceNotFoundError(KawachException):
    """Raised when a resource is not found"""
    
    def __init__(self, resource_type: str, resource_id: str):
        message = f"{resource_type} '{resource_id}' not found"
        super().__init__(message, 404)
        self.resource_type = resource_type
        self.resource_id = resource_id

class UnauthorizedError(KawachException):
    """Raised when authorization fails"""
    
    def __init__(self, message: str = "Unauthorized"):
        super().__init__(message, 401)

class ForbiddenError(KawachException):
    """Raised when access is forbidden"""
    
    def __init__(self, message: str = "Forbidden"):
        super().__init__(message, 403)

class ConflictError(KawachException):
    """Raised when there's a conflict"""
    
    def __init__(self, message: str):
        super().__init__(message, 409)

class ValidationError(KawachException):
    """Raised when validation fails"""
    
    def __init__(self, message: str, field: Optional[str] = None):
        super().__init__(message, 422)
        self.field = field

# ===========================
# Exception Handlers
# ===========================

async def kawach_exception_handler(request: Request, exc: KawachException):
    """Handle KawachException"""
    logger.error(f"KawachException: {exc.message}", exc_info=True)
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.message,
            "status_code": exc.status_code,
            "error_type": exc.__class__.__name__,
            "path": str(request.url.path)
        }
    )

async def http_exception_handler(request: Request, exc: HTTPException):
    """Handle HTTPException"""
    logger.error(f"HTTPException: {exc.detail}", exc_info=True)
    
    return JSONResponse(
        status_code=exc.status_code,
        content={
            "detail": exc.detail,
            "status_code": exc.status_code,
            "error_type": "HTTPException",
            "path": str(request.url.path)
        }
    )

async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions"""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "status_code": 500,
            "error_type": "InternalServerError",
            "path": str(request.url.path)
        }
    )

# ===========================
# Error Response Helper
# ===========================

def create_error_response(
    message: str,
    status_code: int = 500,
    error_type: str = "Error",
    details: Optional[Dict[str, Any]] = None
) -> Dict[str, Any]:
    """
    Create standardized error response
    
    Args:
        message: Error message
        status_code: HTTP status code
        error_type: Type of error
        details: Additional error details
    
    Returns:
        Error response dictionary
    """
    response = {
        "detail": message,
        "status_code": status_code,
        "error_type": error_type
    }
    
    if details:
        response["details"] = details
    
    return response
