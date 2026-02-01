# Quick Start Guide - Kawach Master Backend

## Overview

This is the **Kawach Master Backend** - a FastAPI-based coordinator service that serves as the single point of contact between the React frontend and all Kawach microservices.

## Quick Installation & Run

### 1. Install Dependencies

```bash
cd backend
pip install -r requirements.txt
```

### 2. Create Environment File

Create a `.env` file in the backend directory:

```env
# Service URLs
ADMIN_API_URL=http://localhost:9006
RULE_GEN_API_URL=http://localhost:9005
ML_API_URL=http://localhost:9010
DECISION_API_URL=http://localhost:9004
ANOMALY_ENGINE_URL=http://localhost:9003
FEATURE_EXTRACTOR_URL=http://localhost:9002

# MongoDB (if needed)
MONGO_URL=mongodb://localhost:27017
DB_NAME=kawach

# HTTP Configuration
REQUEST_TIMEOUT=30
MAX_RETRIES=3
RETRY_DELAY=1

# Cache Configuration
CACHE_TTL=300

# Application Settings
ENV=development
LOG_LEVEL=INFO
BACKEND_PORT=8000
CORS_ORIGINS=http://localhost:3000,http://localhost:8000
```

### 3. Run the Backend

```bash
python app.py
```

The backend will start at `http://localhost:8000`

## API Documentation

### Access Swagger Documentation

Open your browser and go to:
```
http://localhost:8000/docs
```

You'll see interactive API documentation with all endpoints.

## Key Endpoints

### Admin Operations

```bash
# Get pending rules
curl http://localhost:8000/api/admin/rules/pending

# Get statistics
curl http://localhost:8000/api/admin/statistics

# Get dashboard
curl http://localhost:8000/api/admin/dashboard
```

### Rule Generation

```bash
# Generate a rule
curl -X POST http://localhost:8000/api/rules/generate \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "req_123_456",
    "waf_type": "modsecurity",
    "severity": "HIGH",
    "action": "block"
  }'

# Get supported WAFs
curl http://localhost:8000/api/rules/supported-wafs
```

### ML Models

```bash
# List available models
curl http://localhost:8000/api/models/available

# Make a prediction
curl -X POST http://localhost:8000/api/models/csic_rf_model/predict \
  -H "Content-Type: application/json" \
  -d '{
    "data": {
      "method": "GET",
      "url": "/admin",
      "normalizedURL": "/admin",
      "payload": "",
      "headers": "User-Agent: Mozilla/5.0"
    }
  }'
```

### System Health

```bash
# Check overall health
curl http://localhost:8000/api/system/health

# Check readiness
curl http://localhost:8000/api/system/ready

# Check liveness
curl http://localhost:8000/api/system/live
```

## Project Structure Explained

```
backend/
├── app.py                    # Main application entry point
├── config.py                 # Configuration management
├── models.py                 # Pydantic data models (request/response)
├── http_client.py            # HTTP client with retry logic
├── service_clients.py        # API clients for all services
├── cache.py                  # Caching utilities
├── exceptions.py             # Custom exception definitions
├── requirements.txt          # Python dependencies
├── BACKEND_README.md         # Detailed documentation
├── FRONTEND_INTEGRATION_GUIDE.md  # Guide for React integration
├── QUICKSTART.md            # This file
└── routes/                   # API route handlers
    ├── admin_routes.py       # Admin/rule management endpoints
    ├── rules_routes.py       # Rule generation endpoints
    ├── models_routes.py      # ML model endpoints
    └── system_routes.py      # Health/system endpoints
```

## Architecture Overview

```
React Frontend
     ↓
Master Backend (This service)
     ↓
     ├─→ Admin API (9006)
     ├─→ Rule Generation (9005)
     ├─→ ML Inference (9010)
     ├─→ Decision API (9004)
     ├─→ Anomaly Engine (9003)
     └─→ Feature Extractor (9002)
```

The Master Backend acts as a **gateway** that:
- Provides a clean API for the frontend
- Handles retries and timeouts
- Manages error responses consistently
- Caches frequently accessed data
- Logs all activity for debugging

## Key Features

✅ **Clean API Design** - RESTful endpoints following API specification  
✅ **Error Handling** - Consistent error responses with proper status codes  
✅ **Retry Logic** - Automatic retries for transient failures  
✅ **Caching** - In-memory caching to reduce service load  
✅ **Async/Await** - Non-blocking I/O for better performance  
✅ **Health Checks** - Monitor all microservices health  
✅ **Logging** - Comprehensive logging for debugging  
✅ **Type Safety** - Pydantic models for validation  

