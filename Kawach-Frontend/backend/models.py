"""
Data models and schemas for the Kawach Master Backend
Defines request/response schemas for all API endpoints
"""

from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Dict, Any
from datetime import datetime
from enum import Enum

# ===========================
# Enums
# ===========================

class WAFType(str, Enum):
    """Supported WAF types"""
    MODSECURITY = "modsecurity"
    NGINX = "nginx"
    CLOUDFLARE = "cloudflare"
    AWS_WAF = "aws_waf"
    CUSTOM = "custom"

class RuleStatus(str, Enum):
    """Rule lifecycle status"""
    PENDING_APPROVAL = "pending_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    DEPLOYED = "deployed"

class RuleSeverity(str, Enum):
    """Rule severity levels"""
    CRITICAL = "CRITICAL"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

class RuleAction(str, Enum):
    """Rule action types"""
    BLOCK = "block"
    LOG = "log"
    CHALLENGE = "challenge"

class DecisionType(str, Enum):
    """Request decision types"""
    ALLOW = "ALLOW"
    BLOCK = "BLOCK"

class DeploymentTarget(str, Enum):
    """Deployment targets"""
    PRODUCTION = "production"
    STAGING = "staging"
    TESTING = "testing"

# ===========================
# Feature Models
# ===========================

class HTTPFeatures(BaseModel):
    """HTTP request features extracted during inline detection"""
    path_entropy: float = Field(..., description="Entropy of URL path")
    query_length: int = Field(..., description="Length of query string")
    header_count: int = Field(..., description="Number of headers")
    ua_length: int = Field(..., description="User agent length")
    body_length: int = Field(..., description="Request body length")
    is_tls: int = Field(..., description="Is TLS connection (0 or 1)")
    dst_port: int = Field(..., description="Destination port")

class ZeekFeatures(BaseModel):
    """Zeek network features"""
    ts: float = Field(..., description="Timestamp")
    uid: str = Field(..., description="Connection UID")
    destination_port: int
    flow_duration: float
    total_fwd_packets: int
    total_backward_packets: int
    flow_bytes_s: float
    
    class Config:
        extra = "allow"  # Allow additional zeek features

class MLFeatures(BaseModel):
    """ML model input features"""
    method: str = Field(..., description="HTTP method")
    url: str = Field(..., description="Request URL")
    normalizedURL: str = Field(..., description="Normalized URL")
    payload: str = Field(..., description="Request payload")
    headers: str = Field(..., description="Request headers")

# ===========================
# Request/Response Models
# ===========================

class BlockedRequest(BaseModel):
    """Blocked HTTP request"""
    request_id: str
    timestamp: datetime
    anomaly_score: float = Field(..., ge=0, le=1)
    reasons: List[str]
    features: Dict[str, Any]
    client_ip: Optional[str] = None
    status: str = "pending_review"
    rule_generated: bool = False
    admin_approved: bool = False
    file_path: Optional[str] = None
    classification: Optional[str] = None
    isWarning: bool = False


class AllowedRequest(BaseModel):
    """Allowed HTTP request"""
    request_id: str
    timestamp: datetime
    anomaly_score: float = Field(..., ge=0, le=1)
    reasons: List[str] = []
    features: Dict[str, Any]
    client_ip: Optional[str] = None
    status: str = "allowed"
    file_path: Optional[str] = None
    classification: Optional[str] = None
    isWarning: bool = True


class BlockedRequestsResponse(BaseModel):
    """Response containing blocked requests"""
    count: int
    requests: List[Dict[str, Any]]


class AllowedRequestsResponse(BaseModel):
    """Response containing allowed requests"""
    count: int
    requests: List[Dict[str, Any]]

class CorrelatedData(BaseModel):
    """Data combining inline and Zeek features"""
    request_id: str
    timestamp: datetime
    correlation_time: datetime
    inline_detection: Dict[str, Any]
    zeek_features: Dict[str, Any]
    rule_metadata: Optional[Dict[str, Any]] = None

