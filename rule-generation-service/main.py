"""
Rule Generation Service - WAF-Agnostic Rule Generator
Supports multiple WAF types through adapter pattern
"""

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, List, Any
import json
import logging
from pathlib import Path
from datetime import datetime
from waf_adapters import WAFAdapterFactory

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Rule Generation Service", version="1.0.0")

# Directories
CORRELATED_DIR = Path("/logs/correlated")
RULE_QUEUE_DIR = Path("/logs/rule-generation-queue")
GENERATED_RULES_DIR = Path("/logs/generated-rules")
GENERATED_RULES_DIR.mkdir(parents=True, exist_ok=True)
RULE_QUEUE_DIR.mkdir(parents=True, exist_ok=True)


class RuleGenerationRequest(BaseModel):
    request_id: str
    waf_type: str = "modsecurity"  # modsecurity, nginx, cloudflare, aws_waf, custom
    severity: str = "HIGH"
    action: str = "block"  # block, log, challenge


class RuleGenerationResponse(BaseModel):
    request_id: str
    waf_type: str
    rule_content: str
    rule_id: str
    file_path: str
    status: str


class RuleQueueItem(BaseModel):
    request_id: str
    timestamp: str
    score: float
    file_path: str
    client_ip: str | None = None
    queue_file: str | None = None


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "rule-generation-service"}


@app.get("/rulelist/queue")
async def get_rule_queue():
    """List all pending rule generation queue items across date buckets"""
    items: List[RuleQueueItem] = []
    errors: List[str] = []

    for queue_file in RULE_QUEUE_DIR.glob("pending-*.json"):
        try:
            with open(queue_file, "r") as f:
                entries = json.load(f)

            if not isinstance(entries, list):
                raise ValueError("Queue file is not a list")

            for entry in entries:
                if isinstance(entry, dict):
                    entry["queue_file"] = str(queue_file)
                    try:
                        items.append(RuleQueueItem(**entry))
                    except Exception as e:
                        errors.append(f"{queue_file.name}: invalid entry ({e})")
                else:
                    errors.append(f"{queue_file.name}: non-dict entry skipped")
        except Exception as e:
            errors.append(f"{queue_file.name}: {e}")

    # Sort newest first using timestamp when available
    items.sort(key=lambda x: x.timestamp, reverse=True)

    response: Dict[str, Any] = {
        "count": len(items),
        "items": [item.dict() for item in items],
    }
    if errors:
        response["errors"] = errors
    return response


@app.get("/rules/generated")
async def list_generated_rules(include_content: bool = False):
    """List generated rules from /logs/generated-rules"""
    items: List[Dict[str, Any]] = []
    errors: List[str] = []

    for rule_file in GENERATED_RULES_DIR.glob("**/*.conf"):
        try:
            rel_parts = rule_file.relative_to(GENERATED_RULES_DIR).parts
            waf_type = rel_parts[0] if len(rel_parts) >= 1 else None
            date_bucket = rel_parts[1] if len(rel_parts) >= 2 else None

            stem_parts = rule_file.stem.split("_", 1)
            request_id = stem_parts[0]
            rule_id = stem_parts[1] if len(stem_parts) > 1 else ""

            item: Dict[str, Any] = {
                "waf_type": waf_type,
                "date": date_bucket,
                "file_path": str(rule_file),
                "file_name": rule_file.name,
                "request_id": request_id,
                "rule_id": rule_id,
                "modified_time": datetime.utcfromtimestamp(rule_file.stat().st_mtime).isoformat() + "Z",
            }

            if include_content:
                with open(rule_file, "r") as f:
                    item["rule_content"] = f.read()

            items.append(item)

        except Exception as e:
            errors.append(f"{rule_file}: {e}")

    items.sort(key=lambda x: x.get("modified_time", ""), reverse=True)

    response: Dict[str, Any] = {
        "count": len(items),
        "items": items,
    }
    if errors:
        response["errors"] = errors
    return response


@app.post("/generate-rule", response_model=RuleGenerationResponse)
async def generate_rule(request: RuleGenerationRequest):
    """Generate WAF rule from correlated blocked request data"""
    logger.info(f"Generating {request.waf_type} rule for request: {request.request_id}")
    
    # Find correlated data file
    correlated_file = find_correlated_file(request.request_id)
    if not correlated_file:
        raise HTTPException(status_code=404, detail=f"No correlated data found for {request.request_id}")
    
    # Load correlated data
    with open(correlated_file, 'r') as f:
        correlated_data = json.load(f)
    
    # Get WAF adapter
    try:
        adapter = WAFAdapterFactory.get_adapter(request.waf_type)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    
    # Generate rule
    rule_content = adapter.generate_rule(
        request_id=request.request_id,
        correlated_data=correlated_data,
        severity=request.severity,
        action=request.action
    )
    
    # Generate rule ID
    rule_id = adapter.generate_rule_id(request.request_id)
    
    # Save rule to file
    date_str = datetime.utcnow().strftime("%Y-%m-%d")
    waf_dir = GENERATED_RULES_DIR / request.waf_type / date_str
    waf_dir.mkdir(parents=True, exist_ok=True)
    
    rule_file = waf_dir / f"{request.request_id}_{rule_id}.conf"
    with open(rule_file, 'w') as f:
        f.write(rule_content)
    
    # Update correlated data with rule metadata
    correlated_data["rule_metadata"].update({
        "rule_generated": True,
        "waf_type": request.waf_type,
        "rule_id": rule_id,
        "rule_file": str(rule_file),
        "rule_content": rule_content,
        "generation_time": datetime.utcnow().isoformat(),
        "status": "pending_approval"
    })
    
    with open(correlated_file, 'w') as f:
        json.dump(correlated_data, f, indent=2)
    
    logger.info(f"✓ Generated rule saved to: {rule_file}")
    
    return RuleGenerationResponse(
        request_id=request.request_id,
        waf_type=request.waf_type,
        rule_content=rule_content,
        rule_id=rule_id,
        file_path=str(rule_file),
        status="pending_approval"
    )


@app.get("/rules/pending")
async def get_pending_rules():
    """Get list of pending rules awaiting approval"""
    pending_rules = []
    
    for correlated_file in CORRELATED_DIR.glob("**/*_correlated.json"):
        with open(correlated_file, 'r') as f:
            data = json.load(f)
        
        rule_meta = data.get("rule_metadata", {})
        if rule_meta.get("rule_generated") and not rule_meta.get("admin_approved"):
            pending_rules.append({
                "request_id": data["request_id"],
                "timestamp": data["timestamp"],
                "anomaly_score": data["inline_detection"]["anomaly_score"],
                "reasons": data["inline_detection"]["reasons"],
                "waf_type": rule_meta.get("waf_type"),
                "rule_id": rule_meta.get("rule_id"),
                "status": rule_meta.get("status", "unknown")
            })
    
    return {"count": len(pending_rules), "rules": pending_rules}


@app.get("/supported-wafs")
async def get_supported_wafs():
    """Get list of supported WAF types"""
    return {
        "supported_wafs": WAFAdapterFactory.get_supported_types(),
        "adapters": WAFAdapterFactory.get_adapter_info()
    }


def find_correlated_file(request_id: str) -> Optional[Path]:
    """Find correlated data file for given request_id"""
    for correlated_file in CORRELATED_DIR.glob(f"**/{request_id}_correlated.json"):
        return correlated_file
    return None


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9005)
