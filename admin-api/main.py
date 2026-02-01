"""
Admin API - Rule approval and management
Provides APIs for NextJS admin UI
"""

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import json
import logging
from pathlib import Path
from datetime import datetime
import shutil

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)

app = FastAPI(title="Kawach Admin API", version="1.0.0")

# Enable CORS for NextJS frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Directories
CORRELATED_DIR = Path("/logs/correlated")
GENERATED_RULES_DIR = Path("/logs/generated-rules")
APPROVED_RULES_DIR = Path("/logs/approved-rules")
REJECTED_RULES_DIR = Path("/logs/rejected-rules")
APPROVAL_LOG_DIR = Path("/logs/approval-logs")
BASELINE_DIR = Path("/logs/baseline")
BLOCKED_REQUESTS_DIR = Path("/logs/blocked-requests")
ALLOWED_REQUESTS_DIR = Path("/logs/allowed-requests")
ASYNC_DETECTIONS_DIR = Path("/logs/async-detections")
DATASETS_DIR = Path("/logs/datasets")

APPROVED_RULES_DIR.mkdir(parents=True, exist_ok=True)
REJECTED_RULES_DIR.mkdir(parents=True, exist_ok=True)
APPROVAL_LOG_DIR.mkdir(parents=True, exist_ok=True)
BASELINE_DIR.mkdir(parents=True, exist_ok=True)
BLOCKED_REQUESTS_DIR.mkdir(parents=True, exist_ok=True)
ALLOWED_REQUESTS_DIR.mkdir(parents=True, exist_ok=True)


class RuleApprovalRequest(BaseModel):
    request_id: str
    approved: bool
    admin_notes: Optional[str] = None
    admin_id: Optional[str] = "admin"


class RuleDeploymentRequest(BaseModel):
    request_id: str
    deployment_target: str  # "production", "staging", "testing"


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "admin-api"}


@app.get("/rules/pending")
async def get_pending_rules():
    """Get all rules pending approval"""
    pending_rules = []
    
    for correlated_file in CORRELATED_DIR.glob("**/*_correlated.json"):
        try:
            with open(correlated_file, 'r') as f:
                data = json.load(f)
            
            rule_meta = data.get("rule_metadata", {})
            
            # Only include rules that are generated but not approved/rejected
            if rule_meta.get("rule_generated") and not rule_meta.get("admin_approved") and rule_meta.get("status") != "rejected":
                pending_rules.append({
                    "request_id": data["request_id"],
                    "timestamp": data["timestamp"],
                    "anomaly_score": data["inline_detection"]["anomaly_score"],
                    "reasons": data["inline_detection"]["reasons"],
                    "features": data["inline_detection"]["features"],
                    "zeek_summary": get_zeek_summary(data.get("zeek_features", {})),
                    "waf_type": rule_meta.get("waf_type"),
                    "rule_id": rule_meta.get("rule_id"),
                    "rule_content": rule_meta.get("rule_content"),
                    "rule_file": rule_meta.get("rule_file"),
                    "status": rule_meta.get("status", "unknown")
                })
        except Exception as e:
            logger.error(f"Error processing {correlated_file}: {e}")
            continue
    
    # Sort by timestamp (newest first)
    pending_rules.sort(key=lambda x: x["timestamp"], reverse=True)
    
    return {
        "count": len(pending_rules),
        "rules": pending_rules
    }