class RuleMetadata(BaseModel):
    """Metadata about a generated rule"""
    request_id: str
    waf_type: WAFType
    rule_id: str
    rule_content: str
    rule_file: str
    severity: RuleSeverity
    action: RuleAction
    status: RuleStatus
    generation_time: datetime
    approval_time: Optional[datetime] = None
    deployment_time: Optional[datetime] = None
    admin_id: Optional[str] = None
    admin_notes: Optional[str] = None
    deployed: bool = False
    deployment_target: Optional[DeploymentTarget] = None

# ===========================
# Admin API Schemas
# ===========================

class RuleApprovalRequest(BaseModel):
    """Request to approve or reject a rule"""
    request_id: str
    approved: bool
    admin_notes: Optional[str] = Field(None, max_length=500)
    admin_id: str

class RuleApprovalResponse(BaseModel):
    """Response from rule approval"""
    request_id: str
    status: str
    message: str

class RuleDeploymentRequest(BaseModel):
    """Request to deploy a rule"""
    request_id: str
    deployment_target: DeploymentTarget = DeploymentTarget.PRODUCTION

class RuleDeploymentResponse(BaseModel):
    """Response from rule deployment"""
    request_id: str
    status: str
    deployment_target: DeploymentTarget
    message: str

class RuleDetail(BaseModel):
    """Detailed information about a specific rule"""
    request_id: str
    timestamp: datetime
    correlation_time: Optional[datetime] = None
    inline_detection: Dict[str, Any]
    zeek_features: Dict[str, Any]
    rule_metadata: Dict[str, Any]
    http_log: Dict[str, Any]

class PendingRulesResponse(BaseModel):
    """Response containing pending rules"""
    count: int
    rules: List[Dict[str, Any]]

class ApprovedRulesResponse(BaseModel):
    """Response containing approved rules"""
    count: int
    rules: List[Dict[str, Any]]

class StatisticsResponse(BaseModel):
    """System statistics"""
    total_blocked: int
    rules_generated: int
    rules_pending: int
    rules_approved: int
    rules_rejected: int
    rules_deployed: int
    avg_anomaly_score: float
    waf_types: Dict[str, int]

# ===========================
# Rule Generation Schemas
# ===========================

class GenerateRuleRequest(BaseModel):
    """Request to generate a WAF rule"""
    request_id: str
    waf_type: WAFType
    severity: RuleSeverity = RuleSeverity.HIGH
    action: RuleAction = RuleAction.BLOCK

class GenerateRuleResponse(BaseModel):
    """Response from rule generation"""
    request_id: str
    waf_type: WAFType
    rule_content: str
    rule_id: str
    file_path: str
    status: str

class SupportedWAFsResponse(BaseModel):
    """Response listing supported WAFs"""
    supported_wafs: List[str]
    adapters: Dict[str, Any]

# ===========================
# ML Inference Schemas
# ===========================

class ModelPredictionRequest(BaseModel):
    """Request for ML model prediction"""
    data: MLFeatures

class ModelBatchPredictionRequest(BaseModel):
    """Request for batch ML predictions"""
    data: List[MLFeatures]

class ModelPrediction(BaseModel):
    """Single model prediction result"""
    prediction: str
    prediction_encoded: int
    probabilities: Dict[str, float]
    confidence: float

class ModelPredictionResponse(BaseModel):
    """Response with single prediction"""
    prediction: str
    prediction_encoded: int
    probabilities: Dict[str, float]
    confidence: float

class ModelBatchPredictionResponse(BaseModel):
    """Response with batch predictions"""
    predictions: List[ModelPrediction]
    total: int
    success: int
    failed: int

class ModelInfo(BaseModel):
    """Information about an ML model"""
    name: str
    features: List[str]
    num_features: int
    num_encoders: int
    classes: List[int]
    loaded_at: str
    type: str
    confusion_matrix: List[List[int]]
    accuracy: float
    precision: float
    recall: float

