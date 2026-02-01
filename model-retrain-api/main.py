"""
Model Retraining API - Retrain ML models on collected datasets
Supports CSIC, DDoS, PortScan, and Phishing models
"""

import os
import json
import logging
import shutil
from pathlib import Path
from datetime import datetime
from typing import Optional, List, Dict, Any

import pandas as pd
import numpy as np
import joblib
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
)
logger = logging.getLogger(__name__)

# ============================================================
# FEATURE TOGGLE - Set to True to enable retraining
# ============================================================
RETRAINING_ENABLED = os.environ.get("RETRAINING_ENABLED", "false").lower() == "true"

logger.info(f"Retraining feature is {'ENABLED' if RETRAINING_ENABLED else 'DISABLED'}")

app = FastAPI(
    title="Kawach Model Retraining API",
    description="API for retraining ML models on collected datasets",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Directories
DATASETS_DIR = Path("/logs/datasets")
MODELS_DIR = Path("/app/models")
BACKUP_DIR = Path("/app/models/backups")
TRAINING_LOGS_DIR = Path("/logs/training-logs")

# Create directories
MODELS_DIR.mkdir(parents=True, exist_ok=True)
BACKUP_DIR.mkdir(parents=True, exist_ok=True)
TRAINING_LOGS_DIR.mkdir(parents=True, exist_ok=True)

# Training status tracking
training_jobs: Dict[str, Dict[str, Any]] = {}


# ============================================================
# Request/Response Models
# ============================================================

class RetrainRequest(BaseModel):
    """Request to retrain a model"""
    model_name: str = "csic_rf_model"
    dataset_dates: Optional[List[str]] = None  # If None, use all available
    test_size: float = 0.2
    n_estimators: int = 100
    random_state: int = 42
    min_samples: int = 100  # Minimum samples required to train


class RetrainResponse(BaseModel):
    """Response from retraining"""
    job_id: str
    status: str
    message: str


class TrainingStatus(BaseModel):
    """Training job status"""
    job_id: str
    model_name: str
    status: str  # pending, running, completed, failed
    started_at: Optional[str]
    completed_at: Optional[str]
    samples_used: Optional[int]
    accuracy: Optional[float]
    error: Optional[str]
    metrics: Optional[Dict[str, Any]]


# ============================================================
# CSIC Dataset Columns (matching dataset-generator output)
# ============================================================

CSIC_COLUMNS = [
    "Method",
    "User-Agent",
    "Pragma",
    "Cache-Control",
    "Accept",
    "Accept-encoding",
    "Accept-charset",
    "language",
    "host",
    "cookie",
    "content-type",
    "connection",
    "length",
    "content",
    "classification",
    "URL"
]

CSIC_FEATURE_COLUMNS = [col for col in CSIC_COLUMNS if col != "classification"]


# ============================================================
# API Endpoints
# ============================================================

@app.get("/")
@app.get("/health")
async def health():
    """Health check"""
    available_datasets = list(DATASETS_DIR.glob("*.csv")) if DATASETS_DIR.exists() else []
    available_models = list(MODELS_DIR.glob("*.joblib")) if MODELS_DIR.exists() else []
    
    return {
        "status": "healthy",
        "service": "model-retrain-api",
        "retraining_enabled": RETRAINING_ENABLED,
        "available_datasets": len(available_datasets),
        "available_models": [m.stem for m in available_models],
        "active_jobs": len([j for j in training_jobs.values() if j["status"] == "running"])
    }


@app.get("/datasets")
async def list_datasets():
    """List available datasets for training"""
    if not DATASETS_DIR.exists():
        return {"datasets": [], "total_samples": 0}
    
    datasets = []
    total_samples = 0
    
    for csv_file in sorted(DATASETS_DIR.glob("*.csv")):
        try:
            df = pd.read_csv(csv_file)
            row_count = len(df)
            
            # Count by classification
            classification_counts = df["classification"].value_counts().to_dict() if "classification" in df.columns else {}
            
            datasets.append({
                "name": csv_file.name,
                "date": csv_file.stem.replace("http_requests_", ""),
                "rows": row_count,
                "path": str(csv_file),
                "classification_counts": classification_counts
            })
            total_samples += row_count
        except Exception as e:
            logger.error(f"Error reading {csv_file}: {e}")
            continue
    
    return {
        "datasets": datasets,
        "total_datasets": len(datasets),
        "total_samples": total_samples
    }


@app.get("/models")
async def list_models():
    """List available trained models"""
    if not MODELS_DIR.exists():
        return {"models": []}
    
    models = []
    for model_file in MODELS_DIR.glob("*.joblib"):
        try:
            # Get file stats
            stat = model_file.stat()
            
            # Try to load metadata
            metadata = {}
            try:
                artifact = joblib.load(model_file)
                if isinstance(artifact, dict):
                    metadata = {
                        "features": artifact.get("features", []),
                        "has_encoders": "encoders" in artifact,
                        "has_target_encoder": "target_encoder" in artifact
                    }
            except:
                pass
            
            models.append({
                "name": model_file.stem,
                "file": model_file.name,
                "size_bytes": stat.st_size,
                "modified_at": datetime.fromtimestamp(stat.st_mtime).isoformat(),
                "metadata": metadata
            })
        except Exception as e:
            logger.error(f"Error reading model {model_file}: {e}")
    
    return {"models": models}


@app.post("/retrain/csic", response_model=RetrainResponse)
async def retrain_csic_model(request: RetrainRequest, background_tasks: BackgroundTasks):
    """
    Retrain the CSIC model on collected datasets.
    
    This runs in the background and returns a job ID for status tracking.
    """
    if not RETRAINING_ENABLED:
        raise HTTPException(
            status_code=403,
            detail="Retraining is currently disabled. Set RETRAINING_ENABLED=true to enable."
        )
    
    job_id = f"csic_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    
    # Initialize job status
    training_jobs[job_id] = {
        "job_id": job_id,
        "model_name": "csic_rf_model",
        "status": "pending",
        "started_at": None,
        "completed_at": None,
        "samples_used": None,
        "accuracy": None,
        "error": None,
        "metrics": None
    }
    
    # Start training in background
    background_tasks.add_task(
        run_csic_training,
        job_id=job_id,
        dataset_dates=request.dataset_dates,
        test_size=request.test_size,
        n_estimators=request.n_estimators,
        random_state=request.random_state,
        min_samples=request.min_samples
    )
    
    return RetrainResponse(
        job_id=job_id,
        status="pending",
        message="Training job started. Use /retrain/status/{job_id} to check progress."
    )


@app.get("/retrain/status/{job_id}", response_model=TrainingStatus)
async def get_training_status(job_id: str):
    """Get the status of a training job"""
    if job_id not in training_jobs:
        raise HTTPException(status_code=404, detail=f"Job {job_id} not found")
    
    return TrainingStatus(**training_jobs[job_id])


@app.get("/retrain/jobs")
async def list_training_jobs():
    """List all training jobs"""
    return {
        "jobs": list(training_jobs.values()),
        "total": len(training_jobs)
    }


@app.post("/retrain/csic/sync")
async def retrain_csic_sync(request: RetrainRequest):
    """
    Retrain the CSIC model synchronously (blocking).
    Use this for smaller datasets or testing.
    """
    if not RETRAINING_ENABLED:
        raise HTTPException(
            status_code=403,
            detail="Retraining is currently disabled. Set RETRAINING_ENABLED=true to enable."
        )
    
    job_id = f"csic_sync_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}"
    
    result = await run_csic_training_sync(
        job_id=job_id,
        dataset_dates=request.dataset_dates,
        test_size=request.test_size,
        n_estimators=request.n_estimators,
        random_state=request.random_state,
        min_samples=request.min_samples
    )
    
    return result


# ============================================================
# Training Functions
# ============================================================

async def run_csic_training_sync(
    job_id: str,
    dataset_dates: Optional[List[str]],
    test_size: float,
    n_estimators: int,
    random_state: int,
    min_samples: int
) -> Dict[str, Any]:
    """Synchronous training for CSIC model"""
    
    started_at = datetime.utcnow()
    logger.info(f"[{job_id}] Starting CSIC model training...")
    
    try:
        # Load datasets
        df = load_csic_datasets(dataset_dates)
        
        if len(df) < min_samples:
            raise ValueError(f"Insufficient samples: {len(df)} < {min_samples} required")
        
        logger.info(f"[{job_id}] Loaded {len(df)} samples")
        
        # Filter out pending classifications
        df = df[df["classification"].isin(["normal", "anomalous"])]
        logger.info(f"[{job_id}] {len(df)} samples after filtering pending")
        
        if len(df) < min_samples:
            raise ValueError(f"Insufficient labeled samples: {len(df)} < {min_samples}")
        
        # Prepare features and target
        X = df[CSIC_FEATURE_COLUMNS].copy()
        y = df["classification"].copy()
        
        # Fill missing values
        X = X.fillna("NA")
        
        # Encode categorical columns
        categorical_cols = X.select_dtypes(include='object').columns
        X_encoded = X.copy()
        encoders = {}
        
        for col in categorical_cols:
            le = LabelEncoder()
            X_encoded[col] = X_encoded[col].astype(str)
            # Add UNKNOWN class for handling unseen values during inference
            X_encoded[col] = le.fit_transform(
                pd.concat([X_encoded[col], pd.Series(["UNKNOWN"])])
            )[:len(X_encoded)]
            encoders[col] = le
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X_encoded, y, test_size=test_size, random_state=random_state
        )
        
        logger.info(f"[{job_id}] Training set: {len(X_train)}, Test set: {len(X_test)}")
        
        # Train model
        rf = RandomForestClassifier(
            n_estimators=n_estimators,
            random_state=random_state,
            n_jobs=-1
        )
        rf.fit(X_train, y_train)
        
        # Evaluate
        y_pred = rf.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        report = classification_report(y_test, y_pred, output_dict=True)
        cm = confusion_matrix(y_test, y_pred).tolist()
        
        logger.info(f"[{job_id}] Model accuracy: {accuracy:.4f}")
        
        # Create target encoder
        target_encoder = LabelEncoder()
        target_encoder.fit(y)
        
        # Create artifact
        artifact = {
            "model": rf,
            "encoders": encoders,
            "target_encoder": target_encoder,
            "features": X_encoded.columns.tolist(),
            "training_metadata": {
                "job_id": job_id,
                "trained_at": datetime.utcnow().isoformat(),
                "samples_used": len(df),
                "accuracy": accuracy,
                "n_estimators": n_estimators,
                "test_size": test_size
            }
        }
        
        # Backup existing model
        model_path = MODELS_DIR / "csic_rf_model.joblib"
        if model_path.exists():
            backup_path = BACKUP_DIR / f"csic_rf_model_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.joblib"
            shutil.copy2(model_path, backup_path)
            logger.info(f"[{job_id}] Backed up existing model to {backup_path}")
        
        # Save new model
        joblib.dump(artifact, model_path)
        logger.info(f"[{job_id}] Saved new model to {model_path}")
        
        # Save training log
        training_log = {
            "job_id": job_id,
            "model_name": "csic_rf_model",
            "started_at": started_at.isoformat(),
            "completed_at": datetime.utcnow().isoformat(),
            "samples_used": len(df),
            "accuracy": accuracy,
            "classification_report": report,
            "confusion_matrix": cm,
            "parameters": {
                "n_estimators": n_estimators,
                "test_size": test_size,
                "random_state": random_state
            }
        }
        
        log_file = TRAINING_LOGS_DIR / f"{job_id}.json"
        with open(log_file, 'w') as f:
            json.dump(training_log, f, indent=2)
        
        completed_at = datetime.utcnow()
        
        return {
            "job_id": job_id,
            "status": "completed",
            "model_name": "csic_rf_model",
            "started_at": started_at.isoformat(),
            "completed_at": completed_at.isoformat(),
            "duration_seconds": (completed_at - started_at).total_seconds(),
            "samples_used": len(df),
            "accuracy": accuracy,
            "metrics": {
                "classification_report": report,
                "confusion_matrix": cm
            }
        }
        
    except Exception as e:
        logger.error(f"[{job_id}] Training failed: {str(e)}")
        return {
            "job_id": job_id,
            "status": "failed",
            "error": str(e)
        }


