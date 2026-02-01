# Kawach Master API Specification

**Version:** 2.1.0  
**Last Updated:** 2026-01-04  
**Purpose:** Comprehensive API reference for building a master coordinator backend

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Authentication](#authentication)
- [Service Endpoints](#service-endpoints)
  - [Admin API (Port 9006)](#admin-api-port-9006)
  - [Rule Generation API (Port 9005)](#rule-generation-api-port-9005)
  - [ML Inference API (Port 9010)](#ml-inference-api-port-9010)
  - [Async Inference API (Port 9008)](#async-inference-api-port-9008)
  - [Dataset Generator API (Port 9007)](#dataset-generator-api-port-9007)
  - [Model Retrain API (Port 9011)](#model-retrain-api-port-9011)
  - [Decision API (Internal Port 9004)](#decision-api-internal-port-9004)
  - [Anomaly Engine (Internal Port 9003)](#anomaly-engine-internal-port-9003)
  - [Feature Extractor (Internal Port 9002)](#feature-extractor-internal-port-9002)
- [Data Models](#data-models)
- [Integration Patterns](#integration-patterns)
- [Workflows](#workflows)
- [Error Handling](#error-handling)
- [Rate Limiting](#rate-limiting)
- [Webhooks](#webhooks)

---

## Overview

Kawach provides a microservices-based security platform with:
- **Real-time threat detection** via inline ML pipeline
- **Network traffic analysis** via Zeek monitoring
- **WAF rule generation** with multi-WAF support
- **Admin approval workflow** for rule deployment
- **Multi-model ML inference** for advanced detection

### Base URLs

```
Admin API:              http://localhost:9006
Rule Generation API:    http://localhost:9005
ML Inference API:       http://localhost:9010
Async Inference API:    http://localhost:9008
Dataset Generator API:  http://localhost:9007
Model Retrain API:      http://localhost:9011
Gateway (Public):       https://localhost:8443
Feature Extractor:      http://localhost:9002
Anomaly Engine:         http://localhost:9003
```

### Service Communication

```
Frontend/Master Backend
    ↓
Admin API (9006) ←→ Rule Generation API (9005)
    ↓                       ↓
Correlated Logs ←→ Generated Rules
    ↑
Correlation Service ←→ Zeek Monitor → Async Inference (9008)
    ↑                                      ↓
Decision API (9004) ←→ Blocked/Allowed Logs   DDoS/PortScan Detection
    ↑                       ↓
Anomaly Engine (9003)   Dataset Generator (9007) ←→ Model Retrain API (9011)
    ↑                       ↓                           ↓
Feature Extractor (9002)  Training Datasets       Retrained Models
    ↑                                                   ↓
ML Gateway (8443) ←→ ML Inference API (9010) ←────────┘
```

---

## Architecture

### Request Flow

1. **Inline Detection Path**
   ```
   Client → ML Gateway → Feature Extractor → Anomaly Engine → Decision API
   ```
   - Generates unique `request_id`
   - Extracts features (entropy, headers, etc.)
   - Computes anomaly score
   - Blocks (403) or allows (200)
   - Logs to `/logs/blocked-requests/` or `/logs/allowed-requests/`

2. **Passive Monitoring Path**
   ```
   Traffic → Zeek Monitor → Zeek Logs (79 features)
   ```
   - Captures network-level features
   - Logs to `/logs/zeek-logs/`

3. **Correlation & Enrichment**
   ```
   Blocked Logs + Zeek Logs → Correlation Service → Correlated Dataset
   ```
   - Matches by `request_id`
   - Creates enriched records in `/logs/correlated/`

4. **Rule Generation & Approval**
   ```
   Correlated Data → Rule Generation → Admin Approval → Deployment
   ```

---

## Authentication

### Current Status
- **No authentication implemented** (development mode)
- All endpoints are open

### Production Recommendations

```typescript
// JWT-based authentication
interface AuthHeader {
  Authorization: "Bearer <jwt_token>"
}

// Token payload
interface JWTPayload {
  user_id: string;
  role: "admin" | "viewer" | "analyst";
  permissions: string[];
  exp: number;
}
```

### Recommended Implementation

```python
# Add to each service
from fastapi import Security, HTTPException
from fastapi.security import HTTPBearer

security = HTTPBearer()

async def verify_token(credentials = Security(security)):
    token = credentials.credentials
    # Validate JWT token
    # Check permissions
    return user_data
```

---

## Service Endpoints

## Admin API (Port 9006)

**Base URL:** `http://localhost:9006`

### Health Check

```http
GET /health
GET /
```

**Response:**
```json
{
  "status": "healthy",
  "service": "admin-api"
}
```

---

### Get Pending Rules

Retrieve all rules awaiting approval.

```http
GET /rules/pending
```

**Response:**
```json
{
  "count": 5,
  "rules": [
    {
      "request_id": "req_1721809_1767278842090000",
      "timestamp": "2026-01-01T14:30:42.090000",
      "anomaly_score": 0.90,
      "reasons": ["High path entropy (5.85)", "Long query string (22)"],
      "features": {
        "path_entropy": 5.85,
        "query_length": 22,
        "header_count": 15,
        "ua_length": 120,
        "body_length": 0,
        "is_tls": 1,
        "dst_port": 8443
      },
      "zeek_summary": {
        "flow_duration": 5.042,
        "total_packets": 9,
        "total_bytes": 1141,
        "flow_bytes_s": 226.29,
        "destination_port": 9002
      },
      "waf_type": "modsecurity",
      "rule_id": "900123",
      "rule_content": "SecRule REQUEST_URI...",
      "rule_file": "/logs/generated-rules/modsecurity/2026-01-01/req_xxx_900123.conf",
      "status": "pending_approval"
    }
  ]
}
```

---

### Get Approved Rules

```http
GET /rules/approved
```

**Response:**
```json
{
  "count": 12,
  "rules": [
    {
      "request_id": "req_1721809_1767278842090000",
      "timestamp": "2026-01-01T14:30:42.090000",
      "approval_time": "2026-01-01T15:00:00.000000",
      "anomaly_score": 0.90,
      "waf_type": "modsecurity",
      "rule_id": "900123",
      "deployed": true,
      "deployment_target": "production",
      "admin_notes": "Legitimate threat pattern"
    }
  ]
}
```

---

### Get Rule Details

```http
GET /rules/{request_id}
```

**Parameters:**
- `request_id` (path): Unique request identifier

**Response:**
```json
{
  "request_id": "req_1721809_1767278842090000",
  "timestamp": "2026-01-01T14:30:42.090000",
  "correlation_time": "2026-01-01T14:30:45.123000",
  "inline_detection": {
    "anomaly_score": 0.90,
    "reasons": ["High path entropy (5.85)"],
    "features": {
      "path_entropy": 5.85,
      "query_length": 22
    }
  },
  "zeek_features": {
    "ts": 1767278842.090,
    "uid": "CW2jiB1qVVuI6aWLA9",
    "destination_port": 9002,
    "flow_duration": 5.042,
    "total_fwd_packets": 5,
    "total_backward_packets": 4,
    "flow_bytes_s": 226.29,
    "... (79 features total)"
  },
  "rule_metadata": {
    "status": "pending_approval",
    "admin_approved": false,
    "rule_generated": true,
    "waf_type": "modsecurity",
    "rule_id": "900123",
    "rule_content": "SecRule REQUEST_URI...",
    "rule_file": "/logs/generated-rules/modsecurity/2026-01-01/req_xxx_900123.conf"
  }
}
```

---

### Approve/Reject Rule

```http
POST /rules/approve
Content-Type: application/json
```

**Request Body:**
```json
{
  "request_id": "req_1721809_1767278842090000",
  "approved": true,
  "admin_notes": "Legitimate threat pattern detected",
  "admin_id": "admin@example.com"
}
```

**Response:**
```json
{
  "request_id": "req_1721809_1767278842090000",
  "status": "approved",
  "message": "Rule approved successfully"
}
```

**Notes:**
- If `approved: true`, rule is copied to `/logs/approved-rules/`
- If `approved: false`, rule is moved to `/logs/rejected-rules/`
- Logs decision to `/logs/approval-logs/`

---

### Deploy Rule

```http
POST /rules/deploy
Content-Type: application/json
```

**Request Body:**
```json
{
  "request_id": "req_1721809_1767278842090000",
  "deployment_target": "production"
}
```

**Parameters:**
- `deployment_target`: One of `"production"`, `"staging"`, `"testing"`

**Response:**
```json
{
  "request_id": "req_1721809_1767278842090000",
  "status": "deployed",
  "deployment_target": "production",
  "message": "Rule deployed successfully"
}
```

**Error Response (403):**
```json
{
  "detail": "Rule must be approved before deployment"
}
```

---

### Get Statistics

```http
GET /statistics
```

**Response:**
```json
{
  "total_blocked": 245,
  "rules_generated": 89,
  "rules_pending": 12,
  "rules_approved": 65,
  "rules_rejected": 12,
  "rules_deployed": 52,
  "avg_anomaly_score": 0.78,
  "waf_types": {
    "modsecurity": 45,
    "nginx": 20,
    "cloudflare": 15,
    "aws_waf": 9
  }
}
```

**Use Cases:**
- Dashboard metrics
- Performance monitoring
- Capacity planning

---

### Get Blocked Requests

List all blocked requests captured for review.

```http
GET /requests/blocked
```

**Response:**
```json
{
  "count": 25,
  "requests": [
    {
      "request_id": "req_1721809_1767278842090000",
      "timestamp": "2026-01-01T14:30:42.090000",
      "anomaly_score": 0.90,
      "reasons": ["High path entropy (5.85)", "Long query string (22)"],
      "features": {
        "path_entropy": 5.85,
        "query_length": 22,
        "header_count": 15,
        "ua_length": 120,
        "body_length": 0,
        "is_tls": 1,
        "dst_port": 8443,
        "client_ip": "192.168.1.100"
      },
      "client_ip": "192.168.1.100",
      "status": "pending_review",
      "rule_generated": false,
      "admin_approved": false,
      "file_path": "/logs/blocked-requests/2026-01-01/req_1721809_1767278842090000.json",
      "classification": "critical",
      "isWarning": false
    }
  ]
}
```

**Classification Values:**
- `"critical"`: anomaly_score >= 0.9
- `"high"`: anomaly_score >= 0.7
- `"medium"`: anomaly_score >= 0.4
- `"low"`: anomaly_score < 0.4

---

### Get Allowed Requests

List all allowed requests captured for baselining.

```http
GET /requests/allowed
```

**Response:**
```json
{
  "count": 150,
  "requests": [
    {
      "request_id": "req_1721810_1767278900000000",
      "timestamp": "2026-01-01T14:35:00.000000",
      "anomaly_score": 0.35,
      "reasons": [],
      "features": {
        "path_entropy": 2.1,
        "query_length": 5,
        "header_count": 12,
        "ua_length": 100,
        "body_length": 0,
        "is_tls": 1,
        "dst_port": 8443,
        "client_ip": "192.168.1.50"
      },
      "client_ip": "192.168.1.50",
      "status": "allowed",
      "file_path": "/logs/allowed-requests/2026-01-01/req_1721810_1767278900000000.json",
      "classification": "low",
      "isWarning": true
    }
  ]
}
```

**Use Cases:**
- Baseline normal traffic patterns
- Model retraining data collection
- False positive analysis

---

### Get Correlated Requests

List all correlated requests (enriched with Zeek data).

```http
GET /requests/correlated
```

**Response:**
```json
{
  "count": 20,
  "requests": [
    {
      "request_id": "req_17218011_1767504675858000",
      "timestamp": "2026-01-04 05:31:17",
      "anomaly_score": null,
      "reasons": null,
      "features": {},
      "zeek_features": {
        "ts": 1767504675.962727,
        "uid": "CURfTXxbSIAsCJwxa",
        "id.orig_h": "172.18.0.10",
        "id.orig_p": 46122,
        "id.resp_h": "172.18.0.8",
        "id.resp_p": 9003,
        "request_id": "req_17218011_1767504675858000",
        "destination_port": 9003,
        "flow_duration": 6.2656848430633545,
        "total_fwd_packets": 6,
        "total_backward_packets": 4,
        "flow_bytes_s": 502.25954206490235,
        "... (79 features total)"
      },
      "zeek_summary": {
        "flow_duration": 6.2656848430633545,
        "total_packets": 10,
        "total_bytes": 3147,
        "flow_bytes_s": 502.25954206490235,
        "destination_port": 9003
      },
      "http_log": {
        "ts": 1767504675.962951,
        "uid": "CURfTXxbSIAsCJwxa",
        "trans_depth": 1,
        "method": "POST",
        "host": "anomaly-engine:9003",
        "uri": "/inline/inference",
        "version": "1.1",
        "user_agent": "PostmanRuntime/7.37.3",
        "request_body_len": 1840,
        "response_body_len": 248,
        "status_code": 200,
        "status_msg": "OK",
        "tags": [],
        "proxied": ["X-FORWARDED-FOR -> 172.18.0.1"],
        "orig_fuids": ["FTSm6fq3GArSeN5f"],
        "orig_mime_types": ["text/json"],
        "resp_fuids": ["FLR82q4Se0DTB1Fzab"],
        "resp_mime_types": ["text/json"]
      },
      "rule_metadata": {
        "status": "pending_generation",
        "admin_approved": false,
        "rule_generated": false,
        "waf_type": null,
        "rule_content": null
      },
      "file_path": "/logs/correlated/2026-01-04/req_17218011_1767504675858000_correlated.json"
    }
  ]
}
```

**Use Cases:**
- View enriched detection data
- Rule generation candidates
- Detailed traffic analysis with network-level features

---

### Get Async Detections (Reports)

Get DDoS and Port Scan detection logs from Zeek monitoring.

```http
GET /reports/async-detections?date=2026-01-04&limit=100
```

**Query Parameters:**
- `date` (optional): Filter by specific date (format: YYYY-MM-DD)
- `limit` (optional): Maximum number of results (default: 100)

**Response:**
```json
{
  "count": 87,
  "alerts": 0,
  "ddos_attacks": 0,
  "portscan_attacks": 0,
  "detections": [
    {
      "timestamp": "2026-01-04T01:04:31.510695",
      "request_id": "flow_C5cP2e2tpMKHM2sHK2",
      "uid": "C5cP2e2tpMKHM2sHK2",
      "source_ip": "unknown",
      "dest_ip": "unknown",
      "dest_port": 8080,
      "ddos_detection": {
        "prediction": "0",
        "confidence": 1.0,
        "probabilities": {
          "0": 1.0,
          "1": 0.0
        },
        "is_attack": false
      },
      "portscan_detection": {
        "prediction": "0",
        "confidence": 0.97,
        "probabilities": {
          "0": 0.97,
          "1": 0.03
        },
        "is_attack": false
      },
      "alert": false,
      "inference_type": "async"
    }
  ]
}
```

**Use Cases:**
- Security monitoring dashboard
- DDoS attack detection analysis
- Port scan activity tracking
- Network threat intelligence

---

### Get Training Datasets (Reports)

Get information about generated training datasets.

```http
GET /reports/datasets?date=2026-01-04
```

**Query Parameters:**
- `date` (optional): Filter by specific date (format: YYYY-MM-DD)

**Response:**
```json
{
  "count": 4,
  "total_size_bytes": 266880,
  "total_rows": 3053,
  "datasets": [
    {
      "filename": "http_requests_2026-01-04.csv",
      "date": "2026-01-04",
      "path": "/logs/datasets/http_requests_2026-01-04.csv",
      "size_bytes": 157,
      "row_count": 0,
      "created": "2026-01-04T01:03:49.245378"
    },
    {
      "filename": "http_requests_2026-01-03.csv",
      "date": "2026-01-03",
      "path": "/logs/datasets/http_requests_2026-01-03.csv",
      "size_bytes": 73374,
      "row_count": 1332,
      "created": "2026-01-04T08:27:58.122422"
    }
  ]
}
```

**Use Cases:**
- Training data management
- Dataset quality monitoring
- Model retraining preparation
- Data pipeline tracking

---

### Get Reports Summary

Get overall summary for reports dashboard.

```http
GET /reports/summary
```

**Response:**
```json
{
  "async_detections": {
    "total": 87,
    "alerts": 0,
    "ddos_attacks": 0,
    "portscan_attacks": 0
  },
  "datasets": {
    "count": 4
  },
  "requests": {
    "correlated": 20,
    "blocked": 102,
    "allowed": 254,
    "total": 356
  }
}
```

**Use Cases:**
- Executive dashboard
- System health monitoring
- Quick overview of all detection activities
- Performance metrics

---

## Rule Generation API (Port 9005)

**Base URL:** `http://localhost:9005`

### Health Check

```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "rule-generation-service"
}
```

---

### Generate Rule

Create a WAF-specific rule from correlated data.

```http
POST /generate-rule
Content-Type: application/json
```

**Request Body:**
```json
{
  "request_id": "req_1721809_1767278842090000",
  "waf_type": "modsecurity",
  "severity": "HIGH",
  "action": "block"
}
```

**Parameters:**
- `request_id` (required): Request to generate rule for
- `waf_type` (required): One of `"modsecurity"`, `"nginx"`, `"cloudflare"`, `"aws_waf"`, `"custom"`
- `severity` (optional, default: `"HIGH"`): `"CRITICAL"`, `"HIGH"`, `"MEDIUM"`, `"LOW"`
- `action` (optional, default: `"block"`): `"block"`, `"log"`, `"challenge"`

**Response:**
```json
{
  "request_id": "req_1721809_1767278842090000",
  "waf_type": "modsecurity",
  "rule_content": "SecRule REQUEST_URI \"@rx /abCDeFGhIjKlMnOpQrStUvWxYz1234567890/\" \\\n    \"id:900123,\\\n    phase:1,\\\n    t:none,\\\n    deny,\\\n    status:403,\\\n    severity:'HIGH',\\\n    msg:'Blocked: High path entropy pattern',\\\n    logdata:'Anomaly Score: 0.90',\\\n    tag:'attack-type/suspicious-pattern'\"",
  "rule_id": "900123",
  "file_path": "/logs/generated-rules/modsecurity/2026-01-01/req_1721809_1767278842090000_900123.conf",
  "status": "pending_approval"
}
```

**Error Response (404):**
```json
{
  "detail": "No correlated data found for req_1721809_1767278842090000"
}
```

---

### Get Pending Rules

```http
GET /rules/pending
```

**Response:**
```json
{
  "count": 12,
  "rules": [
    {
      "request_id": "req_1721809_1767278842090000",
      "timestamp": "2026-01-01T14:30:42.090000",
      "anomaly_score": 0.90,
      "reasons": ["High path entropy (5.85)"],
      "waf_type": "modsecurity",
      "rule_id": "900123",
      "status": "pending_approval"
    }
  ]
}
```

---

### Get Supported WAFs

```http
GET /supported-wafs
```

**Response:**
```json
{
  "supported_wafs": [
    "modsecurity",
    "nginx",
    "cloudflare",
    "aws_waf",
    "custom"
  ],
  "adapters": {
    "modsecurity": {
      "name": "ModSecurity WAF Adapter",
      "description": "Generates SecRule format for ModSecurity/CRS",
      "formats": ["SecRule", "SecAction"]
    },
    "nginx": {
      "name": "NGINX WAF Adapter",
      "description": "Generates location blocks and map directives",
      "formats": ["location", "map", "if"]
    },
    "cloudflare": {
      "name": "Cloudflare WAF Adapter",
      "description": "Generates JSON rules for Cloudflare Firewall",
      "formats": ["firewall_rules"]
    },
    "aws_waf": {
      "name": "AWS WAF Adapter",
      "description": "Generates JSON rules for AWS WAF",
      "formats": ["WebACL", "RuleGroup"]
    },
    "custom": {
      "name": "Custom WAF Adapter",
      "description": "Template-based adapter for custom WAF formats",
      "formats": ["template"]
    }
  }
}
```

---

## ML Inference API (Port 9010)

**Base URL:** `http://localhost:9010`

### Health Check

```http
GET /
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "Kawach ML Inference API",
  "available_models": ["csic_rf_model"],
  "total_models": 1
}
```

---

### List Models

```http
GET /models
```

**Response:**
```json
{
  "models": ["csic_rf_model", "custom_model_v2"],
  "total": 2
}
```

---

### Load Model

```http
POST /models/{model_name}/load
```

**Response:**
```json
{
  "status": "success",
  "message": "Model 'csic_rf_model' loaded successfully",
  "model_name": "csic_rf_model"
}
```

---

### Unload Model

```http
DELETE /models/{model_name}/unload
```

**Response:**
```json
{
  "status": "success",
  "message": "Model 'csic_rf_model' unloaded successfully",
  "model_name": "csic_rf_model"
}
```

---

### Get Model Info

```http
GET /models/{model_name}/info
```

**Response:**
```json
{
  "model_name": "csic_rf_model",
  "loaded": true,
  "features": ["method", "url", "normalizedURL", "payload", "headers"],
  "feature_count": 5,
  "model_type": "RandomForestClassifier",
  "target_classes": ["normal", "anomalous"]
}
```

---

### Single Prediction

```http
POST /predict/{model_name}
Content-Type: application/json
```

**Request Body:**
```json
{
  "data": {
    "method": "GET",
    "url": "/admin",
    "normalizedURL": "/admin",
    "payload": "",
    "headers": "User-Agent: Mozilla/5.0"
  }
}
```

**Response:**
```json
{
  "prediction": "anomalous",
  "prediction_encoded": 1,
  "probabilities": {
    "normal": 0.15,
    "anomalous": 0.85
  },
  "confidence": 0.85
}
```

---

### Batch Prediction

```http
POST /predict/{model_name}/batch
Content-Type: application/json
```

**Request Body:**
```json
{
  "data": [
    {
      "method": "GET",
      "url": "/admin",
      "normalizedURL": "/admin",
      "payload": "",
      "headers": "User-Agent: Mozilla/5.0"
    },
    {
      "method": "POST",
      "url": "/login",
      "normalizedURL": "/login",
      "payload": "username=admin&password=123",
      "headers": "Content-Type: application/x-www-form-urlencoded"
    }
  ]
}
```

**Response:**
```json
{
  "predictions": [
    {
      "prediction": "anomalous",
      "prediction_encoded": 1,
      "probabilities": {
        "normal": 0.15,
        "anomalous": 0.85
      },
      "confidence": 0.85
    },
    {
      "prediction": "normal",
      "prediction_encoded": 0,
      "probabilities": {
        "normal": 0.92,
        "anomalous": 0.08
      },
      "confidence": 0.92
    }
  ],
  "total": 2,
  "success": 2,
  "failed": 0
}
```

---

### CSIC Model Single Prediction

Dedicated endpoint for CSIC Random Forest model predictions.

```http
POST /predict/csic
Content-Type: application/json
```

**Request Body:**
```json
{
  "data": {
    "method": "GET",
    "url": "/admin",
    "normalizedURL": "/admin",
    "payload": "",
    "headers": "User-Agent: Mozilla/5.0"
  }
}
```

**Response:**
```json
{
  "prediction": "anomalous",
  "prediction_encoded": 1,
  "probabilities": {
    "normal": 0.15,
    "anomalous": 0.85
  },
  "confidence": 0.85
}
```

---

### CSIC Model Batch Prediction

```http
POST /predict/csic/batch
Content-Type: application/json
```

**Request Body:**
```json
{
  "data": [
    {
      "method": "GET",
      "url": "/admin",
      "normalizedURL": "/admin",
      "payload": "",
      "headers": "User-Agent: Mozilla/5.0"
    }
  ]
}
```

**Response:**
```json
{
  "predictions": [
    {
      "prediction": "anomalous",
      "prediction_encoded": 1,
      "probabilities": {
        "normal": 0.15,
        "anomalous": 0.85
      },
      "confidence": 0.85
    }
  ],
  "total": 1,
  "success": 1,
  "failed": 0
}
```

---

## Async Inference API (Port 9008)

**Base URL:** `http://localhost:9008`

This service provides asynchronous DDoS and PortScan detection by analyzing Zeek flow features.

### Health Check

```http
GET /
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "async-inference",
  "models_loaded": ["ddos", "portscan"],
  "total_detections": 150
}
```

---

### Get Recent Detections

Retrieve recent async detection results.

```http
GET /detections/recent?limit=10
```

**Query Parameters:**
- `limit` (optional, default: 10): Number of recent detections to return

**Response:**
```json
{
  "detections": [
    {
      "timestamp": "2026-01-03T10:30:00.000000",
      "request_id": "flow_CW2jiB1qVVuI6aWLA9",
      "uid": "CW2jiB1qVVuI6aWLA9",
      "source_ip": "192.168.1.100",
      "dest_ip": "10.0.0.1",
      "dest_port": 8443,
      "ddos_detection": {
        "prediction": "benign",
        "confidence": 0.95,
        "probabilities": {
          "benign": 0.95,
          "ddos": 0.05
        },
        "is_attack": false
      },
      "portscan_detection": {
        "prediction": "benign",
        "confidence": 0.88,
        "probabilities": {
          "benign": 0.88,
          "portscan": 0.12
        },
        "is_attack": false
      },
      "alert": false,
      "inference_type": "async"
    }
  ],
  "total": 150
}
```

---

### Get Alerts

Retrieve only attack detections (alerts).

```http
GET /detections/alerts
```

**Response:**
```json
{
  "alerts": [
    {
      "timestamp": "2026-01-03T09:15:00.000000",
      "request_id": "flow_ABC123",
      "uid": "ABC123",
      "source_ip": "10.20.30.40",
      "dest_ip": "10.0.0.1",
      "dest_port": 80,
      "ddos_detection": {
        "prediction": "ddos",
        "confidence": 0.92,
        "probabilities": {
          "benign": 0.08,
          "ddos": 0.92
        },
        "is_attack": true
      },
      "portscan_detection": {
        "prediction": "benign",
        "confidence": 0.75,
        "probabilities": {
          "benign": 0.75,
          "portscan": 0.25
        },
        "is_attack": false
      },
      "alert": true,
      "inference_type": "async"
    }
  ],
  "total_alerts": 5
}
```

---

### Manual Inference

Trigger inference manually with provided Zeek flow features (for testing).

```http
POST /inference/manual
Content-Type: application/json
```

**Request Body:**
```json
{
  "features": {
    "destination_port": 80,
    "flow_duration": 5.042,
    "total_fwd_packets": 100,
    "total_backward_packets": 50,
    "total_length_of_fwd_packets": 50000,
    "total_length_of_bwd_packets": 25000,
    "flow_bytes_s": 15000.5,
    "flow_packets_s": 30.0,
    "syn_flag_count": 50,
    "ack_flag_count": 100
  }
}
```

**Response:**
```json
{
  "ddos_detection": {
    "prediction": "ddos",
    "confidence": 0.89,
    "probabilities": {
      "benign": 0.11,
      "ddos": 0.89
    },
    "is_attack": true
  },
  "portscan_detection": {
    "prediction": "benign",
    "confidence": 0.72,
    "probabilities": {
      "benign": 0.72,
      "portscan": 0.28
    },
    "is_attack": false
  },
  "alert": true
}
```

---

## Dataset Generator API (Port 9007)

**Base URL:** `http://localhost:9007`

This service generates ML training datasets from HTTP request logs in real-time, creating CSIC-like dataset format.

### Health Check

```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "dataset-generator",
  "datasets_count": 3,
  "processed_requests": 1250
}
```

---

### Log Raw Request

Log a raw HTTP request for dataset generation.

```http
POST /log-request
Content-Type: application/json
```

**Request Body:**
```json
{
  "request_id": "req_1721809_1767278842090000",
  "timestamp": "2026-01-03T10:30:00.000000",
  "method": "GET",
  "uri": "/admin/dashboard",
  "body": "",
  "body_length": 0,
  "headers": {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    "Accept": "text/html,application/xhtml+xml",
    "Accept-Encoding": "gzip, deflate",
    "Host": "example.com",
    "Connection": "keep-alive"
  }
}
```

**Response:**
```json
{
  "status": "logged",
  "request_id": "req_1721809_1767278842090000"
}
```

---

### Update Classification

Update the classification for a request after the decision is made.

```http
POST /update-classification
Content-Type: application/json
```

**Request Body:**
```json
{
  "request_id": "req_1721809_1767278842090000",
  "classification": "anomalous"
}
```

**Parameters:**
- `classification`: Either `"normal"` or `"anomalous"`

**Response:**
```json
{
  "status": "updated",
  "request_id": "req_1721809_1767278842090000"
}
```

**Error Response (404):**
```json
{
  "detail": "Request not found"
}
```

---

### List Datasets

List all available generated datasets.

```http
GET /datasets
```

**Response:**
```json
{
  "datasets": [
    {
      "name": "http_requests_2026-01-03.csv",
      "date": "2026-01-03",
      "rows": 450,
      "path": "/logs/datasets/http_requests_2026-01-03.csv"
    },
    {
      "name": "http_requests_2026-01-02.csv",
      "date": "2026-01-02",
      "rows": 1200,
      "path": "/logs/datasets/http_requests_2026-01-02.csv"
    }
  ]
}
```

---

### Get Dataset Entries

Get dataset entries for a specific date with pagination.

```http
GET /datasets/{date}?limit=100&offset=0
```

**Path Parameters:**
- `date`: Date in `YYYY-MM-DD` format

**Query Parameters:**
- `limit` (optional, default: 100): Maximum number of entries to return
- `offset` (optional, default: 0): Offset for pagination

**Response:**
```json
{
  "date": "2026-01-03",
  "offset": 0,
  "limit": 100,
  "count": 100,
  "data": [
    {
      "Method": "GET",
      "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
      "Pragma": "",
      "Cache-Control": "no-cache",
      "Accept": "text/html,application/xhtml+xml",
      "Accept-encoding": "gzip, deflate",
      "Accept-charset": "",
      "language": "en-US,en;q=0.9",
      "host": "example.com",
      "cookie": "",
      "content-type": "",
      "connection": "keep-alive",
      "length": "0",
      "content": "",
      "classification": "normal",
      "URL": "/api/users"
    }
  ]
}
```

**Error Response (404):**
```json
{
  "detail": "Dataset for 2026-01-03 not found"
}
```

---

## Model Retrain API (Port 9011)

**Base URL:** `http://localhost:9011`

This service provides APIs to retrain ML models on collected datasets, with support for background training jobs, model backups, and training logs.

### Feature Toggle

Retraining is **disabled by default** to prevent accidental model overwrites. Control via environment variable:

| Environment Variable | Default | Description |
|---------------------|---------|-------------|
| `RETRAINING_ENABLED` | `false` | Set to `true` to enable retraining endpoints |

When disabled, training endpoints (`POST /retrain/csic`, `POST /retrain/csic/sync`) return:

```json
HTTP 403 Forbidden
{
  "detail": "Retraining is currently disabled. Set RETRAINING_ENABLED=true to enable."
}
```

**Docker Compose Configuration:**
```yaml
model-retrain-api:
  environment:
    - RETRAINING_ENABLED=false  # Set to 'true' to enable model retraining
```

---

### Health Check

```http
GET /
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "model-retrain-api",
  "retraining_enabled": false,
  "available_datasets": 3,
  "available_models": ["csic_rf_model", "ddos_rf_model"],
  "active_jobs": 0
}
```

---

### List Available Datasets

List datasets available for training.

```http
GET /datasets
```

**Response:**
```json
{
  "datasets": [
    {
      "name": "http_requests_2026-01-03.csv",
      "date": "2026-01-03",
      "rows": 450,
      "path": "/logs/datasets/http_requests_2026-01-03.csv",
      "classification_counts": {
        "normal": 380,
        "anomalous": 50,
        "pending": 20
      }
    }
  ],
  "total_datasets": 3,
  "total_samples": 1650
}
```

---

### List Available Models

List trained models.

```http
GET /models
```

**Response:**
```json
{
  "models": [
    {
      "name": "csic_rf_model",
      "file": "csic_rf_model.joblib",
      "size_bytes": 1245678,
      "modified_at": "2026-01-03T10:30:00.000000",
      "metadata": {
        "features": ["Method", "User-Agent", "URL", "..."],
        "has_encoders": true,
        "has_target_encoder": true
      }
    }
  ]
}
```

---

### Retrain CSIC Model (Async)

Start a background training job for the CSIC model.

```http
POST /retrain/csic
Content-Type: application/json
```

**Request Body:**
```json
{
  "model_name": "csic_rf_model",
  "dataset_dates": ["2026-01-01", "2026-01-02", "2026-01-03"],
  "test_size": 0.2,
  "n_estimators": 100,
  "random_state": 42,
  "min_samples": 100
}
```

**Parameters:**
- `model_name` (optional, default: `"csic_rf_model"`): Name of the model to train
- `dataset_dates` (optional): List of dates to use. If null, uses all available datasets
- `test_size` (optional, default: 0.2): Fraction of data for testing
- `n_estimators` (optional, default: 100): Number of trees in RandomForest
- `random_state` (optional, default: 42): Random seed for reproducibility
- `min_samples` (optional, default: 100): Minimum samples required to train

**Response:**
```json
{
  "job_id": "csic_20260103_103000",
  "status": "pending",
  "message": "Training job started. Use /retrain/status/{job_id} to check progress."
}
```

---

### Retrain CSIC Model (Sync)

Train synchronously (blocking) - use for smaller datasets.

```http
POST /retrain/csic/sync
Content-Type: application/json
```

**Request Body:** Same as async endpoint.

**Response:**
```json
{
  "job_id": "csic_sync_20260103_103000",
  "status": "completed",
  "model_name": "csic_rf_model",
  "started_at": "2026-01-03T10:30:00.000000",
  "completed_at": "2026-01-03T10:30:45.000000",
  "duration_seconds": 45.0,
  "samples_used": 1500,
  "accuracy": 0.9523,
  "metrics": {
    "classification_report": {
      "normal": {"precision": 0.96, "recall": 0.97, "f1-score": 0.965},
      "anomalous": {"precision": 0.93, "recall": 0.91, "f1-score": 0.92}
    },
    "confusion_matrix": [[285, 10], [15, 90]]
  }
}
```

**Error Response:**
```json
{
  "job_id": "csic_sync_20260103_103000",
  "status": "failed",
  "error": "Insufficient samples: 50 < 100 required"
}
```

---

### Get Training Job Status

Check the status of a background training job.

```http
GET /retrain/status/{job_id}
```

**Response:**
```json
{
  "job_id": "csic_20260103_103000",
  "model_name": "csic_rf_model",
  "status": "completed",
  "started_at": "2026-01-03T10:30:00.000000",
  "completed_at": "2026-01-03T10:30:45.000000",
  "samples_used": 1500,
  "accuracy": 0.9523,
  "error": null,
  "metrics": {
    "classification_report": {...},
    "confusion_matrix": [[285, 10], [15, 90]]
  }
}
```

**Status Values:**
- `pending`: Job queued but not started
- `running`: Training in progress
- `completed`: Successfully finished
- `failed`: Error occurred

---

### List All Training Jobs

List all training jobs (current session).

```http
GET /retrain/jobs
```

**Response:**
```json
{
  "jobs": [
    {
      "job_id": "csic_20260103_103000",
      "model_name": "csic_rf_model",
      "status": "completed",
      "accuracy": 0.9523
    }
  ],
  "total": 1
}
```

---

### List Model Backups

List backups of previous models.

```http
GET /backups
```

**Response:**
```json
{
  "backups": [
    {
      "name": "csic_rf_model_20260103_093000",
      "file": "csic_rf_model_20260103_093000.joblib",
      "size_bytes": 1200000,
      "created_at": "2026-01-03T09:30:00.000000"
    }
  ]
}
```

---

### Restore Model from Backup

Restore a previous model version.

```http
POST /restore/{backup_name}
```

**Response:**
```json
{
  "status": "restored",
  "backup_name": "csic_rf_model_20260103_093000",
  "model_name": "csic_rf_model",
  "message": "Successfully restored csic_rf_model from backup"
}
```

---

### List Training Logs

List historical training logs.

```http
GET /training-logs
```

**Response:**
```json
{
  "logs": [
    {
      "job_id": "csic_20260103_103000",
      "model_name": "csic_rf_model",
      "completed_at": "2026-01-03T10:30:45.000000",
      "accuracy": 0.9523,
      "samples_used": 1500
    }
  ]
}
```

---

### Get Training Log Details

Get detailed log for a specific training job.

```http
GET /training-logs/{job_id}
```

**Response:**
```json
{
  "job_id": "csic_20260103_103000",
  "model_name": "csic_rf_model",
  "started_at": "2026-01-03T10:30:00.000000",
  "completed_at": "2026-01-03T10:30:45.000000",
  "samples_used": 1500,
  "accuracy": 0.9523,
  "classification_report": {
    "normal": {"precision": 0.96, "recall": 0.97, "f1-score": 0.965, "support": 295},
    "anomalous": {"precision": 0.93, "recall": 0.91, "f1-score": 0.92, "support": 105},
    "accuracy": 0.9523,
    "macro avg": {"precision": 0.945, "recall": 0.94, "f1-score": 0.9425, "support": 400},
    "weighted avg": {"precision": 0.952, "recall": 0.9523, "f1-score": 0.9521, "support": 400}
  },
  "confusion_matrix": [[285, 10], [15, 90]],
  "parameters": {
    "n_estimators": 100,
    "test_size": 0.2,
    "random_state": 42
  }
}
```

---

## Decision API (Internal Port 9004)

**Note:** Typically not exposed externally; used by inline pipeline.

### Health Check

```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "decision-api"
}
```

---

### Make Decision

```http
POST /decide
Content-Type: application/json
```

**Request Body:**
```json
{
  "request_id": "req_1721809_1767278842090000",
  "anomaly_score": 0.90,
  "reasons": ["High path entropy (5.85)"],
  "features": {
    "path_entropy": 5.85,
    "query_length": 22
  }
}
```

**Response (Allow):**
```json
{
  "decision": "ALLOW",
  "request_id": "req_1721809_1767278842090000",
  "score": 0.50
}
```

**Response (Block):**
```
HTTP 403 Forbidden
```

**Side Effects:**
- If score ≥ 0.7: Returns 403, logs to `/logs/blocked-requests/{date}/{request_id}.json`
- If score < 0.7: Returns 200 JSON, logs to `/logs/allowed-requests/{date}/{request_id}.json`

---

## Anomaly Engine (Internal Port 9003)

**Base URL:** `http://localhost:9003`

**Note:** This service handles both rule-based anomaly scoring and real-time ML model inference.

### Health Check

```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "anomaly-engine",
  "ml_models": ["csic_rf_model", "phishing_rf_model"]
}
```

---

### Inline Model Inference

Real-time inline model inference for phishing or CSIC detection. This is the primary endpoint for ML-based threat detection in the inline pipeline.

```http
POST /inline/inference
Content-Type: application/json
```

**Request Body:**
```json
{
  "request_id": "req_1721809_1767278842090000",
  "model_name": "csic_rf_model",
  "features": {
    "method": "GET",
    "url": "/admin/../../../etc/passwd",
    "normalizedURL": "/etc/passwd",
    "payload": "",
    "headers": "User-Agent: Mozilla/5.0"
  }
}
```

**Parameters:**
- `request_id` (required): Unique request identifier
- `model_name` (required): Either `"csic_rf_model"` or `"phishing_rf_model"`
- `features` (required): Feature data matching the model's expected input format

**Response:**
```json
{
  "request_id": "req_1721809_1767278842090000",
  "model_name": "csic_rf_model",
  "prediction": "1",
  "confidence": 0.92,
  "probabilities": {
    "0": 0.08,
    "1": 0.92
  },
  "malicious": true,
  "decision": "BLOCK"
}
```

**Response Fields:**
- `prediction`: The model's predicted class (e.g., "0" for normal, "1" for anomalous)
- `confidence`: Confidence score of the prediction (0.0 to 1.0)
- `probabilities`: Class probability distribution
- `malicious`: Boolean indicating if the request is considered malicious
- `decision`: Either `"ALLOW"` or `"BLOCK"`

**Decision Logic:**
- For `csic_rf_model`: Requires confidence > 0.98 to block (high threshold due to model limitations)
- For `phishing_rf_model`: Requires confidence > 0.70 to block
- Only blocks if both `malicious=true` AND confidence exceeds threshold

**Error Response (400):**
```json
{
  "detail": "Unsupported model: invalid_model. Use 'phishing_rf_model' or 'csic_rf_model'"
}
```

**Error Response (503):**
```json
{
  "detail": "ML Inference Engine not initialized"
}
```

---

### Analyze Request (Rule-based)

Rule-based anomaly scoring using entropy and heuristics.

```http
POST /analyze
Content-Type: application/json
```

**Request Body:**
```json
{
  "request_id": "req_1721809_1767278842090000",
  "feature_view": "http_v1",
  "features": {
    "path_entropy": 5.85,
    "query_length": 22,
    "header_count": 15,
    "ua_length": 120,
    "body_length": 0,
    "is_tls": 1,
    "dst_port": 8443
  }
}
```

**Response (Allow):**
```json
{
  "decision": "ALLOW",
  "request_id": "req_1721809_1767278842090000",
  "score": 0.50
}
```

**Response (Block):**
```
HTTP 403 Forbidden
```

**Scoring Rules:**
- Path entropy > 3: +0.6 to score
- Query length > 10: +0.3 to score
- Score >= 0.7 results in block (403)

---

## Feature Extractor (Internal Port 9002)

**Base URL:** `http://localhost:9002`

**Note:** This service extracts features from HTTP requests for ML analysis. It's the first service in the inline detection pipeline.

### Health Check

```http
GET /health
```

**Response:**
```json
{
  "status": "healthy",
  "service": "feature-extractor"
}
```

---

### Extract Features

Extract features from an HTTP request and forward to the anomaly engine for analysis.

```http
GET /extract
POST /extract
```

**Request Header (`X-RRSI`):**

The request metadata is passed via the `X-RRSI` header as JSON:

```json
{
  "version": "1.0",
  "request_id": "req_1721809_1767278842090000",
  "method": "GET",
  "raw_uri": "/path?query=value",
  "raw_uri_length": 18,
  "query_length": 11,
  "header_count": 15,
  "headers_raw_length": 450,
  "user_agent_length": 120,
  "body_length": 0,
  "transport": {
    "is_tls": true,
    "dst_port": 8443
  }
}
```

**Response (Allow):**
```json
{
  "decision": "allow",
  "request_id": "req_1721809_1767278842090000",
  "score": 0.50
}
```

**Response (Block):**
```
HTTP 403 Forbidden
```

**Response (Error/Fail-open):**
```json
{
  "decision": "allow",
  "reason": "ml_timeout",
  "error": "Connection timeout"
}
```

**Extracted Features:**
- `path_entropy`: Shannon entropy of the URI path (detects obfuscation)
- `query_length`: Length of query string
- `header_count`: Number of HTTP headers
- `ua_length`: User-Agent header length
- `body_length`: Request body length
- `is_tls`: Whether connection uses TLS (0 or 1)
- `dst_port`: Destination port
- `client_ip`: Client IP address

**Fail-open Behavior:**
If the ML pipeline fails (timeout, error), the request is allowed to prevent service disruption.

---

## Data Models

### BlockedRequest

```typescript
interface BlockedRequest {
  request_id: string;
  timestamp: string; // ISO 8601
  anomaly_score: number;
  reasons: string[];
  features: {
    path_entropy: number;
    query_length: number;
    header_count: number;
    ua_length: number;
    body_length: number;
    is_tls: number; // 0 or 1
    dst_port: number;
  };
  status: "pending_review" | "pending_generation" | "pending_approval";
  rule_generated: boolean;
  admin_approved: boolean;
}
```

### CorrelatedData

```typescript
interface CorrelatedData {
  request_id: string;
  timestamp: string;
  correlation_time: string;
  inline_detection: {
    anomaly_score: number;
    reasons: string[];
    features: Record<string, any>;
  };
  zeek_features: {
    ts: number;
    uid: string;
    destination_port: number;
    flow_duration: number;
    total_fwd_packets: number;
    total_backward_packets: number;
    flow_bytes_s: number;
    // ... 79 features total
  };
  rule_metadata: {
    status: string;
    admin_approved: boolean;
    rule_generated: boolean;
    waf_type?: string;
    rule_id?: string;
    rule_content?: string;
    rule_file?: string;
    approved_rule_file?: string;
    generation_time?: string;
    approval_time?: string;
    admin_id?: string;
    admin_notes?: string;
    deployed?: boolean;
    deployment_target?: string;
    deployment_time?: string;
  };
}
```

### RuleMetadata

```typescript
interface RuleMetadata {
  request_id: string;
  waf_type: "modsecurity" | "nginx" | "cloudflare" | "aws_waf" | "custom";
  rule_id: string;
  rule_content: string;
  rule_file: string;
  severity: "CRITICAL" | "HIGH" | "MEDIUM" | "LOW";
  action: "block" | "log" | "challenge";
  status: "pending_approval" | "approved" | "rejected" | "deployed";
  generation_time: string;
  approval_time?: string;
  deployment_time?: string;
  admin_id?: string;
  admin_notes?: string;
}
```

### ModelPrediction

```typescript
interface ModelPrediction {
  prediction: string; // "normal" | "anomalous"
  prediction_encoded: number; // 0 or 1
  probabilities: {
    normal: number;
    anomalous: number;
  };
  confidence: number;
}
```

### InlineInferenceRequest

```typescript
interface InlineInferenceRequest {
  request_id: string;
  model_name: "csic_rf_model" | "phishing_rf_model";
  features: Record<string, any>;
}
```

### InlineInferenceResponse

```typescript
interface InlineInferenceResponse {
  request_id: string;
  model_name: string;
  prediction: string;
  confidence: number;
  probabilities: Record<string, number>;
  malicious: boolean;
  decision: "ALLOW" | "BLOCK";
}
```

### AsyncDetection

```typescript
interface AsyncDetection {
  timestamp: string; // ISO 8601
  request_id: string;
  uid: string;
  source_ip: string;
  dest_ip: string;
  dest_port: number;
  ddos_detection: {
    prediction: string;
    confidence: number;
    probabilities: Record<string, number>;
    is_attack: boolean;
  };
  portscan_detection: {
    prediction: string;
    confidence: number;
    probabilities: Record<string, number>;
    is_attack: boolean;
  };
  alert: boolean;
  inference_type: "async";
}
```

### DatasetEntry

```typescript
interface DatasetEntry {
  Method: string;
  "User-Agent": string;
  Pragma: string;
  "Cache-Control": string;
  Accept: string;
  "Accept-encoding": string;
  "Accept-charset": string;
  language: string;
  host: string;
  cookie: string;
  "content-type": string;
  connection: string;
  length: string;
  content: string;
  classification: "normal" | "anomalous" | "pending";
  URL: string;
}
```

### AllowedRequest

```typescript
interface AllowedRequest {
  request_id: string;
  timestamp: string; // ISO 8601
  anomaly_score: number;
  reasons: string[];
  features: Record<string, any>;
  client_ip: string;
  status: "allowed";
  file_path: string;
  classification: "low" | "medium" | "high" | "critical";
  isWarning: boolean;
}
```

---

## Integration Patterns

### Pattern 1: Real-time Monitoring

**Polling-based approach:**

```typescript
// Master backend periodically fetches statistics
async function monitorSystem() {
  setInterval(async () => {
    const stats = await fetch('http://admin-api:9006/statistics').then(r => r.json());
    const pending = await fetch('http://admin-api:9006/rules/pending').then(r => r.json());
    
    // Update dashboard
    updateDashboard({ stats, pending });
    
    // Alert on thresholds
    if (pending.count > 50) {
      sendAlert('High number of pending rules');
    }
  }, 30000); // Every 30 seconds
}
```

### Pattern 2: Event-driven Architecture

**File system watcher approach:**

```typescript
import chokidar from 'chokidar';

// Watch for new blocked requests
const watcher = chokidar.watch('/logs/blocked-requests/**/*.json');

watcher.on('add', async (path) => {
  const data = await fs.readFile(path, 'utf8');
  const blocked = JSON.parse(data);
  
  // Process immediately
  await processBlockedRequest(blocked);
  
  // Notify frontend via WebSocket
  websocket.emit('new-blocked-request', blocked);
});
```

### Pattern 3: Batch Processing

**Process rules in batches:**

```typescript
async function processPendingRules() {
  const { rules } = await fetch('http://admin-api:9006/rules/pending').then(r => r.json());
  
  // Auto-approve low-risk rules
  const autoApprovable = rules.filter(r => r.anomaly_score < 0.75);
  
  for (const rule of autoApprovable) {
    await fetch('http://admin-api:9006/rules/approve', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        request_id: rule.request_id,
        approved: true,
        admin_notes: 'Auto-approved: low risk',
        admin_id: 'system'
      })
    });
  }
  
  return autoApprovable.length;
}
```

### Pattern 4: ML Model Management

**Dynamic model loading:**

```typescript
async function switchModel(newModelName: string) {
  // List available models
  const { models } = await fetch('http://ml-api:9010/models').then(r => r.json());
  
  if (!models.includes(newModelName)) {
    throw new Error('Model not found');
  }
  
  // Load new model
  await fetch(`http://ml-api:9010/models/${newModelName}/load`, {
    method: 'POST'
  });
  
  // Update configuration to use new model
  await updateConfig({ activeModel: newModelName });
}
```

### Pattern 5: Correlation Data Access

**Fetch enriched datasets for retraining:**

```typescript
import fs from 'fs/promises';
import path from 'path';

async function collectTrainingData(startDate: string, endDate: string) {
  const correlatedDir = '/logs/correlated';
  const trainingData = [];
  
  // Iterate through date directories
  const dates = await fs.readdir(correlatedDir);
  
  for (const date of dates) {
    if (date >= startDate && date <= endDate) {
      const files = await fs.readdir(path.join(correlatedDir, date));
      
      for (const file of files) {
        const data = await fs.readFile(path.join(correlatedDir, date, file), 'utf8');
        const correlated = JSON.parse(data);
        
        // Extract features for training
        trainingData.push({
          features: {
            ...correlated.inline_detection.features,
            ...extractZeekFeatures(correlated.zeek_features)
          },
          label: 1 // All blocked = anomaly
        });
      }
    }
  }
  
  return trainingData;
}
```

### Pattern 6: Async DDoS/PortScan Monitoring

**Monitor async detections for alerts:**

```typescript
async function monitorAsyncAlerts() {
  setInterval(async () => {
    const { alerts, total_alerts } = await fetch('http://async-inference:9008/detections/alerts')
      .then(r => r.json());
    
    // Check for new attacks
    for (const alert of alerts) {
      if (alert.ddos_detection.is_attack) {
        await sendAlert('DDoS Attack Detected', {
          source_ip: alert.source_ip,
          confidence: alert.ddos_detection.confidence,
          timestamp: alert.timestamp
        });
      }
      
      if (alert.portscan_detection.is_attack) {
        await sendAlert('Port Scan Detected', {
          source_ip: alert.source_ip,
          dest_port: alert.dest_port,
          confidence: alert.portscan_detection.confidence
        });
      }
    }
  }, 5000); // Every 5 seconds
}
```

### Pattern 7: Dataset Collection for Model Retraining

**Collect and export datasets for ML training:**

```typescript
async function exportTrainingDataset(targetDate: string) {
  // Get dataset for specific date
  const { data } = await fetch(`http://dataset-generator:9007/datasets/${targetDate}`)
    .then(r => r.json());
  
  // Separate by classification
  const normal = data.filter(row => row.classification === 'normal');
  const anomalous = data.filter(row => row.classification === 'anomalous');
  
  console.log(`Dataset for ${targetDate}:`);
  console.log(`  Normal samples: ${normal.length}`);
  console.log(`  Anomalous samples: ${anomalous.length}`);
  
  return { normal, anomalous };
}
```

### Pattern 8: Combined Request Monitoring

**Monitor both blocked and allowed requests:**

```typescript
async function getRequestStatistics() {
  const [blocked, allowed] = await Promise.all([
    fetch('http://admin-api:9006/requests/blocked').then(r => r.json()),
    fetch('http://admin-api:9006/requests/allowed').then(r => r.json())
  ]);
  
  // Calculate block rate
  const total = blocked.count + allowed.count;
  const blockRate = total > 0 ? (blocked.count / total * 100).toFixed(2) : 0;
  
  // Group by classification
  const byClassification = {
    critical: blocked.requests.filter(r => r.classification === 'critical').length,
    high: blocked.requests.filter(r => r.classification === 'high').length,
    medium: blocked.requests.filter(r => r.classification === 'medium').length,
    low: blocked.requests.filter(r => r.classification === 'low').length
  };
  
  return {
    total_requests: total,
    blocked: blocked.count,
    allowed: allowed.count,
    block_rate: `${blockRate}%`,
    classification_breakdown: byClassification
  };
}
```

---

## Workflows

### Workflow 1: Complete Rule Lifecycle

```typescript
async function ruleLifecycle(requestId: string) {
  // 1. Generate rule
  const generated = await fetch('http://rule-gen:9005/generate-rule', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      request_id: requestId,
      waf_type: 'modsecurity',
      severity: 'HIGH',
      action: 'block'
    })
  }).then(r => r.json());
  
  console.log('Rule generated:', generated.rule_id);
  
  // 2. Admin review (simulated - normally from UI)
  await delay(5000); // Wait for admin review
  
  // 3. Approve rule
  const approved = await fetch('http://admin-api:9006/rules/approve', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      request_id: requestId,
      approved: true,
      admin_notes: 'Verified threat pattern',
      admin_id: 'admin@example.com'
    })
  }).then(r => r.json());
  
  console.log('Rule approved:', approved.status);
  
  // 4. Deploy rule
  const deployed = await fetch('http://admin-api:9006/rules/deploy', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      request_id: requestId,
      deployment_target: 'production'
    })
  }).then(r => r.json());
  
  console.log('Rule deployed:', deployed.status);
  
  // 5. Verify deployment (copy to WAF config)
  await copyRuleToWAF(generated.file_path);
  
  return { generated, approved, deployed };
}
```

### Workflow 2: Batch Rule Approval

```typescript
async function batchApproveRules(criteria: { minScore?: number; maxScore?: number }) {
  // Get pending rules
  const { rules } = await fetch('http://admin-api:9006/rules/pending').then(r => r.json());
  
  // Filter by criteria
  const filtered = rules.filter(rule => {
    if (criteria.minScore && rule.anomaly_score < criteria.minScore) return false;
    if (criteria.maxScore && rule.anomaly_score > criteria.maxScore) return false;
    return true;
  });
  
  // Approve each
  const results = await Promise.all(
    filtered.map(rule =>
      fetch('http://admin-api:9006/rules/approve', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          request_id: rule.request_id,
          approved: true,
          admin_notes: `Batch approved: score ${rule.anomaly_score}`,
          admin_id: 'batch-processor'
        })
      }).then(r => r.json())
    )
  );
  
  return {
    total: filtered.length,
    approved: results.filter(r => r.status === 'approved').length
  };
}
```

### Workflow 3: Model Retraining Pipeline

```typescript
async function retrainModel() {
  // 1. Collect correlated data
  const trainingData = await collectTrainingData('2026-01-01', '2026-01-31');
  
  console.log(`Collected ${trainingData.length} samples`);
  
  // 2. Train new model (external ML pipeline)
  const newModel = await trainModelOffline(trainingData);
  
  // 3. Save model artifact
  await fs.writeFile('./models/retrained_model.joblib', newModel);
  
  // 4. Load into inference API
  await fetch('http://ml-api:9010/models/retrained_model/load', {
    method: 'POST'
  });
  
  // 5. Validate performance
  const validation = await validateModel('retrained_model', validationSet);
  
  if (validation.accuracy > 0.95) {
    console.log('Model validation passed, switching to production');
    await updateProductionModel('retrained_model');
  }
  
  return validation;
}
```

### Workflow 4: Dashboard Data Aggregation

```typescript
async function getDashboardData() {
  // Parallel fetch all data from all services
  const [stats, pending, approved, wafs, blocked, allowed, asyncAlerts, datasets] = await Promise.all([
    fetch('http://admin-api:9006/statistics').then(r => r.json()),
    fetch('http://admin-api:9006/rules/pending').then(r => r.json()),
    fetch('http://admin-api:9006/rules/approved').then(r => r.json()),
    fetch('http://rule-gen:9005/supported-wafs').then(r => r.json()),
    fetch('http://admin-api:9006/requests/blocked').then(r => r.json()),
    fetch('http://admin-api:9006/requests/allowed').then(r => r.json()),
    fetch('http://async-inference:9008/detections/alerts').then(r => r.json()),
    fetch('http://dataset-generator:9007/datasets').then(r => r.json())
  ]);
  
  // Calculate additional metrics
  const totalRequests = blocked.count + allowed.count;
  const blockRate = totalRequests > 0 ? (blocked.count / totalRequests * 100).toFixed(2) : 0;
  
  return {
    overview: {
      totalBlocked: stats.total_blocked,
      totalApproved: stats.rules_approved,
      totalDeployed: stats.rules_deployed,
      avgScore: stats.avg_anomaly_score,
      pendingCount: pending.count,
      blockRate: `${blockRate}%`
    },
    rules: {
      pending: pending.rules,
      approved: approved.rules.slice(0, 10), // Latest 10
      byWAF: stats.waf_types
    },
    requests: {
      blocked: blocked.requests.slice(0, 20),
      allowed: allowed.requests.slice(0, 20),
      totalBlocked: blocked.count,
      totalAllowed: allowed.count
    },
    async_detection: {
      alerts: asyncAlerts.alerts,
      totalAlerts: asyncAlerts.total_alerts
    },
    datasets: {
      available: datasets.datasets,
      count: datasets.datasets.length
    },
    system: {
      supportedWAFs: wafs.supported_wafs,
      health: await checkSystemHealth()
    }
  };
}
```

### Workflow 5: Comprehensive Health Check

```typescript
async function checkSystemHealth() {
  const services = [
    { name: 'admin-api', url: 'http://admin-api:9006/health' },
    { name: 'rule-generation', url: 'http://rule-gen:9005/health' },
    { name: 'ml-inference', url: 'http://ml-api:9010/health' },
    { name: 'async-inference', url: 'http://async-inference:9008/health' },
    { name: 'dataset-generator', url: 'http://dataset-generator:9007/health' },
    { name: 'anomaly-engine', url: 'http://anomaly-engine:9003/health' },
    { name: 'feature-extractor', url: 'http://feature-extractor:9002/health' },
    { name: 'decision-api', url: 'http://decision-api:9004/health' }
  ];
  
  const results = await Promise.all(
    services.map(async service => {
      try {
        const response = await fetch(service.url, { timeout: 3000 });
        const data = await response.json();
        return {
          name: service.name,
          status: 'healthy',
          details: data
        };
      } catch (error) {
        return {
          name: service.name,
          status: 'unhealthy',
          error: error.message
        };
      }
    })
  );
  
  return results;
}
```

---

## Error Handling

### Standard Error Format

All APIs return errors in this format:

```json
{
  "detail": "Error message here",
  "status_code": 400,
  "error_type": "ValidationError",
  "request_id": "req_1721809_1767278842090000"
}
```

### HTTP Status Codes

| Code | Meaning | Usage |
|------|---------|-------|
| 200 | OK | Successful request |
| 201 | Created | Resource created |
| 400 | Bad Request | Invalid input |
| 403 | Forbidden | Request blocked by ML |
| 404 | Not Found | Resource not found |
| 500 | Internal Error | Server error |
| 503 | Unavailable | Service down |

### Error Handling Pattern

```typescript
async function apiCall(url: string, options?: RequestInit) {
  try {
    const response = await fetch(url, options);
    
    if (!response.ok) {
      const error = await response.json();
      throw new APIError(error.detail, response.status);
    }
    
    return await response.json();
  } catch (error) {
    if (error instanceof APIError) {
      // Handle known API errors
      logger.error(`API Error: ${error.message}`, { status: error.status });
      
      if (error.status === 503) {
        // Retry on service unavailable
        return await retryWithBackoff(() => apiCall(url, options));
      }
    }
    
    throw error;
  }
}

class APIError extends Error {
  constructor(message: string, public status: number) {
    super(message);
  }
}
```

---

## Rate Limiting

### Current Status
- **No rate limiting implemented** (development mode)

### Recommended Implementation

```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/rules/approve")
@limiter.limit("10/minute")
async def approve_rule(request: Request, data: RuleApprovalRequest):
    # ... implementation
    pass
```

### Suggested Limits

| Endpoint | Limit | Reasoning |
|----------|-------|-----------|
| `GET /statistics` | 60/minute | High-frequency dashboard |
| `GET /rules/pending` | 30/minute | Frequent polling |
| `POST /rules/approve` | 10/minute | Admin action |
| `POST /generate-rule` | 5/minute | Resource-intensive |
| `POST /predict/*` | 100/minute | ML inference |

---

## Webhooks

### Current Status
- **Not implemented yet**

### Proposed Webhook Events

```typescript
interface WebhookEvent {
  event: string;
  timestamp: string;
  data: any;
  signature: string; // HMAC signature for verification
}

// Event types
type WebhookEventType =
  | 'request.blocked'
  | 'rule.generated'
  | 'rule.approved'
  | 'rule.rejected'
  | 'rule.deployed'
  | 'model.retrained'
  | 'threshold.exceeded';
```

### Example Webhook Payload

```json
{
  "event": "rule.approved",
  "timestamp": "2026-01-01T15:00:00.000Z",
  "data": {
    "request_id": "req_1721809_1767278842090000",
    "rule_id": "900123",
    "waf_type": "modsecurity",
    "admin_id": "admin@example.com",
    "severity": "HIGH"
  },
  "signature": "sha256=abc123..."
}
```

### Implementation Pattern

```python
import hmac
import hashlib
import requests

WEBHOOK_SECRET = "your-secret-key"

async def send_webhook(url: str, event: str, data: dict):
    payload = {
        "event": event,
        "timestamp": datetime.utcnow().isoformat(),
        "data": data
    }
    
    # Generate signature
    payload_json = json.dumps(payload)
    signature = hmac.new(
        WEBHOOK_SECRET.encode(),
        payload_json.encode(),
        hashlib.sha256
    ).hexdigest()
    
    # Send webhook
    response = requests.post(
        url,
        json=payload,
        headers={"X-Webhook-Signature": f"sha256={signature}"},
        timeout=5
    )
    
    return response.status_code
```

---

## Best Practices

### 1. Request ID Tracking

Always include request_id in logs and responses for traceability:

```typescript
const requestId = response.headers.get('X-Request-ID');
logger.info('Processing request', { requestId });
```

### 2. Pagination

For large datasets, implement pagination:

```typescript
interface PaginatedResponse<T> {
  data: T[];
  total: number;
  page: number;
  page_size: number;
  has_next: boolean;
}

async function getPendingRules(page = 1, pageSize = 50) {
  const response = await fetch(
    `http://admin-api:9006/rules/pending?page=${page}&page_size=${pageSize}`
  );
  return response.json() as PaginatedResponse<Rule>;
}
```

### 3. Caching

Cache frequently accessed data:

```typescript
import NodeCache from 'node-cache';

const cache = new NodeCache({ stdTTL: 60 }); // 60 seconds

async function getStatistics() {
  const cached = cache.get('statistics');
  if (cached) return cached;
  
  const stats = await fetch('http://admin-api:9006/statistics').then(r => r.json());
  cache.set('statistics', stats);
  
  return stats;
}
```

### 4. Health Check Monitoring

Regularly check service health:

```typescript
async function checkSystemHealth() {
  const services = [
    { name: 'admin-api', url: 'http://admin-api:9006/health' },
    { name: 'rule-gen', url: 'http://rule-gen:9005/health' },
    { name: 'ml-api', url: 'http://ml-api:9010/health' }
  ];
  
  const results = await Promise.all(
    services.map(async service => {
      try {
        const response = await fetch(service.url, { timeout: 5000 });
        return {
          name: service.name,
          status: response.ok ? 'healthy' : 'unhealthy',
          latency: response.headers.get('X-Response-Time')
        };
      } catch (error) {
        return {
          name: service.name,
          status: 'down',
          error: error.message
        };
      }
    })
  );
  
  return results;
}
```

### 5. Graceful Degradation

Handle service failures gracefully:

```typescript
async function getRuleDetails(requestId: string) {
  try {
    return await fetch(`http://admin-api:9006/rules/${requestId}`).then(r => r.json());
  } catch (error) {
    logger.error('Failed to fetch rule details', { requestId, error });
    
    // Fallback to file system
    return await readCorrelatedFile(requestId);
  }
}
```

---

## Security Considerations

### 1. Input Validation

Always validate inputs:

```typescript
import { z } from 'zod';

const RuleApprovalSchema = z.object({
  request_id: z.string().regex(/^req_\d+_\d+$/),
  approved: z.boolean(),
  admin_notes: z.string().max(500).optional(),
  admin_id: z.string().email()
});

// Validate before API call
const validated = RuleApprovalSchema.parse(input);
```

### 2. CORS Configuration

Configure CORS properly in production:

```python
app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://yourdomain.com"],  # Specific domains only
    allow_credentials=True,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)
```

### 3. SQL Injection Prevention

Use parameterized queries if using a database:

```python
# Bad
query = f"SELECT * FROM rules WHERE request_id = '{request_id}'"

# Good
query = "SELECT * FROM rules WHERE request_id = %s"
cursor.execute(query, (request_id,))
```

### 4. Path Traversal Prevention

Validate file paths:

```python
from pathlib import Path

def safe_read_file(filename: str, base_dir: Path):
    # Resolve to absolute path
    file_path = (base_dir / filename).resolve()
    
    # Ensure it's within base directory
    if not str(file_path).startswith(str(base_dir.resolve())):
        raise ValueError("Invalid file path")
    
    return file_path.read_text()
```

---

## Performance Optimization

### 1. Parallel Requests

Fetch data in parallel when possible:

```typescript
async function getDashboard() {
  const [stats, pending, models] = await Promise.all([
    fetchStatistics(),
    fetchPendingRules(),
    fetchModels()
  ]);
  
  return { stats, pending, models };
}
```

### 2. Request Batching

Batch multiple operations:

```typescript
async function batchOperations(operations: Operation[]) {
  // Group by type
  const grouped = groupBy(operations, op => op.type);
  
  // Execute each group in parallel
  const results = await Promise.all(
    Object.entries(grouped).map(([type, ops]) =>
      executeBatch(type, ops)
    )
  );
  
  return results.flat();
}
```

### 3. Connection Pooling

Reuse HTTP connections:

```typescript
import { Agent } from 'http';

const agent = new Agent({
  keepAlive: true,
  maxSockets: 50
});

const response = await fetch(url, { agent });
```

---

## Deployment

### Docker Compose Services

```yaml
services:
  admin-api:
    ports: ["9006:9006"]
    volumes:
      - ./logs:/logs
  
  rule-generation-service:
    ports: ["9005:9005"]
    volumes:
      - ./logs:/logs
  
  ml-inference-api:
    ports: ["9010:9010"]
    volumes:
      - ./ml-inference-api/models:/app/models
  
  async-inference:
    ports: ["9008:9008"]
    volumes:
      - ./logs:/logs
      - ./ml-inference-api/models:/app/models
  
  dataset-generator:
    ports: ["9007:9007"]
    volumes:
      - ./logs:/logs
  
  anomaly-engine:
    ports: ["9003:9003"]
    volumes:
      - ./ml-inference-api/models:/app/models
  
  feature-extractor:
    ports: ["9002:9002"]
  
  decision-api:
    # Internal only - no external ports
    volumes:
      - ./logs:/logs
  
  correlation-service:
    # Background service - no ports
    volumes:
      - ./logs:/logs
  
  zeek-monitor:
    # Network monitoring service
    volumes:
      - ./logs/zeek-logs:/logs/zeek-logs
    cap_add:
      - NET_ADMIN
      - NET_RAW
```

### Health Check Endpoints

Monitor all services:

```bash
#!/bin/bash
# health-check.sh

services=(
  "admin-api:9006"
  "rule-gen:9005"
  "ml-api:9010"
  "async-inference:9008"
  "dataset-generator:9007"
  "anomaly-engine:9003"
  "feature-extractor:9002"
  "decision-api:9004"
)

for service in "${services[@]}"; do
  if curl -f "http://${service}/health" > /dev/null 2>&1; then
    echo "✓ ${service} is healthy"
  else
    echo "✗ ${service} is down"
  fi
done
```

---

## Troubleshooting

### Common Issues

**1. Service Not Responding**
```bash
# Check if service is running
docker ps --filter name=admin-api

# Check logs
docker logs admin-api --tail 50

# Restart service
docker compose restart admin-api
```

**2. CORS Errors**
```typescript
// Add to backend middleware
app.use(cors({
  origin: ['http://localhost:3000'],
  credentials: true
}));
```

**3. File Not Found Errors**
```bash
# Verify log directories exist
ls -la /logs/correlated/2026-01-01/

# Check permissions
docker exec admin-api ls -la /logs
```

**4. ML Model Not Loading**
```bash
# Check if model files exist
docker exec ml-inference-api ls -la /app/models

# Verify model is loaded
curl http://localhost:9010/models | jq

# Try loading manually
curl -X POST http://localhost:9010/models/csic_rf_model/load
```

**5. Async Inference Not Detecting**
```bash
# Check if Zeek logs are being generated
ls -la logs/zeek-logs/

# Check async inference logs
docker logs async-inference --tail 50

# Test manual inference
curl -X POST http://localhost:9008/inference/manual \
  -H "Content-Type: application/json" \
  -d '{"features":{"destination_port":80,"flow_duration":5.0}}'
```

---

## Testing

### API Testing with curl

```bash
# Test statistics endpoint
curl http://localhost:9006/statistics | jq

# Test blocked requests
curl http://localhost:9006/requests/blocked | jq

# Test allowed requests
curl http://localhost:9006/requests/allowed | jq

# Test rule approval
curl -X POST http://localhost:9006/rules/approve \
  -H "Content-Type: application/json" \
  -d '{"request_id":"req_123","approved":true,"admin_id":"test"}'

# Test CSIC model prediction
curl -X POST http://localhost:9010/predict/csic \
  -H "Content-Type: application/json" \
  -d '{"data":{"method":"GET","url":"/admin","normalizedURL":"/admin","payload":"","headers":"User-Agent: test"}}'

# Test async detections
curl "http://localhost:9008/detections/recent?limit=5" | jq

# Test async alerts
curl http://localhost:9008/detections/alerts | jq

# Test datasets listing
curl http://localhost:9007/datasets | jq

# Test inline inference
curl -X POST http://localhost:9003/inline/inference \
  -H "Content-Type: application/json" \
  -d '{"request_id":"test_123","model_name":"csic_rf_model","features":{"method":"GET","url":"/test"}}'
```

### Integration Tests

```typescript
import { describe, it, expect } from 'vitest';

describe('Rule Lifecycle', () => {
  it('should complete full rule lifecycle', async () => {
    // Generate rule
    const generated = await generateRule('req_123', 'modsecurity');
    expect(generated.status).toBe('pending_approval');
    
    // Approve rule
    const approved = await approveRule('req_123', true);
    expect(approved.status).toBe('approved');
    
    // Deploy rule
    const deployed = await deployRule('req_123', 'production');
    expect(deployed.status).toBe('deployed');
  });
});

describe('Async Inference', () => {
  it('should detect DDoS attacks', async () => {
    const result = await fetch('http://localhost:9008/inference/manual', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        features: {
          destination_port: 80,
          flow_duration: 0.001,
          total_fwd_packets: 1000,
          syn_flag_count: 500
        }
      })
    }).then(r => r.json());
    
    expect(result.alert).toBe(true);
    expect(result.ddos_detection.is_attack).toBe(true);
  });
});

describe('Dataset Generator', () => {
  it('should list available datasets', async () => {
    const result = await fetch('http://localhost:9007/datasets')
      .then(r => r.json());
    
    expect(result.datasets).toBeDefined();
    expect(Array.isArray(result.datasets)).toBe(true);
  });
});
```

---

## Changelog

### Version 2.1.0 (2026-01-03)
- Added Model Retrain API (Port 9011) for retraining ML models on collected datasets
- Support for async and sync training jobs
- Model backup and restore functionality
- Training logs and metrics tracking
- Updated service communication diagram

### Version 2.0.0 (2026-01-03)
- Added Async Inference API (Port 9008) for DDoS and PortScan detection
- Added Dataset Generator API (Port 9007) for ML training data collection
- Added `/requests/blocked` and `/requests/allowed` endpoints to Admin API
- Added `/inline/inference` endpoint to Anomaly Engine for real-time ML inference
- Added `/predict/csic` and `/predict/csic/batch` dedicated endpoints to ML Inference API
- Updated health check responses with model and service information
- Added new data models: AsyncDetection, DatasetEntry, InlineInferenceRequest/Response, AllowedRequest
- Added new integration patterns for async monitoring and dataset collection
- Updated dashboard workflow to include all services
- Comprehensive testing examples for all new endpoints

### Version 1.0.0 (2026-01-01)
- Initial API specification
- Admin API endpoints
- Rule Generation API endpoints
- ML Inference API endpoints
- Data models and integration patterns

---

## Support

For issues or questions:
- Documentation: `/docs` folder
- Logs: `docker compose logs -f <service>`
- Health: `curl http://localhost:9006/health`

---

## License

Proprietary - Kawach Security Platform