class ModelsListResponse(BaseModel):
    """Response listing available models"""
    models: List[str]
    total: int

# ===========================
# System/Health Schemas
# ===========================

class ServiceHealth(BaseModel):
    """Health status of a service"""
    name: str
    status: str  # "healthy", "unhealthy", "down"
    latency_ms: Optional[int] = None
    error: Optional[str] = None

class SystemHealthResponse(BaseModel):
    """Overall system health"""
    status: str
    timestamp: datetime
    services: List[ServiceHealth]
    healthy_count: int
    total_services: int

class HealthCheckResponse(BaseModel):
    """Simple health check response"""
    status: str
    service: str

# ===========================
# Error Schemas
# ===========================

class ErrorResponse(BaseModel):
    """Standard error response"""
    detail: str
    status_code: int
    error_type: str
    request_id: Optional[str] = None

# ===========================
# Dashboard Schemas
# ===========================

class DashboardOverview(BaseModel):
    """Dashboard overview data"""
    total_blocked: int
    total_approved: int
    total_deployed: int
    avg_score: float
    pending_count: int

class DashboardRules(BaseModel):
    """Dashboard rules data"""
    pending: List[Dict[str, Any]]
    approved: List[Dict[str, Any]]
    by_waf: Dict[str, int]

class DashboardTrends(BaseModel):
    """Dashboard trend data"""
    recent_blocked: List[Dict[str, Any]]
    top_patterns: List[Dict[str, Any]]

class DashboardSystem(BaseModel):
    """Dashboard system info"""
    supported_wafs: List[str]
    health: List[ServiceHealth]

class DashboardResponse(BaseModel):
    """Complete dashboard data"""
    overview: DashboardOverview
    rules: DashboardRules
    trends: DashboardTrends
    system: DashboardSystem

# ===========================
# Async Inference Schemas
# ===========================

class DetectionResult(BaseModel):
    """Single detection result (DDoS or PortScan)"""
    prediction: str
    confidence: float
    probabilities: Dict[str, float]
    is_attack: bool


class AsyncDetection(BaseModel):
    """Async detection result for DDoS/PortScan"""
    timestamp: datetime
    request_id: str
    uid: str
    source_ip: str
    dest_ip: str
    dest_port: int
    ddos_detection: DetectionResult
    portscan_detection: DetectionResult
    alert: bool
    inference_type: str = "async"


class RecentDetectionsResponse(BaseModel):
    """Response containing recent detections"""
    detections: List[Dict[str, Any]]
    total: int


class AlertsResponse(BaseModel):
    """Response containing alerts"""
    alerts: List[Dict[str, Any]]
    total_alerts: int


class ManualInferenceRequest(BaseModel):
    """Request for manual async inference"""
    features: Dict[str, Any]


class ManualInferenceResponse(BaseModel):
    """Response from manual async inference"""
    ddos_detection: DetectionResult
    portscan_detection: DetectionResult
    alert: bool


# ===========================
# Dataset Generator Schemas
# ===========================

class DatasetInfo(BaseModel):
    """Information about a generated dataset"""
    name: str
    date: str
    rows: int
    path: str
    classification_counts: Optional[Dict[str, int]] = None


class DatasetsListResponse(BaseModel):
    """Response listing available datasets"""
    datasets: List[DatasetInfo]


class DatasetEntry(BaseModel):
    """Single entry in a dataset"""
    Method: str
    URL: str
    classification: str
    
    class Config:
        extra = "allow"


class DatasetEntriesResponse(BaseModel):
    """Response with dataset entries"""
    date: str
    offset: int
    limit: int
    count: int
    data: List[Dict[str, Any]]


class LogRequestData(BaseModel):
    """Request to log a raw HTTP request"""
    request_id: str
    timestamp: Optional[datetime] = None
    method: str
    uri: str
    body: str = ""
    body_length: int = 0
    headers: Dict[str, str]