def run_csic_training(
    job_id: str,
    dataset_dates: Optional[List[str]],
    test_size: float,
    n_estimators: int,
    random_state: int,
    min_samples: int
):
    """Background training task for CSIC model"""
    
    training_jobs[job_id]["status"] = "running"
    training_jobs[job_id]["started_at"] = datetime.utcnow().isoformat()
    
    logger.info(f"[{job_id}] Starting CSIC model training...")
    
    try:
        # Load datasets
        df = load_csic_datasets(dataset_dates)
        
        if len(df) < min_samples:
            raise ValueError(f"Insufficient samples: {len(df)} < {min_samples} required")
        
        logger.info(f"[{job_id}] Loaded {len(df)} samples")
        
        # Filter out pending classifications
        df = df[df["classification"].isin(["normal", "anomalous"])]
        logger.info(f"[{job_id}] {len(df)} samples after filtering pending")
        
        if len(df) < min_samples:
            raise ValueError(f"Insufficient labeled samples: {len(df)} < {min_samples}")
        
        training_jobs[job_id]["samples_used"] = len(df)
        
        # Prepare features and target
        X = df[CSIC_FEATURE_COLUMNS].copy()
        y = df["classification"].copy()
        
        # Fill missing values
        X = X.fillna("NA")
        
        # Encode categorical columns
        categorical_cols = X.select_dtypes(include='object').columns
        X_encoded = X.copy()
        encoders = {}
        
        for col in categorical_cols:
            le = LabelEncoder()
            X_encoded[col] = X_encoded[col].astype(str)
            X_encoded[col] = le.fit_transform(
                pd.concat([X_encoded[col], pd.Series(["UNKNOWN"])])
            )[:len(X_encoded)]
            encoders[col] = le
        
        # Split data
        X_train, X_test, y_train, y_test = train_test_split(
            X_encoded, y, test_size=test_size, random_state=random_state
        )
        
        logger.info(f"[{job_id}] Training set: {len(X_train)}, Test set: {len(X_test)}")
        
        # Train model
        rf = RandomForestClassifier(
            n_estimators=n_estimators,
            random_state=random_state,
            n_jobs=-1
        )
        rf.fit(X_train, y_train)
        
        # Evaluate
        y_pred = rf.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        report = classification_report(y_test, y_pred, output_dict=True)
        cm = confusion_matrix(y_test, y_pred).tolist()
        
        logger.info(f"[{job_id}] Model accuracy: {accuracy:.4f}")
        
        training_jobs[job_id]["accuracy"] = accuracy
        training_jobs[job_id]["metrics"] = {
            "classification_report": report,
            "confusion_matrix": cm
        }
        
        # Create target encoder
        target_encoder = LabelEncoder()
        target_encoder.fit(y)
        
        # Create artifact
        artifact = {
            "model": rf,
            "encoders": encoders,
            "target_encoder": target_encoder,
            "features": X_encoded.columns.tolist(),
            "training_metadata": {
                "job_id": job_id,
                "trained_at": datetime.utcnow().isoformat(),
                "samples_used": len(df),
                "accuracy": accuracy,
                "n_estimators": n_estimators,
                "test_size": test_size
            }
        }
        
        # Backup existing model
        model_path = MODELS_DIR / "csic_rf_model.joblib"
        if model_path.exists():
            backup_path = BACKUP_DIR / f"csic_rf_model_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.joblib"
            shutil.copy2(model_path, backup_path)
            logger.info(f"[{job_id}] Backed up existing model to {backup_path}")
        
        # Save new model
        joblib.dump(artifact, model_path)
        logger.info(f"[{job_id}] Saved new model to {model_path}")
        
        # Save training log
        training_log = {
            "job_id": job_id,
            "model_name": "csic_rf_model",
            "started_at": training_jobs[job_id]["started_at"],
            "completed_at": datetime.utcnow().isoformat(),
            "samples_used": len(df),
            "accuracy": accuracy,
            "classification_report": report,
            "confusion_matrix": cm,
            "parameters": {
                "n_estimators": n_estimators,
                "test_size": test_size,
                "random_state": random_state
            }
        }
        
        log_file = TRAINING_LOGS_DIR / f"{job_id}.json"
        with open(log_file, 'w') as f:
            json.dump(training_log, f, indent=2)
        
        # Update job status
        training_jobs[job_id]["status"] = "completed"
        training_jobs[job_id]["completed_at"] = datetime.utcnow().isoformat()
        
        logger.info(f"[{job_id}] ✓ Training completed successfully")
        
    except Exception as e:
        logger.error(f"[{job_id}] Training failed: {str(e)}")
        training_jobs[job_id]["status"] = "failed"
        training_jobs[job_id]["error"] = str(e)
        training_jobs[job_id]["completed_at"] = datetime.utcnow().isoformat()