## Common Tasks

### Check If Services Are Running

```bash
# Check health of all services
curl http://localhost:8000/api/system/health
```

### Get Pending Rules

```bash
curl http://localhost:8000/api/admin/rules/pending | jq
```

### Approve a Rule

```bash
curl -X POST http://localhost:8000/api/admin/rules/approve \
  -H "Content-Type: application/json" \
  -d '{
    "request_id": "req_123_456",
    "approved": true,
    "admin_id": "admin@example.com",
    "admin_notes": "Verified threat pattern"
  }'
```

### View Real-time Logs

```bash
# Run with output
python app.py

# Or tail logs if running as service
tail -f logs/backend.log
```

## Troubleshooting

### Service Not Responding

1. Check service URL in `.env` file
2. Verify the service is running
3. Check firewall/network connectivity

```bash
# Test service connectivity
curl http://localhost:9006/health  # Admin API
```

### CORS Errors

Update `CORS_ORIGINS` in `.env`:
```env
CORS_ORIGINS=http://localhost:3000,http://localhost:8000,http://your-domain.com
```

### Request Timeouts

Increase `REQUEST_TIMEOUT` in `.env`:
```env
REQUEST_TIMEOUT=60  # 60 seconds instead of 30
```

### High Memory Usage

Clear cache:
```python
from cache import rules_cache
rules_cache.clear()
```

## Integration with Frontend

See `FRONTEND_INTEGRATION_GUIDE.md` for detailed React integration instructions.

### Quick React Example

```javascript
// Fetch pending rules
async function getPendingRules() {
  const response = await fetch('http://localhost:8000/api/admin/rules/pending');
  return response.json();
}

// Use in component
function RulesList() {
  const [rules, setRules] = useState([]);

  useEffect(() => {
    getPendingRules().then(setRules);
  }, []);

  return <div>{rules.map(rule => ...)}</div>;
}
```

## Monitoring & Metrics

Monitor API usage:

```bash
# Check system statistics
curl http://localhost:8000/api/admin/statistics | jq

# Check service health
curl http://localhost:8000/api/system/health | jq

# Check specific service
curl http://localhost:8000/api/system/services/admin_api | jq
```

## Development Tips

### Enable Debug Logging

```env
LOG_LEVEL=DEBUG
```

### Auto-reload on Code Changes

The backend automatically reloads when code changes (in development mode).

### Test API Endpoints

Use Swagger UI at `http://localhost:8000/docs` to:
- View all available endpoints
- Test endpoints with different parameters
- See response schemas and examples

### Add New Endpoints

1. Create handler in `routes/xxx_routes.py`
2. Add models in `models.py`
3. Restart backend
4. Endpoints auto-appear in Swagger docs

## Docker (Optional)

### Build Image

```bash
docker build -t kawach-backend .
```

### Run Container

```bash
docker run -p 8000:8000 \
  -e ADMIN_API_URL=http://admin-api:9006 \
  -e RULE_GEN_API_URL=http://rule-gen:9005 \
  -e ML_API_URL=http://ml-api:9010 \
  kawach-backend
```

## Next Steps

1. ✅ Install and run the backend
2. ✅ Check Swagger docs at `/docs`
3. ✅ Test endpoints with curl or Postman
4. ✅ Integrate with React frontend using examples
5. ✅ Monitor service health
6. ✅ Deploy to production

## Files to Read

- **BACKEND_README.md** - Complete backend documentation
- **FRONTEND_INTEGRATION_GUIDE.md** - How to use from React
- **../docs/MASTER_API_SPECIFICATION.md** - Full API specification

## Getting Help

1. Check the Swagger UI at `/docs`
2. Review detailed docs in `BACKEND_README.md`
3. Check logs: `python app.py` shows all activity
4. Test endpoints with curl before frontend integration
5. Verify all microservices are running with `/api/system/health`

## Port Reference

```
8000   - Master Backend (this service)
9006   - Admin API
9005   - Rule Generation
9010   - ML Inference
9004   - Decision API
9003   - Anomaly Engine
9002   - Feature Extractor
```

---

**Ready to start?** Run `python app.py` and open http://localhost:8000/docs
