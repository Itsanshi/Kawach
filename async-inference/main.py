"""
Async Inference Service - DDoS and PortScan Detection
Watches Zeek flow-features.log and runs ML models asynchronously
"""

import json
import time
import logging
import threading
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, List, Optional
from collections import deque

from fastapi import FastAPI
from pydantic import BaseModel
import joblib
import pandas as pd
import numpy as np
from watchdog.observers.polling import PollingObserver
from watchdog.events import FileSystemEventHandler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)

# Directories
ZEEK_LOGS_DIR = Path("/logs/zeek-logs")
ASYNC_DETECTIONS_DIR = Path("/logs/async-detections")
MODEL_DIR = Path("/app/models")

# Create output directory
ASYNC_DETECTIONS_DIR.mkdir(parents=True, exist_ok=True)

app = FastAPI(
    title="Kawach Async Inference Service",
    description="DDoS and PortScan detection using Zeek flow features",
    version="1.0.0"
)

# ============================================================
# Feature Mapping: Zeek log field names → Model feature names
# ============================================================
FEATURE_MAPPING = {
    "destination_port": "Destination Port",
    "flow_duration": "Flow Duration",
    "total_fwd_packets": "Total Fwd Packets",
    "total_backward_packets": "Total Backward Packets",
    "total_length_of_fwd_packets": "Total Length of Fwd Packets",
    "total_length_of_bwd_packets": "Total Length of Bwd Packets",
    "fwd_packet_length_max": "Fwd Packet Length Max",
    "fwd_packet_length_min": "Fwd Packet Length Min",
    "fwd_packet_length_mean": "Fwd Packet Length Mean",
    "fwd_packet_length_std": "Fwd Packet Length Std",
    "bwd_packet_length_max": "Bwd Packet Length Max",
    "bwd_packet_length_min": "Bwd Packet Length Min",
    "bwd_packet_length_mean": "Bwd Packet Length Mean",
    "bwd_packet_length_std": "Bwd Packet Length Std",
    "flow_bytes_s": "Flow Bytes/s",
    "flow_packets_s": "Flow Packets/s",
    "flow_iat_mean": "Flow IAT Mean",
    "flow_iat_std": "Flow IAT Std",
    "flow_iat_max": "Flow IAT Max",
    "flow_iat_min": "Flow IAT Min",
    "fwd_iat_total": "Fwd IAT Total",
    "fwd_iat_mean": "Fwd IAT Mean",
    "fwd_iat_std": "Fwd IAT Std",
    "fwd_iat_max": "Fwd IAT Max",
    "fwd_iat_min": "Fwd IAT Min",
    "bwd_iat_total": "Bwd IAT Total",
    "bwd_iat_mean": "Bwd IAT Mean",
    "bwd_iat_std": "Bwd IAT Std",
    "bwd_iat_max": "Bwd IAT Max",
    "bwd_iat_min": "Bwd IAT Min",
    "fwd_psh_flags": "Fwd PSH Flags",
    "bwd_psh_flags": "Bwd PSH Flags",
    "fwd_urg_flags": "Fwd URG Flags",
    "bwd_urg_flags": "Bwd URG Flags",
    "fwd_header_length": "Fwd Header Length",
    "bwd_header_length": "Bwd Header Length",
    "fwd_packets_s": "Fwd Packets/s",
    "bwd_packets_s": "Bwd Packets/s",
    "min_packet_length": "Min Packet Length",
    "max_packet_length": "Max Packet Length",
    "packet_length_mean": "Packet Length Mean",
    "packet_length_std": "Packet Length Std",
    "packet_length_variance": "Packet Length Variance",
    "fin_flag_count": "FIN Flag Count",
    "syn_flag_count": "SYN Flag Count",
    "rst_flag_count": "RST Flag Count",
    "psh_flag_count": "PSH Flag Count",
    "ack_flag_count": "ACK Flag Count",
    "urg_flag_count": "URG Flag Count",
    "cwe_flag_count": "CWE Flag Count",
    "ece_flag_count": "ECE Flag Count",
    "down_up_ratio": "Down/Up Ratio",
    "average_packet_size": "Average Packet Size",
    "avg_fwd_segment_size": "Avg Fwd Segment Size",
    "avg_bwd_segment_size": "Avg Bwd Segment Size",
    "fwd_avg_bytes_bulk": "Fwd Avg Bytes/Bulk",
    "fwd_avg_packets_bulk": "Fwd Avg Packets/Bulk",
    "fwd_avg_bulk_rate": "Fwd Avg Bulk Rate",
    "bwd_avg_bytes_bulk": "Bwd Avg Bytes/Bulk",
    "bwd_avg_packets_bulk": "Bwd Avg Packets/Bulk",
    "bwd_avg_bulk_rate": "Bwd Avg Bulk Rate",
    "subflow_fwd_packets": "Subflow Fwd Packets",
    "subflow_fwd_bytes": "Subflow Fwd Bytes",
    "subflow_bwd_packets": "Subflow Bwd Packets",
    "subflow_bwd_bytes": "Subflow Bwd Bytes",
    "init_win_bytes_forward": "Init_Win_bytes_forward",
    "init_win_bytes_backward": "Init_Win_bytes_backward",
    "act_data_pkt_fwd": "act_data_pkt_fwd",
    "min_seg_size_forward": "min_seg_size_forward",
    "active_mean": "Active Mean",
    "active_std": "Active Std",
    "active_max": "Active Max",
    "active_min": "Active Min",
    "idle_mean": "Idle Mean",
    "idle_std": "Idle Std",
    "idle_max": "Idle Max",
    "idle_min": "Idle Min",
}