@app.get("/rules/approved")
async def get_approved_rules():
    """Get all approved rules"""
    approved_rules = []
    
    for correlated_file in CORRELATED_DIR.glob("**/*_correlated.json"):
        try:
            with open(correlated_file, 'r') as f:
                data = json.load(f)
            
            rule_meta = data.get("rule_metadata", {})
            
            if rule_meta.get("admin_approved"):
                approved_rules.append({
                    "request_id": data["request_id"],
                    "timestamp": data["timestamp"],
                    "approval_time": rule_meta.get("approval_time"),
                    "anomaly_score": data["inline_detection"]["anomaly_score"],
                    "waf_type": rule_meta.get("waf_type"),
                    "rule_id": rule_meta.get("rule_id"),
                    "deployed": rule_meta.get("deployed", False),
                    "deployment_target": rule_meta.get("deployment_target"),
                    "admin_notes": rule_meta.get("admin_notes")
                })
        except Exception as e:
            logger.error(f"Error processing {correlated_file}: {e}")
            continue
    
    approved_rules.sort(key=lambda x: x["timestamp"], reverse=True)
    
    return {
        "count": len(approved_rules),
        "rules": approved_rules
    }


@app.get("/requests/correlated")
async def get_correlated_requests():
    """Get all requests from logs/correlated directory (enriched with Zeek data)"""
    correlated_requests = []
    
    for correlated_file in CORRELATED_DIR.glob("**/*_correlated.json"):
        try:
            with open(correlated_file, 'r') as f:
                data = json.load(f)
            
            correlated_requests.append({
                "request_id": data.get("request_id"),
                "timestamp": data.get("timestamp"),
                "anomaly_score": data.get("inline_detection", {}).get("anomaly_score"),
                "reasons": data.get("inline_detection", {}).get("reasons", []),
                "features": data.get("inline_detection", {}).get("features", {}),
                "zeek_features": data.get("zeek_features", {}),
                "zeek_summary": get_zeek_summary(data.get("zeek_features", {})),
                "http_log": data.get("http_log"),
                "rule_metadata": data.get("rule_metadata", {}),
                "file_path": str(correlated_file)
            })
        except Exception as e:
            logger.error(f"Error processing {correlated_file}: {e}")
            continue
    
    # Sort by timestamp (newest first)
    correlated_requests.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    
    return {
        "count": len(correlated_requests),
        "requests": correlated_requests
    }


@app.get("/requests/blocked")
async def get_blocked_requests():
    """List all blocked requests captured for review"""
    blocked_requests = list_request_logs(BLOCKED_REQUESTS_DIR)
    return {
        "count": len(blocked_requests),
        "requests": blocked_requests
    }


@app.get("/requests/allowed")
async def get_allowed_requests():
    """List all allowed requests captured for baselining"""
    allowed_requests = list_request_logs(ALLOWED_REQUESTS_DIR)
    return {
        "count": len(allowed_requests),
        "requests": allowed_requests
    }


@app.get("/rules/{request_id}")
async def get_rule_details(request_id: str):
    """Get detailed information about a specific rule"""
    correlated_file = find_correlated_file(request_id)
    
    if not correlated_file:
        raise HTTPException(status_code=404, detail=f"Rule not found: {request_id}")
    
    with open(correlated_file, 'r') as f:
        data = json.load(f)
    
    return data


