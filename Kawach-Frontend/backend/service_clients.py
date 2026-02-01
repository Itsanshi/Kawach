"""
Service clients for communicating with Kawach external services
Each client encapsulates the API calls to a specific service
"""

import logging
from typing import Dict, Any, List, Optional
from http_client import HTTPClient, HTTPError
from config import config

logger = logging.getLogger(__name__)

class AdminAPIClient:
    """Client for Admin API (port 9006)"""
    
    def __init__(self, http_client: HTTPClient):
        self.http_client = http_client
        self.base_url = config.ADMIN_API_BASE_URL
    
    async def health(self) -> Dict[str, Any]:
        """Get admin API health status"""
        return await self.http_client.get(f"{self.base_url}/health")
    
    async def get_pending_rules(self, page: int = 1, page_size: int = 50) -> Dict[str, Any]:
        """Get all pending rules"""
        return await self.http_client.get(
            f"{self.base_url}/rules/pending",
            params={"page": page, "page_size": page_size}
        )
    
    async def get_approved_rules(self, page: int = 1, page_size: int = 50) -> Dict[str, Any]:
        """Get all approved rules"""
        return await self.http_client.get(
            f"{self.base_url}/rules/approved",
            params={"page": page, "page_size": page_size}
        )
    
    async def get_rule_details(self, request_id: str) -> Dict[str, Any]:
        """Get detailed information about a specific rule"""
        return await self.http_client.get(f"{self.base_url}/rules/{request_id}")
    
    async def approve_rule(
        self,
        request_id: str,
        approved: bool,
        admin_id: str,
        admin_notes: Optional[str] = None
    ) -> Dict[str, Any]:
        """Approve or reject a rule"""
        return await self.http_client.post(
            f"{self.base_url}/rules/approve",
            json_data={
                "request_id": request_id,
                "approved": approved,
                "admin_id": admin_id,
                "admin_notes": admin_notes
            }
        )
    
    async def deploy_rule(
        self,
        request_id: str,
        deployment_target: str = "production"
    ) -> Dict[str, Any]:
        """Deploy an approved rule"""
        return await self.http_client.post(
            f"{self.base_url}/rules/deploy",
            json_data={
                "request_id": request_id,
                "deployment_target": deployment_target
            }
        )
    
    async def get_statistics(self) -> Dict[str, Any]:
        """Get system statistics"""
        return await self.http_client.get(f"{self.base_url}/statistics")
    
    async def get_blocked_requests(self) -> Dict[str, Any]:
        """Get all blocked requests"""
        return await self.http_client.get(f"{self.base_url}/requests/blocked")
    
    async def get_allowed_requests(self) -> Dict[str, Any]:
        """Get all allowed requests"""
        return await self.http_client.get(f"{self.base_url}/requests/allowed")

    async def get_correlated_requests(self) -> Dict[str, Any]:
        """Get correlated requests data"""
        return await self.http_client.get(f"{self.base_url}/requests/correlated")

    async def get_rule_queue(self) -> Dict[str, Any]:
        """Get pending rule generation queue across buckets"""
        return await self.http_client.get(f"{self.base_url}/rules/queue")


