# Kawach Master Backend - Developer Documentation

## Overview

The Kawach Master Backend is a central coordinator service that acts as the **single point of contact** between the Frontend application and all Kawach microservices. It abstracts the complexity of communicating with multiple backend services and provides a clean, well-organized API for the frontend to consume.

## Architecture

### Service Architecture

```
Frontend (React)
    ↓
Master Backend (FastAPI)
    ├→ Admin API (9006)
    ├→ Rule Generation API (9005)
    ├→ ML Inference API (9010)
    ├→ Decision API (9004)
    ├→ Anomaly Engine (9003)
    └→ Feature Extractor (9002)
```

### Key Design Principles

1. **Single Responsibility**: Each module handles a specific concern
2. **Dependency Injection**: Service clients are injected via FastAPI dependencies
3. **Async/Await**: All I/O operations are asynchronous for better concurrency
4. **Error Handling**: Centralized error handling with meaningful error responses
5. **Logging**: Comprehensive logging for debugging and monitoring
6. **Caching**: In-memory caching for frequently accessed data
7. **Clean Code**: Well-documented, readable code with consistent patterns

## Project Structure

```
backend/
├── app.py                 # Main FastAPI application
├── config.py             # Configuration and environment variables
├── models.py             # Pydantic models for request/response validation
├── http_client.py        # HTTP client with retry logic
├── service_clients.py    # Service-specific API clients
├── cache.py              # Caching utilities
├── exceptions.py         # Custom exceptions and error handling
├── routes/               # API route handlers
│   ├── __init__.py
│   ├── admin_routes.py   # Admin API endpoints
│   ├── rules_routes.py   # Rule generation endpoints
│   ├── models_routes.py  # ML model endpoints
│   └── system_routes.py  # Health and system endpoints
├── requirements.txt      # Python dependencies
├── .env                  # Environment variables (not in git)
└── README.md            # This file
```

## API Endpoints

### Admin API (`/api/admin`)

#### Rules Management

- **GET** `/api/admin/rules/pending` - Get pending rules awaiting approval
- **GET** `/api/admin/rules/approved` - Get approved rules
- **GET** `/api/admin/rules/{request_id}` - Get specific rule details
- **POST** `/api/admin/rules/approve` - Approve or reject a rule
- **POST** `/api/admin/rules/deploy` - Deploy an approved rule
- **GET** `/api/admin/statistics` - Get system statistics
- **GET** `/api/admin/dashboard` - Get complete dashboard data

### Rules Generation API (`/api/rules`)

- **POST** `/api/rules/generate` - Generate a WAF rule
- **GET** `/api/rules/supported-wafs` - Get supported WAF types
- **GET** `/api/rules/pending` - Get pending rules from generation service

### ML Models API (`/api/models`)

- **GET** `/api/models/available` - List available models
- **GET** `/api/models/{model_name}/info` - Get model information
- **POST** `/api/models/{model_name}/load` - Load a model
- **POST** `/api/models/{model_name}/unload` - Unload a model
- **POST** `/api/models/{model_name}/predict` - Make a prediction
- **POST** `/api/models/{model_name}/predict-batch` - Make batch predictions

### System Health API (`/api/system`)

- **GET** `/api/system/health` - Check all services' health
- **GET** `/api/system/ready` - Readiness check
- **GET** `/api/system/live` - Liveness check
- **GET** `/api/system/services/{service_name}` - Check specific service status
- **GET** `/api/system/version` - Get version information

## Getting Started

### Installation

1. Install dependencies:
```bash
pip install -r requirements.txt
```

2. Create `.env` file with configuration:
```env
# Service URLs
ADMIN_API_URL=http://localhost:9006
RULE_GEN_API_URL=http://localhost:9005
ML_API_URL=http://localhost:9010
DECISION_API_URL=http://localhost:9004
ANOMALY_ENGINE_URL=http://localhost:9003
FEATURE_EXTRACTOR_URL=http://localhost:9002

# MongoDB
MONGO_URL=mongodb://localhost:27017
DB_NAME=kawach

# HTTP Client
REQUEST_TIMEOUT=30
MAX_RETRIES=3
RETRY_DELAY=1

# Cache
CACHE_TTL=300

# Application
ENV=development
LOG_LEVEL=INFO
BACKEND_PORT=8000
CORS_ORIGINS=http://localhost:3000,http://localhost:8000
```

3. Run the backend:
```bash
python app.py
```

The API will be available at `http://localhost:8000` with Swagger docs at `/docs`

## Development Guide

### Adding a New Endpoint

1. **Create a route handler in `routes/`:**
```python
@router.get("/example")
async def example_endpoint(
    clients: ServiceClients = Depends(get_service_clients)
):
    try:
        result = await clients.admin_api.get_statistics()
        return result
    except HTTPError as e:
        raise HTTPException(status_code=e.status_code, detail=e.message)
```

2. **Add response models in `models.py`:**
```python
class ExampleResponse(BaseModel):
    field1: str
    field2: int
```

3. **Update documentation** with endpoint description

### Adding a New Service Client