@app.post("/rules/approve")
async def approve_rule(request: RuleApprovalRequest):
    """Approve or reject a rule"""
    logger.info(f"Processing approval request for {request.request_id}: approved={request.approved}")
    
    correlated_file = find_correlated_file(request.request_id)
    if not correlated_file:
        raise HTTPException(status_code=404, detail=f"Rule not found: {request.request_id}")
    
    with open(correlated_file, 'r') as f:
        data = json.load(f)
    
    rule_meta = data.get("rule_metadata", {})
    inline_detection = data.get("inline_detection", {})
    
    if request.approved:
        # Approve the rule
        rule_meta.update({
            "admin_approved": True,
            "status": "approved",
            "approval_time": datetime.utcnow().isoformat(),
            "admin_id": request.admin_id,
            "admin_notes": request.admin_notes
        })
        
        # Copy rule file to approved directory
        if rule_meta.get("rule_file"):
            src_file = Path(rule_meta["rule_file"])
            if src_file.exists():
                dst_dir = APPROVED_RULES_DIR / rule_meta.get("waf_type", "unknown")
                dst_dir.mkdir(parents=True, exist_ok=True)
                dst_file = dst_dir / src_file.name
                shutil.copy2(src_file, dst_file)
                rule_meta["approved_rule_file"] = str(dst_file)
                logger.info(f"Copied approved rule to {dst_file}")
        
        status_msg = "approved"
    else:
        # Reject the rule
        rule_meta.update({
            "admin_approved": False,
            "status": "rejected",
            "rejection_time": datetime.utcnow().isoformat(),
            "admin_id": request.admin_id,
            "admin_notes": request.admin_notes
        })
        
        # Move rule file to rejected directory
        if rule_meta.get("rule_file"):
            src_file = Path(rule_meta["rule_file"])
            if src_file.exists():
                dst_dir = REJECTED_RULES_DIR / rule_meta.get("waf_type", "unknown")
                dst_dir.mkdir(parents=True, exist_ok=True)
                dst_file = dst_dir / src_file.name
                shutil.move(str(src_file), str(dst_file))
                rule_meta["rejected_rule_file"] = str(dst_file)
                logger.info(f"Moved rejected rule to {dst_file}")
        
        status_msg = "rejected"
    
    # Update correlated data
    data["rule_metadata"] = rule_meta
    with open(correlated_file, 'w') as f:
        json.dump(data, f, indent=2)

    log_approval_decision(
        request_id=request.request_id,
        approved=request.approved,
        admin_id=request.admin_id,
        admin_notes=request.admin_notes,
        rule_meta=rule_meta,
        inline_detection=inline_detection,
    )
    update_baseline_stats(
        decision=status_msg,
        waf_type=rule_meta.get("waf_type", "unknown"),
        count_review=True,
    )
    
    logger.info(f"✓ Rule {request.request_id} {status_msg}")
    
    return {
        "request_id": request.request_id,
        "status": status_msg,
        "message": f"Rule {status_msg} successfully"
    }


@app.post("/rules/deploy")
async def deploy_rule(request: RuleDeploymentRequest):
    """Mark rule as deployed"""
    logger.info(f"Deploying rule {request.request_id} to {request.deployment_target}")
    
    correlated_file = find_correlated_file(request.request_id)
    if not correlated_file:
        raise HTTPException(status_code=404, detail=f"Rule not found: {request.request_id}")
    
    with open(correlated_file, 'r') as f:
        data = json.load(f)
    
    rule_meta = data.get("rule_metadata", {})
    
    if not rule_meta.get("admin_approved"):
        raise HTTPException(status_code=400, detail="Rule must be approved before deployment")
    
    rule_meta.update({
        "deployed": True,
        "deployment_target": request.deployment_target,
        "deployment_time": datetime.utcnow().isoformat()
    })
    
    data["rule_metadata"] = rule_meta
    with open(correlated_file, 'w') as f:
        json.dump(data, f, indent=2)

    update_baseline_stats(
        decision="deployed",
        waf_type=rule_meta.get("waf_type", "unknown"),
        count_review=False,
    )
    
    logger.info(f"✓ Rule {request.request_id} marked as deployed to {request.deployment_target}")
    
    return {
        "request_id": request.request_id,
        "status": "deployed",
        "deployment_target": request.deployment_target,
        "message": "Rule deployed successfully"
    }