# ============================================================
# Model Loader
# ============================================================
class AsyncModelEngine:
    """Loads and runs DDoS and PortScan models"""
    
    def __init__(self):
        self.models = {}
        self.model_metadata = {}
        self.load_models()
    
    def load_models(self):
        """Load DDoS and PortScan models"""
        model_files = {
            "ddos": MODEL_DIR / "ddos_rf_model.joblib",
            "portscan": MODEL_DIR / "portscan_model.joblib"
        }
        
        for name, path in model_files.items():
            if path.exists():
                try:
                    artifact = joblib.load(path)
                    
                    # Handle structured artifacts (dict with 'model' key)
                    if isinstance(artifact, dict) and "model" in artifact:
                        self.models[name] = artifact["model"]
                        self.model_metadata[name] = {
                            "features": artifact.get("features", []),
                            "encoders": artifact.get("encoders", {}),
                            "target_encoder": artifact.get("target_encoder"),
                            "type": "structured"
                        }
                        logger.info(f"✓ Loaded {name} model (structured artifact) from {path}")
                    else:
                        # Simple sklearn model
                        self.models[name] = artifact
                        self.model_metadata[name] = {"type": "simple"}
                        logger.info(f"✓ Loaded {name} model (simple) from {path}")
                        
                except Exception as e:
                    logger.error(f"✗ Failed to load {name} model: {e}")
            else:
                logger.warning(f"Model file not found: {path}")
    
    def predict(self, model_name: str, features: Dict[str, Any]) -> Dict[str, Any]:
        """Run prediction on a model"""
        if model_name not in self.models:
            return {"error": f"Model {model_name} not loaded"}
        
        model = self.models[model_name]
        metadata = self.model_metadata.get(model_name, {})
        
        try:
            # Convert features to DataFrame
            df = pd.DataFrame([features])
            
            # Get expected feature order from model if available
            if hasattr(model, 'feature_names_in_'):
                expected_features = list(model.feature_names_in_)
                # Ensure all features present
                for feat in expected_features:
                    if feat not in df.columns:
                        df[feat] = 0.0
                df = df[expected_features]
            
            # Make prediction
            prediction = model.predict(df)[0]
            proba = model.predict_proba(df)[0] if hasattr(model, 'predict_proba') else [0.5, 0.5]
            
            # Get class labels
            classes = model.classes_ if hasattr(model, 'classes_') else ['benign', 'malicious']
            
            return {
                "prediction": str(prediction),
                "confidence": float(max(proba)),
                "probabilities": {str(c): float(p) for c, p in zip(classes, proba)},
                "is_attack": str(prediction).lower() not in ['benign', '0', 'normal']
            }
        
        except Exception as e:
            logger.error(f"Prediction error for {model_name}: {e}")
            return {"error": str(e)}