1. **Create client class in `service_clients.py`:**
```python
class NewServiceClient:
    def __init__(self, http_client: HTTPClient):
        self.http_client = http_client
        self.base_url = config.NEW_SERVICE_URL
    
    async def method_name(self) -> Dict[str, Any]:
        return await self.http_client.get(f"{self.base_url}/endpoint")
```

2. **Add to ServiceClients container:**
```python
self.new_service = NewServiceClient(http_client)
```

3. **Update configuration in `config.py`:**
```python
NEW_SERVICE_BASE_URL: str = os.getenv('NEW_SERVICE_URL', 'http://localhost:9999')
```

### Error Handling

All errors should be handled consistently:

```python
try:
    result = await clients.service.method()
    return result
except HTTPError as e:
    logger.error(f"Service error: {e.message}")
    raise HTTPException(status_code=e.status_code, detail=e.message)
except Exception as e:
    logger.error(f"Unexpected error: {str(e)}", exc_info=True)
    raise HTTPException(status_code=500, detail="Internal server error")
```

### Logging

Use the logging module consistently:

```python
import logging
logger = logging.getLogger(__name__)

logger.info("Information message")
logger.warning("Warning message")
logger.error("Error message", exc_info=True)
logger.debug("Debug message")
```

## Performance Optimization

### Caching

Use caching for frequently accessed data:

```python
from cache import rules_cache

# Get from cache or fetch
cached = rules_cache.get("pending_rules")
if cached is None:
    result = await clients.admin_api.get_pending_rules()
    rules_cache.set("pending_rules", result)
else:
    result = cached
```

### Concurrent Requests

Use `asyncio.gather()` for parallel operations:

```python
import asyncio

results = await asyncio.gather(
    clients.admin_api.get_statistics(),
    clients.rule_generation.get_supported_wafs(),
    clients.ml_inference.list_models(),
    return_exceptions=True
)
```

### Connection Pooling

The `HTTPClient` automatically manages connection pooling via aiohttp's connector.

## Testing

### Running Tests

```bash
pytest tests/
```

### Example Test

```python
import pytest
from fastapi.testclient import TestClient
from app import app

client = TestClient(app)

def test_health():
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "healthy"
```

## Deployment

### Docker

Build and run with Docker:

```dockerfile
FROM python:3.11-slim

WORKDIR /app
COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

CMD ["python", "app.py"]
```

### Docker Compose

```yaml
services:
  master-backend:
    build: ./backend
    ports:
      - "8000:8000"
    environment:
      - ADMIN_API_URL=http://admin-api:9006
      - RULE_GEN_API_URL=http://rule-gen:9005
      - ML_API_URL=http://ml-api:9010
    depends_on:
      - admin-api
      - rule-gen
      - ml-api
```

### Environment Variables

Key environment variables for deployment:

- `ENV`: Set to `production` in production
- `CORS_ORIGINS`: Comma-separated list of allowed origins
- `REQUEST_TIMEOUT`: HTTP request timeout (seconds)
- `CACHE_TTL`: Cache time-to-live (seconds)
- `LOG_LEVEL`: Logging level (INFO, DEBUG, etc.)

## Monitoring and Health Checks

### Health Check Endpoints

- `/health` - Simple health check
- `/api/system/health` - Detailed health of all services
- `/api/system/ready` - Readiness check
- `/api/system/live` - Liveness check

### Metrics to Monitor

1. **Service Health**: Check `/api/system/health` regularly
2. **Response Times**: Monitor latency from HTTP client
3. **Error Rates**: Track error responses
4. **Cache Hit Ratio**: Monitor cache effectiveness
5. **External Service Availability**: Monitor each microservice status

## Troubleshooting

### Services Not Responding

1. Check service availability:
```bash
curl http://localhost:9006/health
```

2. Check backend logs:
```bash
python app.py  # to see logs
```

3. Verify CORS configuration if frontend can't access backend

### Slow Performance

1. Check cache hit rates
2. Verify network connectivity between services
3. Check external service performance
4. Review database performance if using MongoDB

### Connection Errors

1. Verify all service URLs in `.env`
2. Check firewall rules
3. Ensure services are running
4. Check logs for detailed error messages

## Best Practices

1. **Always handle exceptions** - Don't let exceptions propagate to the client
2. **Log important events** - Help with debugging in production
3. **Use type hints** - Improve code clarity and IDE support
4. **Follow naming conventions** - Keep code consistent
5. **Document complex logic** - Add docstrings to complex functions
6. **Validate input** - Use Pydantic models to validate requests
7. **Cache appropriately** - Balance freshness with performance
8. **Test changes** - Ensure new code doesn't break existing functionality

## Contributing

When contributing to this backend:

1. Follow the existing code structure
2. Add type hints to new functions
3. Document public APIs with docstrings
4. Handle errors gracefully
5. Add logging for debugging
6. Test changes before submitting
7. Keep commits atomic and descriptive

## Support and Questions

For questions or issues:
1. Check the documentation
2. Review logs for error details
3. Check service health endpoints
4. Review the API specification in `/docs/MASTER_API_SPECIFICATION.md`

## License

Proprietary - Kawach Security Platform