class RuleGenerationClient:
    """Client for Rule Generation API (port 9005)"""
    
    def __init__(self, http_client: HTTPClient):
        self.http_client = http_client
        self.base_url = config.RULE_GEN_API_BASE_URL
    
    async def health(self) -> Dict[str, Any]:
        """Get rule generation API health status"""
        return await self.http_client.get(f"{self.base_url}/health")
    
    async def generate_rule(
        self,
        request_id: str,
        waf_type: str,
        severity: str = "HIGH",
        action: str = "block"
    ) -> Dict[str, Any]:
        """Generate a WAF rule from correlated data"""
        return await self.http_client.post(
            f"{self.base_url}/generate-rule",
            json_data={
                "request_id": request_id,
                "waf_type": waf_type,
                "severity": severity,
                "action": action
            }
        )
    
    async def get_pending_rules(self) -> Dict[str, Any]:
        """Get pending rules from generation service"""
        return await self.http_client.get(f"{self.base_url}/rules/pending")
    
    async def get_supported_wafs(self) -> Dict[str, Any]:
        """Get supported WAF types"""
        return await self.http_client.get(f"{self.base_url}/supported-wafs")

    async def get_rule_queue(self) -> Dict[str, Any]:
        """Get pending rule generation queue from rulelist endpoint"""
        return await self.http_client.get(f"{self.base_url}/rulelist/queue")

    async def get_generated_rules(self, include_content: bool = False) -> Dict[str, Any]:
        """Get generated rules with optional content inclusion"""
        return await self.http_client.get(
            f"{self.base_url}/rules/generated",
            params={"include_content": str(include_content).lower()}
        )