def load_csic_datasets(dataset_dates: Optional[List[str]] = None) -> pd.DataFrame:
    """Load CSIC datasets from CSV files"""
    
    if not DATASETS_DIR.exists():
        raise ValueError(f"Datasets directory not found: {DATASETS_DIR}")
    
    all_dfs = []
    
    if dataset_dates:
        # Load specific dates
        for date in dataset_dates:
            csv_path = DATASETS_DIR / f"http_requests_{date}.csv"
            if csv_path.exists():
                df = pd.read_csv(csv_path)
                all_dfs.append(df)
                logger.info(f"Loaded {len(df)} samples from {csv_path.name}")
            else:
                logger.warning(f"Dataset not found: {csv_path}")
    else:
        # Load all available datasets
        for csv_file in sorted(DATASETS_DIR.glob("http_requests_*.csv")):
            df = pd.read_csv(csv_file)
            all_dfs.append(df)
            logger.info(f"Loaded {len(df)} samples from {csv_file.name}")
    
    if not all_dfs:
        raise ValueError("No datasets found to load")
    
    # Concatenate all datasets
    combined_df = pd.concat(all_dfs, ignore_index=True)
    
    return combined_df


# ============================================================
# Model Backup and Restore
# ============================================================

@app.get("/backups")
async def list_backups():
    """List model backups"""
    if not BACKUP_DIR.exists():
        return {"backups": []}
    
    backups = []
    for backup_file in sorted(BACKUP_DIR.glob("*.joblib"), reverse=True):
        stat = backup_file.stat()
        backups.append({
            "name": backup_file.stem,
            "file": backup_file.name,
            "size_bytes": stat.st_size,
            "created_at": datetime.fromtimestamp(stat.st_mtime).isoformat()
        })
    
    return {"backups": backups}


