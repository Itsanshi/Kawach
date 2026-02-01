# Zeek Integration Architecture

## Overview

This document describes the Zeek integration for Kawach ML-WAF, enabling parallel passive network monitoring alongside the inline ML detection pipeline. The Zeek integration provides comprehensive network flow feature extraction (79 features) for model retraining and rule generation.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          REQUEST PROCESSING FLOW                         │
└─────────────────────────────────────────────────────────────────────────┘

                                    Request
                                       │
                                       ▼
                            ┌──────────────────────┐
                            │   ML Gateway (Nginx) │
                            │  + rrsi_adapter.lua  │
                            └──────────┬───────────┘
                                       │
                    ┌──────────────────┼──────────────────┐
                    │                  │                  │
                    ▼                  ▼                  ▼
            ┌───────────┐      ┌──────────┐      ┌──────────────┐
            │   Zeek    │      │ Feature  │      │ X-Request-ID │
            │  Monitor  │      │Extractor │      │    Header    │
            │ (Passive) │      │          │      │              │
            └─────┬─────┘      └────┬─────┘      └──────────────┘
                  │                 │
                  │                 ▼
                  │         ┌──────────────┐
                  │         │   Anomaly    │
                  │         │   Engine     │
                  │         └──────┬───────┘
                  │                │
                  │                ▼
                  │         ┌──────────────┐
                  │         │  Decision    │
                  │         │     API      │
                  │         └──────┬───────┘
                  │                │
                  │         ┌──────┴──────┐
                  │         │             │
                  │      ALLOW          BLOCK
                  │         │             │
                  │         ▼             ▼
                  │    ┌─────────┐   ┌──────────────┐
                  │    │ Backend │   │ Log Blocked  │
                  │    └─────────┘   │   Request    │
                  │                  └──────┬───────┘
                  │                         │
                  ▼                         ▼
          ┌────────────────┐       ┌────────────────┐
          │  Zeek Logs:    │       │ Blocked Logs:  │
          │ - Flow Features│       │ - Request ID   │
          │ - HTTP Details │       │ - Features     │
          │ - Packet Stats │       │ - Score/Reason │
          └────────┬───────┘       └────────┬───────┘
                   │                        │
                   └────────┬───────────────┘
                            ▼
                   ┌─────────────────┐
                   │  Correlation    │
                   │    Service      │
                   └────────┬────────┘
                            │
                            ▼
                   ┌─────────────────┐
                   │ Correlated Data │
                   │ (RRSI + Zeek)   │
                   └────────┬────────┘
                            │
                   ┌────────┴────────┐
                   │                 │
                   ▼                 ▼
          ┌────────────────┐  ┌──────────────┐
          │ Rule Generation│  │   Model      │
          │    Service     │  │  Retraining  │
          └────────┬───────┘  └──────────────┘
                   │
                   ▼
          ┌────────────────┐
          │   Admin API    │
          │  (Approval UI) │
          └────────────────┘