@app.get("/statistics")
async def get_statistics():
    """Get system statistics"""
    stats = {
        "total_blocked": 0,
        "rules_generated": 0,
        "rules_pending": 0,
        "rules_approved": 0,
        "rules_rejected": 0,
        "rules_deployed": 0,
        "avg_anomaly_score": 0.0,
        "waf_types": {}
    }
    
    scores = []
    
    for correlated_file in CORRELATED_DIR.glob("**/*_correlated.json"):
        try:
            with open(correlated_file, 'r') as f:
                data = json.load(f)
            
            stats["total_blocked"] += 1
            score = data["inline_detection"]["anomaly_score"]
            scores.append(score)
            
            rule_meta = data.get("rule_metadata", {})
            
            if rule_meta.get("rule_generated"):
                stats["rules_generated"] += 1
                
                waf_type = rule_meta.get("waf_type", "unknown")
                stats["waf_types"][waf_type] = stats["waf_types"].get(waf_type, 0) + 1
                
                if rule_meta.get("admin_approved"):
                    stats["rules_approved"] += 1
                    if rule_meta.get("deployed"):
                        stats["rules_deployed"] += 1
                elif rule_meta.get("status") == "rejected":
                    stats["rules_rejected"] += 1
                elif rule_meta.get("status") == "pending_approval":
                    stats["rules_pending"] += 1
        
        except Exception as e:
            logger.error(f"Error processing {correlated_file}: {e}")
            continue
    
    if scores:
        stats["avg_anomaly_score"] = sum(scores) / len(scores)
    
    return stats


def list_request_logs(base_dir: Path) -> List[Dict[str, Any]]:
    """Read per-request JSON logs under a date-partitioned directory"""
    requests: List[Dict[str, Any]] = []

    if not base_dir.exists():
        return requests

    for day_dir in base_dir.glob("*"):
        if not day_dir.is_dir():
            continue

        for file_path in day_dir.glob("*.json"):
            try:
                with open(file_path, "r") as f:
                    data = json.load(f)
                classification, is_warning = classify_anomaly_score(data.get("anomaly_score"))
                data.setdefault("request_id", file_path.stem)
                data["file_path"] = str(file_path)
                data["classification"] = classification
                data["isWarning"] = is_warning
                requests.append(data)
            except Exception as e:
                logger.error(f"Error reading {file_path}: {e}")

    requests.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
    return requests


def classify_anomaly_score(score: Optional[float]) -> (str, bool):
    """Map anomaly score into buckets and flag warnings for low risk."""
    if score is None:
        return "unknown", False

    if score >= 0.9:
        return "critical", False
    if score >= 0.7:
        return "high", False
    if score >= 0.4:
        return "medium", False
    return "low", True


def find_correlated_file(request_id: str) -> Optional[Path]:
    """Find correlated data file for given request_id"""
    for correlated_file in CORRELATED_DIR.glob(f"**/{request_id}_correlated.json"):
        return correlated_file
    return None


def get_zeek_summary(zeek_features: Dict[str, Any]) -> Dict[str, Any]:
    """Extract key Zeek features for summary"""
    if not zeek_features:
        return {}
    
    return {
        "flow_duration": zeek_features.get("flow_duration"),
        "total_packets": zeek_features.get("total_fwd_packets", 0) + zeek_features.get("total_backward_packets", 0),
        "total_bytes": zeek_features.get("total_length_of_fwd_packets", 0) + zeek_features.get("total_length_of_bwd_packets", 0),
        "flow_bytes_s": zeek_features.get("flow_bytes_s"),
        "destination_port": zeek_features.get("destination_port")
    }


def log_approval_decision(
    request_id: str,
    approved: bool,
    admin_id: Optional[str],
    admin_notes: Optional[str],
    rule_meta: Dict[str, Any],
    inline_detection: Dict[str, Any],
) -> None:
    """Append an approval/rejection event to a daily log file."""
    timestamp = datetime.utcnow()
    date_str = timestamp.strftime("%Y-%m-%d")
    log_file = APPROVAL_LOG_DIR / f"approvals-{date_str}.json"

    entry = {
        "request_id": request_id,
        "decision": "approved" if approved else "rejected",
        "timestamp": timestamp.isoformat(),
        "admin_id": admin_id,
        "admin_notes": admin_notes,
        "waf_type": rule_meta.get("waf_type"),
        "rule_id": rule_meta.get("rule_id"),
        "rule_file": rule_meta.get("rule_file"),
        "approved_rule_file": rule_meta.get("approved_rule_file"),
        "rejected_rule_file": rule_meta.get("rejected_rule_file"),
        "anomaly_score": inline_detection.get("anomaly_score"),
        "reasons": inline_detection.get("reasons"),
        "features": inline_detection.get("features"),
    }

    entries: List[Dict[str, Any]] = []
    if log_file.exists():
        with open(log_file, "r") as f:
            try:
                entries = json.load(f)
            except Exception:
                entries = []

    entries.append(entry)

    with open(log_file, "w") as f:
        json.dump(entries, f, indent=2)


