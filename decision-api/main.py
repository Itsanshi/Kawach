from fastapi import FastAPI, Response
import logging
import json
import os
import requests as http_requests
from datetime import datetime
from pathlib import Path

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI()

# Log directories
BLOCKED_REQUESTS_DIR = Path("/logs/blocked-requests")
ALLOWED_REQUESTS_DIR = Path("/logs/allowed-requests")
RULE_QUEUE_DIR = Path("/logs/rule-generation-queue")

# Dataset generator URL
DATASET_GENERATOR_URL = "http://dataset-generator:9007"

# Create directories if they don't exist
BLOCKED_REQUESTS_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED_REQUESTS_DIR.mkdir(parents=True, exist_ok=True)
RULE_QUEUE_DIR.mkdir(parents=True, exist_ok=True)

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy", "service": "decision-api"}

@app.post("/decide")
def decide(result: dict):
    request_id = result.get("request_id", "unknown")
    score = float(result.get("anomaly_score", 0.0))
    reasons = result.get("reasons", [])
    features = result.get("features", {})
    
    logger.info(f"[{request_id}] Deciding: score={score:.2f}, reasons={reasons}")

    # Block on high score (threshold: 0.7)
    if score >= 0.7:
        logger.warning(f"[{request_id}] BLOCKING request (score={score:.2f} >= 0.7)")
        
        # Log blocked request with full details for rule generation
        log_blocked_request(request_id, score, reasons, features)
        
        return Response(status_code=403)

    logger.info(f"[{request_id}] ALLOWING request (score={score:.2f} < 0.7)")
    # Log allowed request for baselining and analytics
    log_allowed_request(request_id, score, reasons, features)
    return {"decision": "ALLOW", "request_id": request_id, "score": score}


def log_blocked_request(request_id: str, score: float, reasons: list, features: dict):
    """Log blocked request details for rule generation and admin review"""
    try:
        timestamp = datetime.utcnow()
        date_str = timestamp.strftime("%Y-%m-%d")
        client_ip = features.get("client_ip") or features.get("source_ip") or "unknown"
        
        # Create date-specific directory
        date_dir = BLOCKED_REQUESTS_DIR / date_str
        date_dir.mkdir(parents=True, exist_ok=True)
        
        # Prepare blocked request data
        blocked_data = {
            "request_id": request_id,
            "timestamp": timestamp.isoformat(),
            "anomaly_score": score,
            "reasons": reasons,
            "features": features,
            "client_ip": client_ip,
            "status": "pending_review",
            "rule_generated": False,
            "admin_approved": False
        }
        
        # Write to individual file
        blocked_file = date_dir / f"{request_id}.json"
        with open(blocked_file, 'w') as f:
            json.dump(blocked_data, f, indent=2)
        
        # Add to rule generation queue
        queue_file = RULE_QUEUE_DIR / f"pending-{date_str}.json"
        queue_entries = []
        
        # Read existing queue
        if queue_file.exists():
            with open(queue_file, 'r') as f:
                queue_entries = json.load(f)
        
        # Add new entry
        queue_entries.append({
            "request_id": request_id,
            "timestamp": timestamp.isoformat(),
            "score": score,
            "file_path": str(blocked_file),
            "client_ip": client_ip,
        })
        
        # Write updated queue
        with open(queue_file, 'w') as f:
            json.dump(queue_entries, f, indent=2)
        
        logger.info(f"[{request_id}] Logged blocked request to {blocked_file}")
        
        # Notify dataset generator about classification
        notify_dataset_generator(request_id, "anomalous")
        
    except Exception as e:
        logger.error(f"[{request_id}] Failed to log blocked request: {str(e)}")


def log_allowed_request(request_id: str, score: float, reasons: list, features: dict):
    """Log allowed (non-anomalous) request details for baselining and model retraining"""
    try:
        timestamp = datetime.utcnow()
        date_str = timestamp.strftime("%Y-%m-%d")
        client_ip = features.get("client_ip") or features.get("source_ip") or "unknown"

        # Create date-specific directory
        date_dir = ALLOWED_REQUESTS_DIR / date_str
        date_dir.mkdir(parents=True, exist_ok=True)

        # Prepare allowed request data
        allowed_data = {
            "request_id": request_id,
            "timestamp": timestamp.isoformat(),
            "anomaly_score": score,
            "reasons": reasons,
            "features": features,
            "client_ip": client_ip,
            "status": "allowed"
        }

        # Write to individual file
        allowed_file = date_dir / f"{request_id}.json"
        with open(allowed_file, 'w') as f:
            json.dump(allowed_data, f, indent=2)

        logger.info(f"[{request_id}] Logged allowed request to {allowed_file}")
        
        # Notify dataset generator about classification
        notify_dataset_generator(request_id, "normal")

    except Exception as e:
        logger.error(f"[{request_id}] Failed to log allowed request: {str(e)}")


def notify_dataset_generator(request_id: str, classification: str):
    """Notify dataset generator about classification decision"""
    try:
        http_requests.post(
            f"{DATASET_GENERATOR_URL}/update-classification",
            json={"request_id": request_id, "classification": classification},
            timeout=0.5
        )
        logger.debug(f"[{request_id}] Notified dataset generator: {classification}")
    except Exception as e:
        logger.debug(f"[{request_id}] Dataset generator notification failed: {e}")
