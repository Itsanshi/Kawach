"""
ML Model routes
Endpoints for model management and inference
"""

from fastapi import APIRouter, HTTPException, Depends, Query
from typing import List, Dict, Any
import logging
from http_client import HTTPClient, get_http_client, HTTPError
from service_clients import ServiceClients
from models import (
    ModelPredictionRequest, ModelPredictionResponse,
    ModelBatchPredictionRequest, ModelBatchPredictionResponse,
    ModelInfo, ModelsListResponse, ModelPrediction
)

router = APIRouter()
logger = logging.getLogger(__name__)

async def get_service_clients() -> ServiceClients:
    """Dependency to get service clients"""
    http_client = await get_http_client()
    return ServiceClients(http_client)

# ===========================
# List Models
# ===========================

@router.get("/available", response_model=ModelsListResponse)
async def list_available_models(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get list of available ML models
    
    Returns:
        ModelsListResponse: List of available models
    """
    try:
        logger.info("Fetching available models")
        
        result = await clients.ml_inference.list_models()
        
        return ModelsListResponse(
            models=result.get("models", []),
            total=result.get("total", 0)
        )
    except HTTPError as e:
        logger.error(f"Failed to fetch models: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in list_available_models: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Model Info
# ===========================

@router.get("/{model_name}/info")
async def get_model_info(
    model_name: str,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get detailed information about a specific model
    
    Args:
        model_name: Name of the model
    
    Returns:
        dict: Model details and metadata from core system
    """
    try:
        logger.info(f"Fetching info for model {model_name}")
        
        result = await clients.ml_inference.get_model_info(model_name)
        
        # Forward response directly from core system
        return result
    except HTTPError as e:
        if e.status_code == 404:
            logger.warning(f"Model not found: {model_name}")
            raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
        logger.error(f"Failed to fetch model info: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_model_info: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Load Model
# ===========================

@router.post("/{model_name}/load")
async def load_model(
    model_name: str,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Load an ML model into memory
    
    Args:
        model_name: Name of the model to load
    
    Returns:
        Status of the load operation
    """
    try:
        logger.info(f"Loading model {model_name}")
        
        result = await clients.ml_inference.load_model(model_name)
        
        return {
            "status": "success",
            "message": result.get("message", f"Model '{model_name}' loaded successfully"),
            "model_name": model_name
        }
    except HTTPError as e:
        logger.error(f"Failed to load model: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in load_model: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Unload Model
# ===========================

@router.post("/{model_name}/unload")
async def unload_model(
    model_name: str,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Unload an ML model from memory
    
    Args:
        model_name: Name of the model to unload
    
    Returns:
        Status of the unload operation
    """
    try:
        logger.info(f"Unloading model {model_name}")
        
        result = await clients.ml_inference.unload_model(model_name)
        
        return {
            "status": "success",
            "message": result.get("message", f"Model '{model_name}' unloaded successfully"),
            "model_name": model_name
        }
    except HTTPError as e:
        logger.error(f"Failed to unload model: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in unload_model: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Single Prediction
# ===========================

@router.post("/{model_name}/predict", response_model=ModelPredictionResponse)
async def make_prediction(
    model_name: str,
    request: ModelPredictionRequest,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Make a single prediction using an ML model
    
    Args:
        model_name: Name of the model to use
        request: ModelPredictionRequest with feature data
    
    Returns:
        ModelPredictionResponse: Prediction result
    """
    try:
        logger.info(f"Making prediction with model {model_name}")
        
        result = await clients.ml_inference.predict(
            model_name,
            request.data.model_dump()
        )
        
        return ModelPredictionResponse(
            prediction=result.get("prediction"),
            prediction_encoded=result.get("prediction_encoded"),
            probabilities=result.get("probabilities", {}),
            confidence=result.get("confidence", 0.0)
        )
    except HTTPError as e:
        if e.status_code == 404:
            logger.warning(f"Model not found: {model_name}")
            raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
        logger.error(f"Failed to make prediction: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in make_prediction: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")

# ===========================
# Batch Predictions
# ===========================

@router.post("/{model_name}/predict-batch", response_model=ModelBatchPredictionResponse)
async def make_batch_predictions(
    model_name: str,
    request: ModelBatchPredictionRequest,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Make batch predictions using an ML model
    
    Args:
        model_name: Name of the model to use
        request: ModelBatchPredictionRequest with list of feature data
    
    Returns:
        ModelBatchPredictionResponse: Batch prediction results
    """
    try:
        logger.info(f"Making batch predictions with model {model_name} ({len(request.data)} samples)")
        
        result = await clients.ml_inference.predict_batch(
            model_name,
            [item.model_dump() for item in request.data]
        )
        
        predictions = [
            ModelPrediction(
                prediction=pred.get("prediction"),
                prediction_encoded=pred.get("prediction_encoded"),
                probabilities=pred.get("probabilities", {}),
                confidence=pred.get("confidence", 0.0)
            )
            for pred in result.get("predictions", [])
        ]
        
        return ModelBatchPredictionResponse(
            predictions=predictions,
            total=result.get("total", len(request.data)),
            success=result.get("success", 0),
            failed=result.get("failed", 0)
        )
    except HTTPError as e:
        if e.status_code == 404:
            logger.warning(f"Model not found: {model_name}")
            raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
        logger.error(f"Failed to make batch predictions: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in make_batch_predictions: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# CSIC Model Predictions
# ===========================

@router.post("/csic/predict", response_model=ModelPredictionResponse)
async def csic_single_prediction(
    request: ModelPredictionRequest,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Make a single prediction using the CSIC Random Forest model
    
    This is a dedicated endpoint for CSIC model predictions.
    
    Args:
        request: ModelPredictionRequest with feature data
    
    Returns:
        ModelPredictionResponse: Prediction result
    """
    try:
        logger.info("Making prediction with CSIC model")
        
        result = await clients.ml_inference.predict(
            "csic_rf_model",
            request.data.model_dump()
        )
        
        return ModelPredictionResponse(
            prediction=result.get("prediction"),
            prediction_encoded=result.get("prediction_encoded"),
            probabilities=result.get("probabilities", {}),
            confidence=result.get("confidence", 0.0)
        )
    except HTTPError as e:
        logger.error(f"Failed to make CSIC prediction: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in csic_single_prediction: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


@router.post("/csic/predict-batch", response_model=ModelBatchPredictionResponse)
async def csic_batch_prediction(
    request: ModelBatchPredictionRequest,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Make batch predictions using the CSIC Random Forest model
    
    Args:
        request: ModelBatchPredictionRequest with list of feature data
    
    Returns:
        ModelBatchPredictionResponse: Batch prediction results
    """
    try:
        logger.info(f"Making batch prediction with CSIC model ({len(request.data)} samples)")
        
        result = await clients.ml_inference.predict_batch(
            "csic_rf_model",
            [item.model_dump() for item in request.data]
        )
        
        predictions = [
            ModelPrediction(
                prediction=pred.get("prediction"),
                prediction_encoded=pred.get("prediction_encoded"),
                probabilities=pred.get("probabilities", {}),
                confidence=pred.get("confidence", 0.0)
            )
            for pred in result.get("predictions", [])
        ]
        
        return ModelBatchPredictionResponse(
            predictions=predictions,
            total=result.get("total", len(request.data)),
            success=result.get("success", 0),
            failed=result.get("failed", 0)
        )
    except HTTPError as e:
        logger.error(f"Failed to make CSIC batch prediction: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in csic_batch_prediction: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")