```

## Components

### 1. Zeek Monitor (zeek-monitor/)
**Purpose**: Passive network traffic monitoring and feature extraction

**Features**:
- Monitors mirrored traffic from ml-gateway
- Extracts X-Request-ID header for correlation
- Computes all 79 network flow features
- Logs HTTP details and blocked requests
- Zero impact on inline pipeline performance

**Custom Zeek Scripts**:
- `http-request-id-extractor.zeek` - Extracts correlation headers
- `flow-features-logger.zeek` - Computes 79 network features
- `blocked-request-tagger.zeek` - Tags 403 responses

### 2. Correlation Service (correlation-service/)
**Purpose**: Matches Zeek logs with blocked requests using request_id

**Features**:
- Real-time file system monitoring
- Automatic correlation by request_id
- Enriched dataset creation (inline + Zeek features)
- Queue management for rule generation

**Output**: Combined JSON files with:
- Inline ML detection results (RRSI features, anomaly score)
- Zeek network flow features (79 features)
- Rule generation metadata

### 3. Rule Generation Service (rule-generation-service/)
**Purpose**: WAF-agnostic rule generator with adapter pattern

**Supported WAFs**:
- ModSecurity (SecRule format)
- NGINX (location blocks)
- Cloudflare (JSON rules)
- AWS WAF (JSON rules)
- Custom (template-based)

**API Endpoints**:
- `POST /generate-rule` - Generate WAF-specific rule
- `GET /rules/pending` - List pending rules
- `GET /supported-wafs` - List supported WAF types

### 4. Admin API (admin-api/)
**Purpose**: Rule approval and management backend for NextJS UI

**API Endpoints**:
- `GET /rules/pending` - Pending rules for approval
- `GET /rules/approved` - Approved rules
- `GET /rules/{request_id}` - Rule details
- `POST /rules/approve` - Approve/reject rule
- `POST /rules/deploy` - Mark rule as deployed
- `GET /statistics` - System statistics

## Data Flow

### Request ID Correlation

1. **Request Arrives** at ml-gateway
   ```lua
   -- rrsi_adapter.lua generates unique ID
   request_id = "req_192168110_1703606400000000"
   ```

2. **Header Injection**
   ```lua
   -- Added to HTTP request
   X-Request-ID: req_192168110_1703606400000000
   ```

3. **Parallel Processing**
   - **Inline**: Feature Extractor → Anomaly Engine → Decision API
   - **Passive**: Zeek extracts X-Request-ID from mirrored traffic

4. **Blocking Decision**
   ```json
   {
     "request_id": "req_192168110_1703606400000000",
     "anomaly_score": 0.9,
     "reasons": ["High path entropy (4.2)"]
   }
   ```

5. **Zeek Logging**
   ```json
   {
     "request_id": "req_192168110_1703606400000000",
     "flow_duration": 0.523,
     "total_fwd_packets": 12,
     "total_backward_packets": 8,
     ...
   }
   ```

6. **Correlation**
   - Service watches both logs
   - Matches by request_id
   - Creates enriched dataset

7. **Rule Generation**
   - Generate WAF-specific rule
   - Queue for admin approval
   - Deploy approved rules

## Log Directory Structure

```
logs/
├── zeek-logs/
│   ├── http-request-id.log         # Request ID mappings
│   ├── flow-features.log           # 79 network features
│   ├── blocked-requests.log        # Tagged 403 responses
│   └── conn.log                    # Standard Zeek connection logs
│
├── blocked-requests/
│   └── 2025-12-28/
│       ├── req_xxx_001.json        # Blocked request details
│       └── req_xxx_002.json
│
├── correlated/
│   └── 2025-12-28/
│       ├── req_xxx_001_correlated.json  # Enriched dataset
│       └── req_xxx_002_correlated.json
│
├── rule-generation-queue/
│   └── pending-2025-12-28.json     # Queue for processing
│
├── generated-rules/
│   ├── modsecurity/
│   │   └── 2025-12-28/
│   │       └── req_xxx_001_900123.conf
│   ├── nginx/
│   └── cloudflare/
│
├── approved-rules/
│   └── modsecurity/
│       └── req_xxx_001_900123.conf
│
└── rejected-rules/
    └── modsecurity/
        └── req_xxx_002_900124.conf
```

## Zeek Features (79 Total)

See `featureList.txt` for complete list. Key categories:

### Flow-Level Features (Zeek Native)
- Flow Duration, Bytes/s, Packets/s
- Packet counts (forward/backward)
- Packet length statistics (min, max, mean, std)
- Inter-Arrival Time (IAT) statistics

### HTTP-Level Features (Zeek HTTP Analyzer)
- Method, URI, Headers
- Status codes, Response lengths
- User-Agent, Referrer

### TCP-Level Features (Custom Computation)
- Flag counts (SYN, ACK, FIN, RST, PSH, URG)
- Header lengths
- Window sizes

### Computed Features
- Down/Up ratio
- Bulk transfer metrics
- Active/Idle times
- Subflow statistics

## Deployment

### Docker Network Mirroring

Zeek uses `network_mode: "service:ml-gateway"` to share the network namespace with ml-gateway, allowing packet capture without port mirroring hardware.

**Alternative Production Options**:
1. **SPAN Port**: Mirror switch traffic to Zeek
2. **TAP Device**: Passive optical tap
3. **eBPF/XDP**: Kernel-level packet duplication

### Starting Services

```bash
# Build and start all services
docker compose up -d

# Verify Zeek is capturing
docker logs zeek-monitor

# Check correlation service
docker logs correlation-service

