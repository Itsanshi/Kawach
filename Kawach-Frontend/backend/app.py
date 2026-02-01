"""
Kawach Master Backend - Main Application Entry Point
Coordinates between Frontend and all Kawach services
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from dotenv import load_dotenv
import os
import logging
from pathlib import Path
import json

# Load environment variables
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Import routes
from routes import admin_routes, rules_routes, models_routes, system_routes
from routes import async_inference_routes, datasets_routes, retrain_routes, reports_routes

# Initialize FastAPI app
app = FastAPI(
    title="Kawach Master Backend",
    description="Central coordinator for Kawach security platform",
    version="1.0.0"
)

# Configure CORS
cors_origins = os.getenv('CORS_ORIGINS', 'http://localhost:3000,http://localhost:8000').split(',')
app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response logging middleware
@app.middleware("http")
async def log_requests(request: Request, call_next):
    """Log all requests and responses"""
    if request.method in ["POST", "PUT", "PATCH"]:
        try:
            # Starlette caches the body after first read, so downstream calls to request.body() still work
            await request.body()
        except Exception:
            pass
    
    logger.info(f"→ {request.method} {request.url.path}")
    
    response = await call_next(request)
    
    logger.info(f"← {request.method} {request.url.path} | Status: {response.status_code}")
    
    return response

# Include routers
app.include_router(admin_routes.router, prefix="/api/admin", tags=["Admin"])
app.include_router(rules_routes.router, prefix="/api/rules", tags=["Rules"])
app.include_router(models_routes.router, prefix="/api/models", tags=["Models"])
app.include_router(system_routes.router, prefix="/api/system", tags=["System"])
app.include_router(async_inference_routes.router, prefix="/api/async-inference", tags=["Async Inference"])
app.include_router(datasets_routes.router, prefix="/api/datasets", tags=["Datasets"])
app.include_router(retrain_routes.router, prefix="/api/retrain", tags=["Model Retrain"])
app.include_router(reports_routes.router, prefix="/api/reports", tags=["Reports"])

# Root endpoint
@app.get("/")
async def root():
    """Root endpoint - provides API info"""
    return {
        "name": "Kawach Master Backend",
        "version": "2.0.0",
        "status": "operational",
        "endpoints": {
            "admin": "/api/admin",
            "rules": "/api/rules",
            "models": "/api/models",
            "system": "/api/system",
            "async_inference": "/api/async-inference",
            "datasets": "/api/datasets",
            "retrain": "/api/retrain",
            "reports": "/api/reports",
            "health": "/health",
            "docs": "/docs"
        }
    }

# Health check endpoint
@app.get("/health")
async def health():
    """System health check"""
    return {
        "status": "healthy",
        "service": "kawach-master-backend"
    }

# Global exception handler
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """Handle unexpected exceptions"""
    logger.error(f"Unhandled exception: {str(exc)}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error",
            "status_code": 500,
            "error_type": "InternalServerError"
        }
    )

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv('BACKEND_PORT', 8000))
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=port,
        reload=os.getenv('ENV', 'development') == 'development'
    )
