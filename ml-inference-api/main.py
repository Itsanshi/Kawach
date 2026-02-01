from fastapi import FastAPI, HTTPException
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import List, Dict, Any, Optional
import uvicorn
import logging
from pathlib import Path

from model_inference import ModelInferenceEngine

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Kawach ML Inference API",
    description="Multi-model inference API for security threat detection",
    version="1.0.0"
)

# Initialize model inference engine
MODEL_DIR = Path("./models")
MODEL_DIR.mkdir(exist_ok=True)

inference_engine = ModelInferenceEngine(model_dir=MODEL_DIR)


# Request/Response Models
class InferenceRequest(BaseModel):
    """Single inference request"""
    data: Dict[str, Any] = Field(..., description="Feature data for inference")
    
    class Config:
        json_schema_extra = {
            "example": {
                "data": {
                    "method": "GET",
                    "url": "/admin",
                    "normalizedURL": "/admin",
                    "payload": "",
                    "headers": "User-Agent: Mozilla/5.0"
                }
            }
        }


class BatchInferenceRequest(BaseModel):
    """Batch inference request"""
    data: List[Dict[str, Any]] = Field(..., description="List of feature data for batch inference")
    
    class Config:
        json_schema_extra = {
            "example": {
                "data": [
                    {
                        "method": "GET",
                        "url": "/admin",
                        "normalizedURL": "/admin",
                        "payload": "",
                        "headers": "User-Agent: Mozilla/5.0"
                    },
                    {
                        "method": "POST",
                        "url": "/login",
                        "normalizedURL": "/login",
                        "payload": "username=admin&password=123",
                        "headers": "Content-Type: application/x-www-form-urlencoded"
                    }
                ]
            }
        }


class PredictionResponse(BaseModel):
    """Single prediction response"""
    prediction: str = Field(..., description="Predicted class label")
    prediction_encoded: int = Field(..., description="Encoded prediction value")
    probabilities: Dict[str, float] = Field(..., description="Class probabilities")
    confidence: float = Field(..., description="Confidence score")


class BatchPredictionResponse(BaseModel):
    """Batch prediction response"""
    predictions: List[PredictionResponse]
    total: int
    success: int
    failed: int


# Health check endpoint
@app.get("/")
@app.get("/health")
async def health_check():
    """Health check endpoint"""
    available_models = inference_engine.list_available_models()
    return {
        "status": "healthy",
        "service": "Kawach ML Inference API",
        "available_models": available_models,
        "total_models": len(available_models)
    }


# List available models
@app.get("/models")
async def list_models():
    """List all available models"""
    try:
        models = inference_engine.list_available_models()
        return {
            "models": models,
            "total": len(models)
        }
    except Exception as e:
        logger.error(f"Error listing models: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error listing models: {str(e)}")


# Load model endpoint
@app.post("/models/{model_name}/load")
async def load_model(model_name: str):
    """Load a specific model"""
    try:
        success = inference_engine.load_model(model_name)
        if success:
            return {
                "status": "success",
                "message": f"Model '{model_name}' loaded successfully",
                "model_name": model_name
            }
        else:
            raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found")
    except Exception as e:
        logger.error(f"Error loading model {model_name}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error loading model: {str(e)}")


# Unload model endpoint
@app.delete("/models/{model_name}/unload")
async def unload_model(model_name: str):
    """Unload a specific model from memory"""
    try:
        success = inference_engine.unload_model(model_name)
        if success:
            return {
                "status": "success",
                "message": f"Model '{model_name}' unloaded successfully",
                "model_name": model_name
            }
        else:
            raise HTTPException(status_code=404, detail=f"Model '{model_name}' not loaded")
    except Exception as e:
        logger.error(f"Error unloading model {model_name}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error unloading model: {str(e)}")


# Single inference endpoint for CSIC model
@app.post("/predict/csic", response_model=PredictionResponse)
async def predict_csic(request: InferenceRequest):
    """Single inference using CSIC Random Forest model"""
    try:
        result = inference_engine.predict("csic_rf_model", request.data)
        return result
    except ValueError as e:
        logger.error(f"Validation error in CSIC prediction: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error in CSIC prediction: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")


# Batch inference endpoint for CSIC model
@app.post("/predict/csic/batch", response_model=BatchPredictionResponse)
async def predict_csic_batch(request: BatchInferenceRequest):
    """Batch inference using CSIC Random Forest model"""
    try:
        results = inference_engine.predict_batch("csic_rf_model", request.data)
        
        success_count = sum(1 for r in results if r is not None)
        failed_count = len(results) - success_count
        
        # Filter out None values (failed predictions)
        valid_results = [r for r in results if r is not None]
        
        return {
            "predictions": valid_results,
            "total": len(results),
            "success": success_count,
            "failed": failed_count
        }
    except Exception as e:
        logger.error(f"Error in CSIC batch prediction: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Batch prediction error: {str(e)}")


# Generic single inference endpoint
@app.post("/predict/{model_name}", response_model=PredictionResponse)
async def predict_generic(model_name: str, request: InferenceRequest):
    """Generic single inference endpoint for any loaded model"""
    try:
        result = inference_engine.predict(model_name, request.data)
        return result
    except ValueError as e:
        logger.error(f"Validation error in {model_name} prediction: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error in {model_name} prediction: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")


# Generic batch inference endpoint
@app.post("/predict/{model_name}/batch", response_model=BatchPredictionResponse)
async def predict_generic_batch(model_name: str, request: BatchInferenceRequest):
    """Generic batch inference endpoint for any loaded model"""
    try:
        results = inference_engine.predict_batch(model_name, request.data)
        
        success_count = sum(1 for r in results if r is not None)
        failed_count = len(results) - success_count
        
        # Filter out None values (failed predictions)
        valid_results = [r for r in results if r is not None]
        
        return {
            "predictions": valid_results,
            "total": len(results),
            "success": success_count,
            "failed": failed_count
        }
    except Exception as e:
        logger.error(f"Error in {model_name} batch prediction: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Batch prediction error: {str(e)}")


# Model info endpoint
@app.get("/models/{model_name}/info")
async def get_model_info(model_name: str):
    """Get information about a specific model"""
    try:
        info = inference_engine.get_model_info(model_name)
        if info:
            return info
        else:
            raise HTTPException(status_code=404, detail=f"Model '{model_name}' not found or not loaded")
    except Exception as e:
        logger.error(f"Error getting model info for {model_name}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Error getting model info: {str(e)}")


if __name__ == "__main__":
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=9010,
        reload=True,
        log_level="info"
    )