class UpdateClassificationRequest(BaseModel):
    """Request to update classification for a request"""
    request_id: str
    classification: str = Field(..., pattern="^(normal|anomalous)$")


# ===========================
# Model Retrain Schemas
# ===========================

class TrainingDatasetInfo(BaseModel):
    """Information about a training dataset"""
    name: str
    date: str
    rows: int
    path: str
    classification_counts: Optional[Dict[str, int]] = None


class TrainingDatasetsResponse(BaseModel):
    """Response listing training datasets"""
    datasets: List[TrainingDatasetInfo]
    total_datasets: int
    total_samples: int


class TrainedModelInfo(BaseModel):
    """Information about a trained model"""
    name: str
    file: str
    size_bytes: int
    modified_at: datetime
    metadata: Optional[Dict[str, Any]] = None


class TrainedModelsResponse(BaseModel):
    """Response listing trained models"""
    models: List[TrainedModelInfo]


class RetrainRequest(BaseModel):
    """Request to retrain a model"""
    model_name: str = "csic_rf_model"
    dataset_dates: Optional[List[str]] = None
    test_size: float = Field(0.2, ge=0.1, le=0.5)
    n_estimators: int = Field(100, ge=10, le=500)
    random_state: int = 42
    min_samples: int = Field(100, ge=10)


class RetrainJobResponse(BaseModel):
    """Response from starting a training job"""
    job_id: str
    status: str
    message: str


class TrainingJobStatus(BaseModel):
    """Status of a training job"""
    job_id: str
    model_name: str
    status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    samples_used: Optional[int] = None
    accuracy: Optional[float] = None
    error: Optional[str] = None
    metrics: Optional[Dict[str, Any]] = None


class TrainingJobsResponse(BaseModel):
    """Response listing training jobs"""
    jobs: List[Dict[str, Any]]
    total: int


class ModelBackupInfo(BaseModel):
    """Information about a model backup"""
    name: str
    file: str
    size_bytes: int
    created_at: datetime


class BackupsResponse(BaseModel):
    """Response listing model backups"""
    backups: List[ModelBackupInfo]


class RestoreBackupResponse(BaseModel):
    """Response from restoring a backup"""
    status: str
    backup_name: str
    model_name: str
    message: str


class TrainingLogSummary(BaseModel):
    """Summary of a training log"""
    job_id: str
    model_name: str
    completed_at: datetime
    accuracy: float
    samples_used: int


class TrainingLogsResponse(BaseModel):
    """Response listing training logs"""
    logs: List[TrainingLogSummary]


class TrainingLogDetail(BaseModel):
    """Detailed training log"""
    job_id: str
    model_name: str
    started_at: datetime
    completed_at: datetime
    samples_used: int
    accuracy: float
    classification_report: Optional[Dict[str, Any]] = None
    confusion_matrix: Optional[List[List[int]]] = None
    parameters: Optional[Dict[str, Any]] = None


# ===========================
# Inline Inference Schemas
# ===========================

class InlineInferenceRequest(BaseModel):
    """Request for inline model inference"""
    request_id: str
    model_name: str = Field(..., pattern="^(csic_rf_model|phishing_rf_model)$")
    features: Dict[str, Any]


class InlineInferenceResponse(BaseModel):
    """Response from inline inference"""
    request_id: str
    model_name: str
    prediction: str
    confidence: float
    probabilities: Dict[str, float]
    malicious: bool
    decision: str  # "ALLOW" or "BLOCK"


# ===========================
# CSIC Model Prediction Schemas
# ===========================

class CSICPredictionRequest(BaseModel):
    """Request for CSIC model prediction"""
    data: Dict[str, Any]


class CSICBatchPredictionRequest(BaseModel):
    """Request for CSIC batch prediction"""
    data: List[Dict[str, Any]]