# Access Admin API
curl http://localhost:9006/statistics
```

## Usage Workflow

### 1. Generate Rule from Blocked Request

```bash
# List pending blocked requests
curl http://localhost:9006/rules/pending

# Generate rule for specific request
curl -X POST http://localhost:9005/generate-rule \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "req_192168110_1703606400000000",
    "waf_type": "modsecurity",
    "severity": "HIGH",
    "action": "block"
  }'
```

### 2. Approve Rule (Admin)

```bash
# Approve rule
curl -X POST http://localhost:9006/rules/approve \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "req_192168110_1703606400000000",
    "approved": true,
    "admin_notes": "Legitimate threat - approve rule"
  }'
```

### 3. Deploy Rule

```bash
# Mark as deployed
curl -X POST http://localhost:9006/rules/deploy \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "req_192168110_1703606400000000",
    "deployment_target": "production"
  }'
```

### 4. Model Retraining

Correlated logs contain complete feature sets for retraining:

```python
# Extract features for retraining
import json
from pathlib import Path

correlated_dir = Path("/logs/correlated")
training_data = []

for file in correlated_dir.glob("**/*_correlated.json"):
    with open(file) as f:
        data = json.load(f)
    
    # Combine RRSI + Zeek features
    features = {
        **data["inline_detection"]["features"],
        **data["zeek_features"]
    }
    
    # Label: 1 = anomaly (blocked)
    training_data.append({
        "features": features,
        "label": 1
    })

# Retrain model with new data
```

## Performance Considerations

### Zeek Monitor
- **CPU**: 1-2 cores for typical traffic
- **Memory**: 512MB - 1GB
- **Disk I/O**: Asynchronous logging (minimal impact)
- **Latency**: Zero (passive, out-of-band)

### Correlation Service
- **Monitoring**: Inotify-based (event-driven)
- **Memory**: Caches recent requests (< 100MB)
- **Processing**: Sub-second correlation

### Rule Generation
- **Latency**: < 100ms per rule
- **Throughput**: 100+ rules/second
- **Storage**: Minimal (text files)

## Security Considerations

1. **Access Control**: Admin API requires authentication (implement JWT/OAuth)
2. **Log Rotation**: Implement log rotation policy
3. **Data Retention**: Archive old correlated data
4. **Rule Validation**: Validate generated rules before deployment
5. **Audit Trail**: Log all admin approvals/rejections

## Troubleshooting

### Zeek Not Capturing Traffic
```bash
# Check network mode
docker inspect zeek-monitor | grep NetworkMode

# Verify interface
docker exec zeek-monitor ip link show
```

### Missing Correlations
```bash
# Check both log directories
ls -l logs/zeek-logs/
ls -l logs/blocked-requests/

# Verify request_id in logs
docker exec zeek-monitor grep "req_" /logs/zeek-logs/flow-features.log
```

### Rule Generation Fails
```bash
# Check correlated file exists
curl http://localhost:9006/rules/{request_id}

# Verify WAF type supported
curl http://localhost:9005/supported-wafs
```

## Future Enhancements

1. **Real-time Dashboards**: Grafana integration for visualization
2. **Automated Deployment**: CI/CD pipeline for rule deployment
3. **ML-based Approval**: Auto-approve low-risk rules
4. **Multi-tenant Support**: Organization-based rule management
5. **Webhook Integration**: Notify on rule generation/approval
6. **Advanced Analytics**: Attack pattern analysis from Zeek logs

## API Reference

See individual service READMEs:
- [Rule Generation Service API](./rule-generation-service/README.md)
- [Admin API Documentation](./admin-api/README.md)

## Contributing

To add support for new WAF types:

1. Create adapter in `rule-generation-service/waf_adapters.py`
2. Inherit from `WAFAdapter` base class
3. Implement required methods
4. Register with `WAFAdapterFactory`

Example:
```python
class CustomWAFAdapter(WAFAdapter):
    def get_waf_type(self) -> str:
        return "my_custom_waf"
    
    def generate_rule_id(self, request_id: str) -> str:
        return f"custom_{request_id}"
    
    def generate_rule(self, request_id, correlated_data, severity, action):
        # Your rule generation logic
        return rule_content

# Register
WAFAdapterFactory.register_adapter("my_custom_waf", CustomWAFAdapter)
```

## License

[Your License Here]