def update_baseline_stats(decision: str, waf_type: str, count_review: bool) -> None:
    """Maintain daily aggregate stats for approvals, rejections, and deployments."""
    timestamp = datetime.utcnow()
    date_str = timestamp.strftime("%Y-%m-%d")
    baseline_file = BASELINE_DIR / f"baseline-{date_str}.json"

    default_stats = {
        "total_reviewed": 0,
        "approved": 0,
        "rejected": 0,
        "deployed": 0,
        "waf_types": {}
    }

    try:
        if baseline_file.exists():
            with open(baseline_file, "r") as f:
                stats = json.load(f)
        else:
            stats = default_stats
    except Exception:
        stats = default_stats

    if count_review:
        stats["total_reviewed"] = stats.get("total_reviewed", 0) + 1

    if decision in ("approved", "rejected", "deployed"):
        stats[decision] = stats.get(decision, 0) + 1

    if waf_type:
        waf_counts = stats.get("waf_types", {})
        waf_counts[waf_type] = waf_counts.get(waf_type, 0) + 1
        stats["waf_types"] = waf_counts

    with open(baseline_file, "w") as f:
        json.dump(stats, f, indent=2)


@app.get("/reports/async-detections")
async def get_async_detections(date: Optional[str] = None, limit: Optional[int] = 100):
    """Get async detection logs (DDoS/PortScan) from Zeek monitoring"""
    detections = []
    
    try:
        if date:
            # Get detections for specific date
            date_dir = ASYNC_DETECTIONS_DIR / date
            if date_dir.exists():
                detection_file = date_dir / "detections.jsonl"
                if detection_file.exists():
                    with open(detection_file, 'r') as f:
                        for line in f:
                            if line.strip():
                                detections.append(json.loads(line))
        else:
            # Get all detections from all dates
            for date_dir in sorted(ASYNC_DETECTIONS_DIR.glob("????-??-??"), reverse=True):
                detection_file = date_dir / "detections.jsonl"
                if detection_file.exists():
                    with open(detection_file, 'r') as f:
                        for line in f:
                            if line.strip():
                                detections.append(json.loads(line))
        
        # Also get latest detection if exists
        latest_file = ASYNC_DETECTIONS_DIR / "latest.json"
        if latest_file.exists():
            with open(latest_file, 'r') as f:
                latest = json.load(f)
                # Add if not already in list
                if not any(d.get('request_id') == latest.get('request_id') for d in detections):
                    detections.insert(0, latest)
        
        # Sort by timestamp (newest first) and limit
        detections.sort(key=lambda x: x.get("timestamp", ""), reverse=True)
        if limit:
            detections = detections[:limit]
        
        # Calculate statistics
        total = len(detections)
        alerts = sum(1 for d in detections if d.get("alert", False))
        ddos_attacks = sum(1 for d in detections if d.get("ddos_detection", {}).get("is_attack", False))
        portscan_attacks = sum(1 for d in detections if d.get("portscan_detection", {}).get("is_attack", False))
        
        return {
            "count": total,
            "alerts": alerts,
            "ddos_attacks": ddos_attacks,
            "portscan_attacks": portscan_attacks,
            "detections": detections
        }
    
    except Exception as e:
        logger.error(f"Error reading async detections: {e}")
        raise HTTPException(status_code=500, detail=f"Error reading async detections: {str(e)}")