# Global model engine
model_engine = AsyncModelEngine()

# Recent detections cache (for API)
recent_detections = deque(maxlen=100)


# ============================================================
# Flow Feature Parser
# ============================================================
def parse_zeek_features(zeek_entry: Dict[str, Any]) -> Dict[str, float]:
    """Convert Zeek log entry to model feature format"""
    features = {}
    
    for zeek_key, model_key in FEATURE_MAPPING.items():
        value = zeek_entry.get(zeek_key, 0.0)
        
        # Handle interval types (e.g., "1.5s" -> 1.5)
        if isinstance(value, str):
            value = value.replace('s', '').replace('ms', '')
            try:
                value = float(value)
            except:
                value = 0.0
        
        # Handle port types
        if zeek_key == "destination_port" and isinstance(value, str):
            value = int(value.split('/')[0]) if '/' in value else int(value)
        
        features[model_key] = float(value) if value is not None else 0.0
    
    return features


# ============================================================
# File Watcher for Flow Features
# ============================================================
class FlowFeaturesWatcher(FileSystemEventHandler):
    """Watches flow-features.log and triggers async inference"""
    
    def __init__(self):
        self.last_position = 0
        self.processed_uids = set()
        self.log_file = ZEEK_LOGS_DIR / "flow-features.log"
    
    def process_new_entries(self):
        """Process new entries in flow-features.log"""
        if not self.log_file.exists():
            return
        
        try:
            with open(self.log_file, 'r') as f:
                f.seek(self.last_position)
                new_lines = f.readlines()
                self.last_position = f.tell()
            
            for line in new_lines:
                line = line.strip()
                if not line or line.startswith('#'):
                    continue
                
                try:
                    entry = json.loads(line)
                    uid = entry.get('uid', '')
                    
                    # Skip if already processed
                    if uid in self.processed_uids:
                        continue
                    
                    self.processed_uids.add(uid)
                    
                    # Run async inference
                    self.run_inference(entry)
                    
                except json.JSONDecodeError:
                    continue
        
        except Exception as e:
            logger.error(f"Error processing flow-features.log: {e}")
    
    def run_inference(self, zeek_entry: Dict[str, Any]):
        """Run DDoS and PortScan models on flow features"""
        request_id = zeek_entry.get('request_id', f"flow_{zeek_entry.get('uid', 'unknown')}")
        
        logger.info(f"[{request_id}] Running async inference...")
        
        # Parse features
        features = parse_zeek_features(zeek_entry)
        
        # Run both models
        ddos_result = model_engine.predict("ddos", features)
        portscan_result = model_engine.predict("portscan", features)
        
        # Build result
        result = {
            "timestamp": datetime.utcnow().isoformat(),
            "request_id": request_id,
            "uid": zeek_entry.get('uid'),
            "source_ip": zeek_entry.get('id', {}).get('orig_h', 'unknown'),
            "dest_ip": zeek_entry.get('id', {}).get('resp_h', 'unknown'),
            "dest_port": zeek_entry.get('destination_port'),
            "ddos_detection": ddos_result,
            "portscan_detection": portscan_result,
            "alert": ddos_result.get('is_attack', False) or portscan_result.get('is_attack', False),
            "inference_type": "async"
        }
        
        # Log result
        if result['alert']:
            logger.warning(f"[{request_id}] ⚠️  ALERT: DDoS={ddos_result.get('prediction')}, "
                          f"PortScan={portscan_result.get('prediction')}")
        else:
            logger.info(f"[{request_id}] ✓ Benign: DDoS conf={ddos_result.get('confidence', 0):.2f}, "
                       f"PortScan conf={portscan_result.get('confidence', 0):.2f}")
        
        # Save result
        self.save_result(result)
        
        # Add to recent detections
        recent_detections.append(result)
    
    def save_result(self, result: Dict[str, Any]):
        """Save inference result to file"""
        date_str = datetime.utcnow().strftime("%Y-%m-%d")
        output_dir = ASYNC_DETECTIONS_DIR / date_str
        output_dir.mkdir(parents=True, exist_ok=True)
        
        # Append to daily log
        log_file = output_dir / "detections.jsonl"
        with open(log_file, 'a') as f:
            f.write(json.dumps(result) + '\n')
        
        # Also maintain a latest.json for easy demo viewing
        latest_file = ASYNC_DETECTIONS_DIR / "latest.json"
        with open(latest_file, 'w') as f:
            json.dump(result, f, indent=2)
    
    def on_modified(self, event):
        """Handle file modification"""
        if event.is_directory:
            return
        if Path(event.src_path).name == "flow-features.log":
            self.process_new_entries()


