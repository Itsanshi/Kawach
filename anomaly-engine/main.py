from fastapi import FastAPI, Response, HTTPException
from pydantic import BaseModel
from typing import Dict, Any, Optional
import requests
import logging
import time
import sys
from pathlib import Path

# Add ml-inference-api to path for model loading
sys.path.insert(0, '/app')

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI()

# ============================================================
# Initialize ML Model Inference Engine
# ============================================================
try:
    from model_inference import ModelInferenceEngine
    
    # Load models from shared location
    model_dir = Path("/app/models")
    if not model_dir.exists():
        model_dir = Path("./models")
    
    inference_engine = ModelInferenceEngine(model_dir=model_dir)
    logger.info(f"ML Inference Engine initialized with models: {inference_engine.list_available_models()}")
except Exception as e:
    logger.warning(f"Failed to initialize ML Inference Engine: {str(e)}")
    inference_engine = None


# ============================================================
# Request/Response Models
# ============================================================
class InlineInferenceRequest(BaseModel):
    """Request for inline model inference"""
    request_id: str
    model_name: str  # 'phishing_rf_model' or 'csic_rf_model'
    features: Dict[str, Any]


class InlineInferenceResponse(BaseModel):
    """Response from inline model inference"""
    request_id: str
    model_name: str
    prediction: str
    confidence: float
    probabilities: Dict[str, float]
    malicious: bool
    decision: str  # 'ALLOW' or 'BLOCK'

@app.get("/health")
async def health():
    """Health check endpoint"""
    models_available = inference_engine.list_available_models() if inference_engine else []
    return {
        "status": "healthy",
        "service": "anomaly-engine",
        "ml_models": models_available
    }


# ============================================================
# INLINE MODEL INFERENCE ENDPOINTS (Real-time Detection)
# ============================================================

@app.post("/inline/inference", response_model=InlineInferenceResponse)
async def inline_inference(request: InlineInferenceRequest):
    """
    Real-time inline model inference for phishing or CSIC detection
    
    Args:
        request: Contains model_name, request_id, and extracted features
        
    Returns:
        Prediction result with confidence and decision
    """
    if not inference_engine:
        raise HTTPException(status_code=503, detail="ML Inference Engine not initialized")
    
    start_time = time.time()
    request_id = request.request_id
    model_name = request.model_name
    
    try:
        # Validate model name
        if model_name not in ['phishing_rf_model', 'csic_rf_model']:
            raise HTTPException(
                status_code=400,
                detail=f"Unsupported model: {model_name}. Use 'phishing_rf_model' or 'csic_rf_model'"
            )
        
        # Check if model is loaded
        if model_name not in inference_engine.list_available_models():
            logger.warning(f"[{request_id}] Model {model_name} not loaded, attempting to load...")
            success = inference_engine.load_model(model_name)
            if not success:
                raise HTTPException(status_code=503, detail=f"Model {model_name} not found")
        
        # Run inference
        prediction_result = inference_engine.predict(model_name, request.features)
        
        elapsed = time.time() - start_time
        
        # Extract prediction details
        prediction = prediction_result['prediction']
        confidence = prediction_result['confidence']
        probabilities = prediction_result['probabilities']
        
        # Determine if malicious (binary decision)
        # Check for various malicious labels depending on model
        prediction_lower = str(prediction).lower()
        malicious = False
        
        # For binary classification models (prediction 0 or 1):
        # - 0 = benign/normal
        # - 1 = malicious/anomalous
        # Only mark as malicious if prediction is '1' with high confidence
        try:
            if int(float(prediction)) == 1:
                malicious = True
        except (ValueError, TypeError):
            # For text labels, check for malicious keywords
            malicious_keywords = ['anomalous', 'malicious', 'phishing', 'attack', 'threat', 'bad', 'evil']
            if any(keyword in prediction_lower for keyword in malicious_keywords):
                malicious = True
        
        # Model-specific confidence thresholds to reduce false positives
        # CSIC model has known issues with encoding mismatches - require very high confidence
        # The model was trained on specific CSIC 2010 dataset and doesn't generalize well
        # Phishing model threshold set high (0.95) to minimize false positives
        PHISHING_CONFIDENCE_THRESHOLD = 0.95
        CSIC_CONFIDENCE_THRESHOLD = 0.98
        
        confidence_threshold = CSIC_CONFIDENCE_THRESHOLD if model_name == 'csic_rf_model' else PHISHING_CONFIDENCE_THRESHOLD
        
        # Only block if malicious AND confidence exceeds threshold
        decision = 'BLOCK' if malicious and confidence > confidence_threshold else 'ALLOW'
        
        logger.info(f"[{request_id}] {model_name} inference: {prediction} (confidence: {confidence:.3f}, malicious: {malicious}, threshold: {confidence_threshold}) "
                   f"→ {decision} (took {elapsed*1000:.0f}ms)")
        
        return InlineInferenceResponse(
            request_id=request_id,
            model_name=model_name,
            prediction=prediction,
            confidence=confidence,
            probabilities=probabilities,
            malicious=malicious,
            decision=decision
        )
        
    except HTTPException:
        raise
    except Exception as e:
        elapsed = time.time() - start_time
        logger.error(f"[{request_id}] Inference error: {str(e)} (took {elapsed*1000:.0f}ms)")
        raise HTTPException(status_code=500, detail=f"Inference error: {str(e)}")


@app.post("/analyze")
def analyze(payload: dict):
    start_time = time.time()
    request_id = payload.get("request_id", "unknown")
    features = payload.get("features", {})
    
    score = 0.0
    reasons = []

    path_entropy = features.get("path_entropy", 0)
    query_length = features.get("query_length", 0)
    
    if path_entropy > 3:
        score += 0.6
        reasons.append(f"High path entropy ({path_entropy:.2f})")

    if query_length > 10:
        score += 0.3
        reasons.append(f"Long query string ({query_length})")

    logger.info(f"[{request_id}] Anomaly score: {score:.2f}, reasons: {reasons}")

    decision = {
        "request_id": request_id,
        "anomaly_score": score,
        "reasons": reasons,
        "features": features  # Pass features for logging
    }

    try:
        r = requests.post("http://decision-api:9004/decide", json=decision, timeout=1.0)
        elapsed = time.time() - start_time
        
        # Propagate decision-api result correctly
        if r.status_code == 200:
            logger.info(f"[{request_id}] Decision: ALLOW (took {elapsed*1000:.0f}ms)")
            return r.json()
        else:
            logger.warning(f"[{request_id}] Decision: BLOCK (status={r.status_code}, took {elapsed*1000:.0f}ms)")
            return Response(status_code=r.status_code)
    except Exception as e:
        elapsed = time.time() - start_time
        logger.error(f"[{request_id}] Decision API error: {str(e)} (took {elapsed*1000:.0f}ms)")
        # Propagate error as 500 to trigger fail-open upstream
        return Response(status_code=500)