@app.get("/reports/datasets")
async def get_datasets(date: Optional[str] = None):
    """Get information about generated training datasets"""
    datasets = []
    
    try:
        if date:
            # Get dataset for specific date
            dataset_file = DATASETS_DIR / f"http_requests_{date}.csv"
            if dataset_file.exists():
                import csv
                row_count = sum(1 for _ in open(dataset_file)) - 1  # Subtract header
                datasets.append({
                    "filename": dataset_file.name,
                    "date": date,
                    "path": str(dataset_file),
                    "size_bytes": dataset_file.stat().st_size,
                    "row_count": row_count,
                    "created": datetime.fromtimestamp(dataset_file.stat().st_ctime).isoformat()
                })
        else:
            # Get all datasets
            for dataset_file in sorted(DATASETS_DIR.glob("http_requests_*.csv"), reverse=True):
                try:
                    import csv
                    row_count = sum(1 for _ in open(dataset_file)) - 1  # Subtract header
                    
                    # Extract date from filename
                    filename = dataset_file.name
                    date_part = filename.replace("http_requests_", "").replace(".csv", "")
                    
                    datasets.append({
                        "filename": filename,
                        "date": date_part,
                        "path": str(dataset_file),
                        "size_bytes": dataset_file.stat().st_size,
                        "row_count": row_count,
                        "created": datetime.fromtimestamp(dataset_file.stat().st_ctime).isoformat()
                    })
                except Exception as e:
                    logger.error(f"Error processing dataset {dataset_file}: {e}")
                    continue
        
        total_size = sum(d["size_bytes"] for d in datasets)
        total_rows = sum(d["row_count"] for d in datasets)
        
        return {
            "count": len(datasets),
            "total_size_bytes": total_size,
            "total_rows": total_rows,
            "datasets": datasets
        }
    
    except Exception as e:
        logger.error(f"Error reading datasets: {e}")
        raise HTTPException(status_code=500, detail=f"Error reading datasets: {str(e)}")


@app.get("/reports/summary")
async def get_reports_summary():
    """Get overall summary for reports dashboard"""
    try:
        # Get async detections summary
        async_detections = []
        for date_dir in ASYNC_DETECTIONS_DIR.glob("????-??-??"):
            detection_file = date_dir / "detections.jsonl"
            if detection_file.exists():
                with open(detection_file, 'r') as f:
                    for line in f:
                        if line.strip():
                            async_detections.append(json.loads(line))
        
        # Get datasets summary
        datasets_count = len(list(DATASETS_DIR.glob("http_requests_*.csv")))
        
        # Get correlated requests count
        correlated_count = len(list(CORRELATED_DIR.glob("**/*_correlated.json")))
        
        # Get blocked/allowed requests
        blocked_count = len(list(BLOCKED_REQUESTS_DIR.glob("**/*.json")))
        allowed_count = len(list(ALLOWED_REQUESTS_DIR.glob("**/*.json")))
        
        # Calculate async detection stats
        total_detections = len(async_detections)
        alerts = sum(1 for d in async_detections if d.get("alert", False))
        ddos_attacks = sum(1 for d in async_detections if d.get("ddos_detection", {}).get("is_attack", False))
        portscan_attacks = sum(1 for d in async_detections if d.get("portscan_detection", {}).get("is_attack", False))
        
        return {
            "async_detections": {
                "total": total_detections,
                "alerts": alerts,
                "ddos_attacks": ddos_attacks,
                "portscan_attacks": portscan_attacks
            },
            "datasets": {
                "count": datasets_count
            },
            "requests": {
                "correlated": correlated_count,
                "blocked": blocked_count,
                "allowed": allowed_count,
                "total": blocked_count + allowed_count
            }
        }
    
    except Exception as e:
        logger.error(f"Error generating reports summary: {e}")
        raise HTTPException(status_code=500, detail=f"Error generating reports summary: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9006)