@app.post("/restore/{backup_name}")
async def restore_backup(backup_name: str):
    """Restore a model from backup"""
    backup_path = BACKUP_DIR / f"{backup_name}.joblib"
    
    if not backup_path.exists():
        raise HTTPException(status_code=404, detail=f"Backup not found: {backup_name}")
    
    # Determine original model name
    model_name = backup_name.rsplit("_", 2)[0]  # Remove timestamp suffix
    model_path = MODELS_DIR / f"{model_name}.joblib"
    
    # Backup current model first
    if model_path.exists():
        current_backup = BACKUP_DIR / f"{model_name}_pre_restore_{datetime.utcnow().strftime('%Y%m%d_%H%M%S')}.joblib"
        shutil.copy2(model_path, current_backup)
        logger.info(f"Backed up current model to {current_backup}")
    
    # Restore from backup
    shutil.copy2(backup_path, model_path)
    logger.info(f"Restored {backup_name} to {model_path}")
    
    return {
        "status": "restored",
        "backup_name": backup_name,
        "model_name": model_name,
        "message": f"Successfully restored {model_name} from backup"
    }


# ============================================================
# Training Logs
# ============================================================

@app.get("/training-logs")
async def list_training_logs():
    """List training logs"""
    if not TRAINING_LOGS_DIR.exists():
        return {"logs": []}
    
    logs = []
    for log_file in sorted(TRAINING_LOGS_DIR.glob("*.json"), reverse=True):
        try:
            with open(log_file, 'r') as f:
                log_data = json.load(f)
            logs.append({
                "job_id": log_data.get("job_id"),
                "model_name": log_data.get("model_name"),
                "completed_at": log_data.get("completed_at"),
                "accuracy": log_data.get("accuracy"),
                "samples_used": log_data.get("samples_used")
            })
        except:
            continue
    
    return {"logs": logs}


@app.get("/training-logs/{job_id}")
async def get_training_log(job_id: str):
    """Get detailed training log"""
    log_file = TRAINING_LOGS_DIR / f"{job_id}.json"
    
    if not log_file.exists():
        raise HTTPException(status_code=404, detail=f"Training log not found: {job_id}")
    
    with open(log_file, 'r') as f:
        return json.load(f)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=9011)
