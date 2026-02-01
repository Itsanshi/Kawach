"""
Model Retrain API routes
Endpoints for ML model retraining and management
"""

from fastapi import APIRouter, HTTPException, Depends, Path
import logging
from http_client import HTTPClient, get_http_client, HTTPError
from service_clients import ServiceClients
from models import (
    TrainingDatasetsResponse, TrainedModelsResponse, TrainingDatasetInfo, TrainedModelInfo,
    RetrainRequest, RetrainJobResponse, TrainingJobStatus, TrainingJobsResponse,
    BackupsResponse, ModelBackupInfo, RestoreBackupResponse,
    TrainingLogsResponse, TrainingLogDetail, TrainingLogSummary
)

router = APIRouter()
logger = logging.getLogger(__name__)


async def get_service_clients() -> ServiceClients:
    """Dependency to get service clients"""
    http_client = await get_http_client()
    return ServiceClients(http_client)


# ===========================
# Health Check
# ===========================

@router.get("/health")
async def model_retrain_health(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get model retrain API health status
    
    Returns:
        Health status including retraining status and available datasets/models
    """
    try:
        logger.info("Checking model retrain health")
        result = await clients.model_retrain.health()
        return result
    except HTTPError as e:
        logger.error(f"Model retrain health check failed: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in model_retrain_health: {str(e)}", exc_info=True)
        raise HTTPException(status_code=503, detail="Model retrain service unavailable")


# ===========================
# List Training Datasets
# ===========================

@router.get("/datasets", response_model=TrainingDatasetsResponse)
async def list_training_datasets(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    List datasets available for training
    
    Returns:
        TrainingDatasetsResponse: List of available training datasets
    """
    try:
        logger.info("Fetching training datasets")
        
        result = await clients.model_retrain.list_datasets()
        
        datasets = [
            TrainingDatasetInfo(
                name=d.get("name", ""),
                date=d.get("date", ""),
                rows=d.get("rows", 0),
                path=d.get("path", ""),
                classification_counts=d.get("classification_counts")
            )
            for d in result.get("datasets", [])
        ]
        
        return TrainingDatasetsResponse(
            datasets=datasets,
            total_datasets=result.get("total_datasets", len(datasets)),
            total_samples=result.get("total_samples", 0)
        )
    except HTTPError as e:
        logger.error(f"Failed to fetch training datasets: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in list_training_datasets: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# List Trained Models
# ===========================

@router.get("/models", response_model=TrainedModelsResponse)
async def list_trained_models(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    List trained models
    
    Returns:
        TrainedModelsResponse: List of trained models with metadata
    """
    try:
        logger.info("Fetching trained models")
        
        result = await clients.model_retrain.list_models()
        
        models = []
        for m in result.get("models", []):
            try:
                models.append(TrainedModelInfo(
                    name=m.get("name", ""),
                    file=m.get("file", ""),
                    size_bytes=m.get("size_bytes", 0),
                    modified_at=m.get("modified_at"),
                    metadata=m.get("metadata")
                ))
            except Exception as parse_error:
                logger.warning(f"Failed to parse model info: {parse_error}")
        
        return TrainedModelsResponse(models=models)
    except HTTPError as e:
        logger.error(f"Failed to fetch trained models: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in list_trained_models: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# Retrain CSIC Model (Async)
# ===========================

@router.post("/csic", response_model=RetrainJobResponse)
async def retrain_csic_async(
    request: RetrainRequest,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Start a background training job for the CSIC model
    
    Args:
        request: RetrainRequest with training parameters
    
    Returns:
        RetrainJobResponse: Job ID and status
    """
    try:
        logger.info(f"Starting async retraining for model {request.model_name}")
        
        result = await clients.model_retrain.retrain_csic_async(
            model_name=request.model_name,
            dataset_dates=request.dataset_dates,
            test_size=request.test_size,
            n_estimators=request.n_estimators,
            random_state=request.random_state,
            min_samples=request.min_samples
        )
        
        return RetrainJobResponse(
            job_id=result.get("job_id", ""),
            status=result.get("status", "pending"),
            message=result.get("message", "Training job started")
        )
    except HTTPError as e:
        if e.status_code == 403:
            logger.warning("Retraining is disabled")
            raise HTTPException(
                status_code=403,
                detail="Retraining is currently disabled. Set RETRAINING_ENABLED=true to enable."
            )
        logger.error(f"Failed to start retraining: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in retrain_csic_async: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# Retrain CSIC Model (Sync)
# ===========================

@router.post("/csic/sync")
async def retrain_csic_sync(
    request: RetrainRequest,
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Train synchronously (blocking) - use for smaller datasets
    
    Args:
        request: RetrainRequest with training parameters
    
    Returns:
        Training result with metrics
    """
    try:
        logger.info(f"Starting sync retraining for model {request.model_name}")
        
        result = await clients.model_retrain.retrain_csic_sync(
            model_name=request.model_name,
            dataset_dates=request.dataset_dates,
            test_size=request.test_size,
            n_estimators=request.n_estimators,
            random_state=request.random_state,
            min_samples=request.min_samples
        )
        
        return result
    except HTTPError as e:
        if e.status_code == 403:
            logger.warning("Retraining is disabled")
            raise HTTPException(
                status_code=403,
                detail="Retraining is currently disabled. Set RETRAINING_ENABLED=true to enable."
            )
        logger.error(f"Failed to complete retraining: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in retrain_csic_sync: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# Training Job Status
# ===========================

@router.get("/status/{job_id}", response_model=TrainingJobStatus)
async def get_training_status(
    job_id: str = Path(..., description="Training job ID"),
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Check the status of a background training job
    
    Args:
        job_id: Training job identifier
    
    Returns:
        TrainingJobStatus: Current status and metrics of the job
    """
    try:
        logger.info(f"Fetching training status for job {job_id}")
        
        result = await clients.model_retrain.get_training_status(job_id)
        
        return TrainingJobStatus(
            job_id=result.get("job_id", job_id),
            model_name=result.get("model_name", ""),
            status=result.get("status", "unknown"),
            started_at=result.get("started_at"),
            completed_at=result.get("completed_at"),
            samples_used=result.get("samples_used"),
            accuracy=result.get("accuracy"),
            error=result.get("error"),
            metrics=result.get("metrics")
        )
    except HTTPError as e:
        if e.status_code == 404:
            logger.warning(f"Training job not found: {job_id}")
            raise HTTPException(status_code=404, detail=f"Training job {job_id} not found")
        logger.error(f"Failed to fetch training status: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_training_status: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# List Training Jobs
# ===========================

@router.get("/jobs", response_model=TrainingJobsResponse)
async def list_training_jobs(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    List all training jobs (current session)
    
    Returns:
        TrainingJobsResponse: List of all training jobs
    """
    try:
        logger.info("Fetching training jobs")
        
        result = await clients.model_retrain.list_training_jobs()
        
        return TrainingJobsResponse(
            jobs=result.get("jobs", []),
            total=result.get("total", 0)
        )
    except HTTPError as e:
        logger.error(f"Failed to fetch training jobs: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in list_training_jobs: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# Model Backups
# ===========================

@router.get("/backups", response_model=BackupsResponse)
async def list_backups(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    List backups of previous models
    
    Returns:
        BackupsResponse: List of model backups
    """
    try:
        logger.info("Fetching model backups")
        
        result = await clients.model_retrain.list_backups()
        
        backups = []
        for b in result.get("backups", []):
            try:
                backups.append(ModelBackupInfo(
                    name=b.get("name", ""),
                    file=b.get("file", ""),
                    size_bytes=b.get("size_bytes", 0),
                    created_at=b.get("created_at")
                ))
            except Exception as parse_error:
                logger.warning(f"Failed to parse backup info: {parse_error}")
        
        return BackupsResponse(backups=backups)
    except HTTPError as e:
        logger.error(f"Failed to fetch backups: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in list_backups: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# Restore Backup
# ===========================

@router.post("/restore/{backup_name}", response_model=RestoreBackupResponse)
async def restore_backup(
    backup_name: str = Path(..., description="Name of the backup to restore"),
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Restore a previous model version
    
    Args:
        backup_name: Name of the backup to restore
    
    Returns:
        RestoreBackupResponse: Restoration status
    """
    try:
        logger.info(f"Restoring backup {backup_name}")
        
        result = await clients.model_retrain.restore_backup(backup_name)
        
        return RestoreBackupResponse(
            status=result.get("status", "restored"),
            backup_name=result.get("backup_name", backup_name),
            model_name=result.get("model_name", ""),
            message=result.get("message", "Backup restored successfully")
        )
    except HTTPError as e:
        if e.status_code == 404:
            logger.warning(f"Backup not found: {backup_name}")
            raise HTTPException(status_code=404, detail=f"Backup {backup_name} not found")
        logger.error(f"Failed to restore backup: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in restore_backup: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# Training Logs
# ===========================

@router.get("/logs", response_model=TrainingLogsResponse)
async def list_training_logs(
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    List historical training logs
    
    Returns:
        TrainingLogsResponse: List of training logs
    """
    try:
        logger.info("Fetching training logs")
        
        result = await clients.model_retrain.list_training_logs()
        
        logs = []
        for log in result.get("logs", []):
            try:
                logs.append(TrainingLogSummary(
                    job_id=log.get("job_id", ""),
                    model_name=log.get("model_name", ""),
                    completed_at=log.get("completed_at"),
                    accuracy=log.get("accuracy", 0.0),
                    samples_used=log.get("samples_used", 0)
                ))
            except Exception as parse_error:
                logger.warning(f"Failed to parse training log: {parse_error}")
        
        return TrainingLogsResponse(logs=logs)
    except HTTPError as e:
        logger.error(f"Failed to fetch training logs: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in list_training_logs: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")


# ===========================
# Training Log Detail
# ===========================

@router.get("/logs/{job_id}", response_model=TrainingLogDetail)
async def get_training_log(
    job_id: str = Path(..., description="Training job ID"),
    clients: ServiceClients = Depends(get_service_clients)
):
    """
    Get detailed log for a specific training job
    
    Args:
        job_id: Training job identifier
    
    Returns:
        TrainingLogDetail: Detailed training log with metrics
    """
    try:
        logger.info(f"Fetching training log for job {job_id}")
        
        result = await clients.model_retrain.get_training_log(job_id)
        
        return TrainingLogDetail(
            job_id=result.get("job_id", job_id),
            model_name=result.get("model_name", ""),
            started_at=result.get("started_at"),
            completed_at=result.get("completed_at"),
            samples_used=result.get("samples_used", 0),
            accuracy=result.get("accuracy", 0.0),
            classification_report=result.get("classification_report"),
            confusion_matrix=result.get("confusion_matrix"),
            parameters=result.get("parameters")
        )
    except HTTPError as e:
        if e.status_code == 404:
            logger.warning(f"Training log not found: {job_id}")
            raise HTTPException(status_code=404, detail=f"Training log for {job_id} not found")
        logger.error(f"Failed to fetch training log: {e.message}")
        raise HTTPException(status_code=e.status_code, detail=e.message)
    except Exception as e:
        logger.error(f"Unexpected error in get_training_log: {str(e)}", exc_info=True)
        raise HTTPException(status_code=500, detail="Internal server error")
