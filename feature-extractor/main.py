import json
import math
import time
import logging
from collections import Counter
from fastapi import FastAPI, Request, Response
import requests

ANOMALY_ENGINE_URL = "http://anomaly-engine:9003/analyze"
TIMEOUT = 0.5  # 500ms

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI()

@app.get("/health")
async def health():
    """Health check endpoint"""
    return {"status": "healthy", "service": "feature-extractor"}

@app.api_route("/extract", methods=["GET", "POST"])
async def extract(request: Request):
    start_time = time.time()
    client_ip = request.client.host if request.client else "unknown"
    
    rrsi_header = request.headers.get("x-rrsi")
    if not rrsi_header:
        logger.warning(f"Missing RRSI header from {client_ip}")
        return {"decision": "allow", "reason": "missing_rrsi"}

    rrsi = json.loads(rrsi_header)
    request_id = rrsi.get("request_id", f"req_{int(time.time()*1000)}")

    features = {
        "path_entropy": entropy(rrsi.get("raw_uri", "")),
        "query_length": rrsi.get("query_length", 0),
        "header_count": rrsi.get("header_count", 0),
        "ua_length": rrsi.get("user_agent_length", 0),
        "body_length": rrsi.get("body_length", 0),
        "is_tls": int(rrsi.get("transport", {}).get("is_tls", False)),
        "dst_port": rrsi.get("transport", {}).get("dst_port", 0),
        "client_ip": client_ip,
    }

    logger.info(f"[{request_id}] Extracted features: path_entropy={features['path_entropy']:.2f}, query_len={features['query_length']}, uri={rrsi.get('raw_uri', '')[:50]}")

    payload = {
        "request_id": request_id,
        "feature_view": "http_v1",
        "features": features
    }

    try:
        r = requests.post(ANOMALY_ENGINE_URL, json=payload, timeout=TIMEOUT)
        elapsed = time.time() - start_time
        
        if r.status_code == 200:
            result = r.json()
            logger.info(f"[{request_id}] ML decision: ALLOW (took {elapsed*1000:.0f}ms)")
            return result
        
        # Propagate block status
        logger.warning(f"[{request_id}] ML decision: BLOCK (status={r.status_code}, took {elapsed*1000:.0f}ms)")
        return Response(status_code=r.status_code)
    except Exception as e:
        elapsed = time.time() - start_time
        # Fail-open: allow traffic if ML chain fails
        logger.error(f"[{request_id}] ML pipeline error (fail-open): {str(e)} (took {elapsed*1000:.0f}ms)")
        return {
            "decision": "allow",
            "reason": "ml_timeout",
            "error": str(e)
        }
    
    
def entropy(s: str) -> float:
    """
    Compute Shannon entropy of a string.
    Used for detecting obfuscation and randomness in paths / queries.
    """
    if not s:
        return 0.0

    length = len(s)
    freq = Counter(s)

    ent = 0.0
    for count in freq.values():
        p = count / length
        ent -= p * math.log2(p)

    return ent