# Global watcher
flow_watcher = FlowFeaturesWatcher()


# ============================================================
# API Endpoints
# ============================================================
@app.get("/")
@app.get("/health")
async def health():
    """Health check"""
    return {
        "status": "healthy",
        "service": "async-inference",
        "models_loaded": list(model_engine.models.keys()),
        "total_detections": len(recent_detections)
    }


@app.get("/detections/recent")
async def get_recent_detections(limit: int = 10):
    """Get recent async detections"""
    return {
        "detections": list(recent_detections)[-limit:],
        "total": len(recent_detections)
    }


@app.get("/detections/alerts")
async def get_alerts():
    """Get recent alerts (attack detections)"""
    alerts = [d for d in recent_detections if d.get('alert', False)]
    return {
        "alerts": alerts,
        "total_alerts": len(alerts)
    }


class ManualInferenceRequest(BaseModel):
    """Request for manual inference"""
    features: Dict[str, Any]


@app.post("/inference/manual")
async def manual_inference(request: ManualInferenceRequest):
    """Manually trigger inference with provided features (for testing)"""
    features = parse_zeek_features(request.features)
    
    ddos_result = model_engine.predict("ddos", features)
    portscan_result = model_engine.predict("portscan", features)
    
    return {
        "ddos_detection": ddos_result,
        "portscan_detection": portscan_result,
        "alert": ddos_result.get('is_attack', False) or portscan_result.get('is_attack', False)
    }


# ============================================================
# Background Watcher Thread
# ============================================================
def start_watcher():
    """Start file watcher in background thread"""
    logger.info("Starting flow-features watcher...")
    
    # Process existing entries first
    flow_watcher.process_new_entries()
    
    # Start observer
    observer = PollingObserver()
    observer.schedule(flow_watcher, str(ZEEK_LOGS_DIR), recursive=False)
    observer.start()
    
    logger.info(f"✓ Watching {ZEEK_LOGS_DIR}/flow-features.log for new entries")
    
    return observer


@app.on_event("startup")
async def startup_event():
    """Start watcher on app startup"""
    threading.Thread(target=start_watcher, daemon=True).start()
    logger.info("=" * 60)
    logger.info("Async Inference Service Started")
    logger.info(f"Models: {list(model_engine.models.keys())}")
    logger.info(f"Watching: {ZEEK_LOGS_DIR}/flow-features.log")
    logger.info(f"Output: {ASYNC_DETECTIONS_DIR}")
    logger.info("=" * 60)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9008)