class MLInferenceClient:
    """Client for ML Inference API (port 9010)"""
    
    def __init__(self, http_client: HTTPClient):
        self.http_client = http_client
        self.base_url = config.ML_API_BASE_URL
    
    async def health(self) -> Dict[str, Any]:
        """Get ML API health status"""
        return await self.http_client.get(f"{self.base_url}/health")
    
    async def list_models(self) -> Dict[str, Any]:
        """List available ML models"""
        return await self.http_client.get(f"{self.base_url}/models")
    
    async def load_model(self, model_name: str) -> Dict[str, Any]:
        """Load an ML model"""
        return await self.http_client.post(f"{self.base_url}/models/{model_name}/load")
    
    async def unload_model(self, model_name: str) -> Dict[str, Any]:
        """Unload an ML model"""
        return await self.http_client.delete(f"{self.base_url}/models/{model_name}/unload")
    
    async def get_model_info(self, model_name: str) -> Dict[str, Any]:
        """Get information about a specific model"""
        return await self.http_client.get(f"{self.base_url}/models/{model_name}/info")
    
    async def predict(self, model_name: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Make a single prediction"""
        return await self.http_client.post(
            f"{self.base_url}/predict/{model_name}",
            json_data={"data": data}
        )
    
    async def predict_batch(self, model_name: str, data: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Make batch predictions"""
        return await self.http_client.post(
            f"{self.base_url}/predict/{model_name}/batch",
            json_data={"data": data}
        )


class DecisionAPIClient:
    """Client for Decision API (port 9004) - Internal"""
    
    def __init__(self, http_client: HTTPClient):
        self.http_client = http_client
        self.base_url = config.DECISION_API_BASE_URL
    
    async def health(self) -> Dict[str, Any]:
        """Get decision API health status"""
        return await self.http_client.get(f"{self.base_url}/health")
    
    async def decide(
        self,
        request_id: str,
        anomaly_score: float,
        reasons: List[str],
        features: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Make a block/allow decision"""
        return await self.http_client.post(
            f"{self.base_url}/decide",
            json_data={
                "request_id": request_id,
                "anomaly_score": anomaly_score,
                "reasons": reasons,
                "features": features
            }
        )


class AnomalyEngineClient:
    """Client for Anomaly Engine (port 9003) - Internal"""
    
    def __init__(self, http_client: HTTPClient):
        self.http_client = http_client
        self.base_url = config.ANOMALY_ENGINE_BASE_URL
    
    async def health(self) -> Dict[str, Any]:
        """Get anomaly engine health status"""
        return await self.http_client.get(f"{self.base_url}/health")
    
    async def analyze(
        self,
        request_id: str,
        features: Dict[str, Any],
        feature_view: str = "http_v1"
    ) -> Dict[str, Any]:
        """Analyze request for anomalies"""
        return await self.http_client.post(
            f"{self.base_url}/analyze",
            json_data={
                "request_id": request_id,
                "feature_view": feature_view,
                "features": features
            }
        )


class FeatureExtractorClient:
    """Client for Feature Extractor (port 9002) - Internal"""
    
    def __init__(self, http_client: HTTPClient):
        self.http_client = http_client
        self.base_url = config.FEATURE_EXTRACTOR_BASE_URL
    
    async def health(self) -> Dict[str, Any]:
        """Get feature extractor health status"""
        return await self.http_client.get(f"{self.base_url}/health")
    
    async def extract(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Extract features from a request"""
        headers = {"X-RRSI": str(request_data)}
        return await self.http_client.get(
            f"{self.base_url}/extract",
            headers=headers
        )


class AsyncInferenceClient:
    """Client for Async Inference API (port 9008) - DDoS/PortScan detection"""
    
    def __init__(self, http_client: HTTPClient):
        self.http_client = http_client
        self.base_url = config.ASYNC_INFERENCE_BASE_URL
    
    async def health(self) -> Dict[str, Any]:
        """Get async inference API health status"""
        return await self.http_client.get(f"{self.base_url}/health")
    
    async def get_recent_detections(self, limit: int = 10) -> Dict[str, Any]:
        """Get recent async detection results"""
        return await self.http_client.get(
            f"{self.base_url}/detections/recent",
            params={"limit": limit}
        )
    
    async def get_alerts(self) -> Dict[str, Any]:
        """Get only attack detections (alerts)"""
        return await self.http_client.get(f"{self.base_url}/detections/alerts")
    
    async def manual_inference(self, features: Dict[str, Any]) -> Dict[str, Any]:
        """Trigger manual inference with provided Zeek flow features"""
        return await self.http_client.post(
            f"{self.base_url}/inference/manual",
            json_data={"features": features}
        )


class DatasetGeneratorClient:
    """Client for Dataset Generator API (port 9007)"""
    
    def __init__(self, http_client: HTTPClient):
        self.http_client = http_client
        self.base_url = config.DATASET_GENERATOR_BASE_URL
    
    async def health(self) -> Dict[str, Any]:
        """Get dataset generator health status"""
        return await self.http_client.get(f"{self.base_url}/health")
    
    async def log_request(self, request_data: Dict[str, Any]) -> Dict[str, Any]:
        """Log a raw HTTP request for dataset generation"""
        return await self.http_client.post(
            f"{self.base_url}/log-request",
            json_data=request_data
        )
    
    async def update_classification(
        self,
        request_id: str,
        classification: str
    ) -> Dict[str, Any]:
        """Update the classification for a request"""
        return await self.http_client.post(
            f"{self.base_url}/update-classification",
            json_data={
                "request_id": request_id,
                "classification": classification
            }
        )
    
    async def list_datasets(self) -> Dict[str, Any]:
        """List all available generated datasets"""
        return await self.http_client.get(f"{self.base_url}/datasets")
    
    async def get_dataset_entries(
        self,
        date: str,
        limit: int = 100,
        offset: int = 0
    ) -> Dict[str, Any]:
        """Get dataset entries for a specific date with pagination"""
        return await self.http_client.get(
            f"{self.base_url}/datasets/{date}",
            params={"limit": limit, "offset": offset}
        )


class ModelRetrainClient:
    """Client for Model Retrain API (port 9011)"""
    
    def __init__(self, http_client: HTTPClient):
        self.http_client = http_client
        self.base_url = config.MODEL_RETRAIN_BASE_URL
    
    async def health(self) -> Dict[str, Any]:
        """Get model retrain API health status"""
        return await self.http_client.get(f"{self.base_url}/health")
    
    async def list_datasets(self) -> Dict[str, Any]:
        """List datasets available for training"""
        return await self.http_client.get(f"{self.base_url}/datasets")
    
    async def list_models(self) -> Dict[str, Any]:
        """List trained models"""
        return await self.http_client.get(f"{self.base_url}/models")
    
    async def retrain_csic_async(
        self,
        model_name: str = "csic_rf_model",
        dataset_dates: Optional[List[str]] = None,
        test_size: float = 0.2,
        n_estimators: int = 100,
        random_state: int = 42,
        min_samples: int = 100
    ) -> Dict[str, Any]:
        """Start a background training job for the CSIC model"""
        return await self.http_client.post(
            f"{self.base_url}/retrain/csic",
            json_data={
                "model_name": model_name,
                "dataset_dates": dataset_dates,
                "test_size": test_size,
                "n_estimators": n_estimators,
                "random_state": random_state,
                "min_samples": min_samples
            }
        )
    
    async def retrain_csic_sync(
        self,
        model_name: str = "csic_rf_model",
        dataset_dates: Optional[List[str]] = None,
        test_size: float = 0.2,
        n_estimators: int = 100,
        random_state: int = 42,
        min_samples: int = 100
    ) -> Dict[str, Any]:
        """Train synchronously (blocking)"""
        return await self.http_client.post(
            f"{self.base_url}/retrain/csic/sync",
            json_data={
                "model_name": model_name,
                "dataset_dates": dataset_dates,
                "test_size": test_size,
                "n_estimators": n_estimators,
                "random_state": random_state,
                "min_samples": min_samples
            }
        )
    
    async def get_training_status(self, job_id: str) -> Dict[str, Any]:
        """Check the status of a background training job"""
        return await self.http_client.get(f"{self.base_url}/retrain/status/{job_id}")
    
    async def list_training_jobs(self) -> Dict[str, Any]:
        """List all training jobs"""
        return await self.http_client.get(f"{self.base_url}/retrain/jobs")
    
    async def list_backups(self) -> Dict[str, Any]:
        """List backups of previous models"""
        return await self.http_client.get(f"{self.base_url}/backups")
    
    async def restore_backup(self, backup_name: str) -> Dict[str, Any]:
        """Restore a previous model version"""
        return await self.http_client.post(f"{self.base_url}/restore/{backup_name}")
    
    async def list_training_logs(self) -> Dict[str, Any]:
        """List historical training logs"""
        return await self.http_client.get(f"{self.base_url}/training-logs")
    
    async def get_training_log(self, job_id: str) -> Dict[str, Any]:
        """Get detailed log for a specific training job"""
        return await self.http_client.get(f"{self.base_url}/training-logs/{job_id}")


class ServiceClients:
    """Container for all service clients"""
    
    def __init__(self, http_client: HTTPClient):
        self.http_client = http_client
        self.admin_api = AdminAPIClient(http_client)
        self.rule_generation = RuleGenerationClient(http_client)
        self.ml_inference = MLInferenceClient(http_client)
        self.decision_api = DecisionAPIClient(http_client)
        self.anomaly_engine = AnomalyEngineClient(http_client)
        self.feature_extractor = FeatureExtractorClient(http_client)
        self.async_inference = AsyncInferenceClient(http_client)
        self.dataset_generator = DatasetGeneratorClient(http_client)
        self.model_retrain = ModelRetrainClient(http_client)
    
    async def get_all_health(self) -> Dict[str, Any]:
        """Get health status of all services"""
        health_status = {}
        
        clients = [
            ("admin_api", self.admin_api),
            ("rule_generation", self.rule_generation),
            ("ml_inference", self.ml_inference),
            ("async_inference", self.async_inference),
            ("dataset_generator", self.dataset_generator),
            ("model_retrain", self.model_retrain),
            ("decision_api", self.decision_api),
            ("anomaly_engine", self.anomaly_engine),
            ("feature_extractor", self.feature_extractor),
        ]
        
        for name, client in clients:
            try:
                status = await client.health()
                health_status[name] = {
                    "status": "healthy",
                    "data": status
                }
            except HTTPError as e:
                health_status[name] = {
                    "status": "unhealthy",
                    "error": str(e)
                }
            except Exception as e:
                health_status[name] = {
                    "status": "down",
                    "error": str(e)
                }
        
        return health_status
