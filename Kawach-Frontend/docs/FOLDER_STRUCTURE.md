# Backend Folder Structure & File Guide

## Complete File Tree

```
backend/
│
├── 📄 app.py                           (Main FastAPI Application - 150 lines)
│   └─ Entry point for the backend
│   └─ Middleware setup (CORS, logging)
│   └─ Router registration
│   └─ Global exception handling
│
├── 📄 config.py                        (Configuration Management - 50 lines)
│   └─ Service URLs
│   └─ HTTP client settings
│   └─ Cache configuration
│   └─ Environment variables
│
├── 📄 models.py                        (Pydantic Data Models - 600+ lines)
│   └─ Request/Response schemas
│   └─ Enum definitions (WAF types, statuses, etc.)
│   └─ 40+ model classes
│   └─ Input validation
│
├── 📄 http_client.py                   (HTTP Client - 200 lines)
│   └─ Async HTTP requests
│   └─ Retry logic with exponential backoff
│   └─ Timeout handling
│   └─ Session management
│
├── 📄 service_clients.py               (Service Integrations - 300+ lines)
│   └─ AdminAPIClient
│   └─ RuleGenerationClient
│   └─ MLInferenceClient
│   └─ DecisionAPIClient
│   └─ AnomalyEngineClient
│   └─ FeatureExtractorClient
│   └─ ServiceClients container
│
├── 📄 cache.py                         (Caching Utilities - 150 lines)
│   └─ Cache class with TTL
│   └─ CachedFunction decorator
│   └─ Cache cleanup task
│
├── 📄 exceptions.py                    (Exception Handling - 100 lines)
│   └─ Custom exception classes
│   └─ Exception handlers
│   └─ Error response helpers
│
├── 📁 routes/                          (API Route Handlers)
│   │
│   ├── 📄 __init__.py                  (Package initialization)
│   │
│   ├── 📄 admin_routes.py              (Admin API Endpoints - 250 lines)
│   │   ├─ GET /rules/pending
│   │   ├─ GET /rules/approved
│   │   ├─ GET /rules/{request_id}
│   │   ├─ POST /rules/approve
│   │   ├─ POST /rules/deploy
│   │   ├─ GET /statistics
│   │   └─ GET /dashboard
│   │
│   ├── 📄 rules_routes.py              (Rule Generation Endpoints - 150 lines)
│   │   ├─ POST /generate
│   │   ├─ GET /supported-wafs
│   │   └─ GET /pending
│   │
│   ├── 📄 models_routes.py             (ML Model Endpoints - 250 lines)
│   │   ├─ GET /available
│   │   ├─ GET /{model}/info
│   │   ├─ POST /{model}/load
│   │   ├─ POST /{model}/unload
│   │   ├─ POST /{model}/predict
│   │   └─ POST /{model}/predict-batch
│   │
│   └── 📄 system_routes.py             (System/Health Endpoints - 200 lines)
│       ├─ GET /health
│       ├─ GET /ready
│       ├─ GET /live
│       ├─ GET /services/{name}
│       └─ GET /version
│
├── 📄 requirements.txt                 (Python Dependencies)
│   └─ FastAPI, Uvicorn, Pydantic
│   └─ aiohttp, httpx for HTTP
│   └─ Testing, formatting, typing tools
│
├── 📄 .env.example                     (Configuration Template)
│   └─ All environment variables
│   └─ Default values
│   └─ Comments for each setting
│
├── 📄 QUICKSTART.md                    (Quick Start Guide - 400 lines)
│   └─ Installation steps
│   └─ Quick examples
│   └─ Common tasks
│   └─ Troubleshooting
│
├── 📄 BACKEND_README.md                (Comprehensive Documentation - 800+ lines)
│   └─ Full architecture details
│   └─ All endpoints documented
│   └─ Development guide
│   └─ Deployment instructions
│   └─ Best practices
│
├── 📄 FRONTEND_INTEGRATION_GUIDE.md    (React Integration - 700+ lines)
│   └─ API client setup
│   └─ Hook examples
│   └─ Component patterns
│   └─ Error handling
│   └─ Testing examples
│
└── 📄 .env                             (Local Configuration - Git ignored)
    └─ Your local environment variables
    └─ Service URLs
    └─ Credentials (if needed)
```

---

## Files by Purpose

### Core Application Files

| File | Lines | Purpose |
|------|-------|---------|
| app.py | 150 | Main FastAPI application |
| config.py | 50 | Configuration management |
| requirements.txt | 30 | Dependencies |

### Backend Logic

| File | Lines | Purpose |
|------|-------|---------|
| models.py | 600+ | Data validation & serialization |
| http_client.py | 200 | HTTP communication |
| service_clients.py | 300+ | Microservice integration |
| cache.py | 150 | Performance optimization |
| exceptions.py | 100 | Error handling |

### API Routes

| File | Lines | Purpose |
|------|-------|---------|
| routes/admin_routes.py | 250 | Rule management endpoints |
| routes/rules_routes.py | 150 | Rule generation endpoints |
| routes/models_routes.py | 250 | ML model endpoints |
| routes/system_routes.py | 200 | Health & system endpoints |

### Documentation

| File | Lines | Purpose |
|------|-------|---------|
| QUICKSTART.md | 400 | Fast setup guide |
| BACKEND_README.md | 800+ | Complete reference |
| FRONTEND_INTEGRATION_GUIDE.md | 700+ | React integration |

---

## Key Imports Structure

### In app.py
```python
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from routes import admin_routes, rules_routes, models_routes, system_routes
```

### In routes/*.py
```python
from fastapi import APIRouter, Depends, HTTPException
from http_client import get_http_client
from service_clients import ServiceClients
from models import *  # All Pydantic models
```

### In service_clients.py
```python
from http_client import HTTPClient
from config import config
```

### In models.py
```python
from pydantic import BaseModel, Field
from enum import Enum
from typing import Optional, List, Dict, Any
```

---

## Dependency Injection Flow

```
FastAPI Request
    ↓
Route Handler
    ↓
Depends(get_service_clients)
    ↓
get_http_client()
    ↓
HTTPClient()
    ↓
ServiceClients(http_client)
    ↓
Route Handler receives clients
    ↓
clients.admin_api.method()
    ↓
http_client.get/post/put/delete()
    ↓
External Service
```

---

## Configuration Precedence

1. **Environment Variables** (.env file)
2. **os.getenv() defaults** (in config.py)
3. **Hardcoded defaults** (if any)

```python
# config.py
ADMIN_API_BASE_URL = os.getenv('ADMIN_API_URL', 'http://localhost:9006')
                     ↑                         ↑
                     Environment Variable     Default if not set
```

---

## Data Flow Examples

### Flow 1: Admin Views Pending Rules

```
Frontend
  │
  ├─ GET /api/admin/rules/pending
  │
app.py
  │
  ├─ Route: /rules/pending
  │
routes/admin_routes.py
  │
  ├─ get_pending_rules()
  │
  ├─ Dependency: get_service_clients()
  │
service_clients.py
  │
  ├─ clients.admin_api.get_pending_rules()
  │
http_client.py
  │
  ├─ GET http://admin-api:9006/rules/pending
  │
models.py (Validate Response)
  │
  ├─ PendingRulesResponse
  │
  ├─ return {"count": 5, "rules": [...]}
  │
Frontend (Display)
```

### Flow 2: Generate Rule

```
Frontend
  │
  ├─ POST /api/rules/generate
  ├─ {request_id, waf_type, severity}
  │
routes/rules_routes.py
  │
  ├─ generate_rule() receives GenerateRuleRequest
  │ (Pydantic validates)
  │
  ├─ clients.rule_generation.generate_rule()
  │
http_client.py
  │
  ├─ POST http://rule-gen:9005/generate-rule
  │
  ├─ With retry logic & error handling
  │
models.py (Validate Response)
  │
  ├─ GenerateRuleResponse
  │
  ├─ return {request_id, rule_content, rule_id}
  │
Frontend (Display)
```

---

## Error Handling Flow

```
Try Route Handler
  │
  ├─ Call Service Client
  │
  ├─ Service Client calls HTTP Client
  │
  ├─ HTTP Client makes request
  │   │
  │   ├─ Retry on failure (3 times)
  │   │
  │   ├─ Timeout after 30 seconds
  │   │
  │   ├─ Raise HTTPError if all retries fail
  │   │
  │
Catch HTTPError
  │
  ├─ Log error
  │
  ├─ Raise HTTPException
  │
Catch HTTPException (FastAPI)
  │
  ├─ Return error response with status code
  │ {detail, status_code, error_type}
  │
Frontend (Display Error)
```

---

## Caching Strategy

```
Request
  │
  ├─ Check in-memory cache
  │   ├─ Found? → Return cached
  │   └─ Not found? → Continue
  │
  ├─ Call service
  │
  ├─ Cache response (TTL: 5 minutes)
  │
  ├─ Return response
  │
  ├─ (After 5 minutes)
  │   └─ Cache expires, fetch fresh data
```

---

## Testing the Implementation

### 1. Test Backend Health
```bash
curl http://localhost:8000/health
```

### 2. Test Services Health
```bash
curl http://localhost:8000/api/system/health
```

### 3. Test Admin Routes
```bash
curl http://localhost:8000/api/admin/statistics
```

### 4. Test Models Routes
```bash
curl http://localhost:8000/api/models/available
```

### 5. View Interactive Docs
```
http://localhost:8000/docs
```

---

## Quick File Reference

### Need to add an endpoint?
1. Edit `routes/xxx_routes.py`
2. Add models in `models.py` if needed
3. Use existing service clients
4. Restart backend

### Need to add a service?
1. Create client in `service_clients.py`
2. Add to ServiceClients container
3. Update `config.py` with URL
4. Create routes using the client

### Need to modify configuration?
1. Edit `.env` or `.env.example`
2. Reference in `config.py`
3. Use `config.VARIABLE_NAME` in code

### Need better error handling?
1. Check `exceptions.py` for available exceptions
2. Raise appropriate exception in route handler
3. Add logging before raising

---

## Code Statistics

| Category | Count | Lines |
|----------|-------|-------|
| Routes | 21 | 850+ |
| Service Clients | 6 | 300+ |
| Models | 40+ | 600+ |
| Core Files | 5 | 550+ |
| **Total** | **72+** | **2300+** |

---

## Next Steps

1. **Understand the Structure**
   - Review app.py for overall setup
   - Check routes/ folder for endpoints
   - Look at models.py for data validation

2. **Test the Implementation**
   - Run `python app.py`
   - Visit http://localhost:8000/docs
   - Try different endpoints

3. **Integrate with Frontend**
   - Read FRONTEND_INTEGRATION_GUIDE.md
   - Copy API client examples
   - Implement in React components

4. **Deploy to Production**
   - Update environment variables
   - Configure CORS origins
   - Set up monitoring

---

## File Location Reference

All files are in: `d:\Hackathons\Kawach-Frontend\backend\`

- **Application Code**: `app.py`, `config.py`, `models.py`, etc.
- **Routes**: `routes/` directory
- **Documentation**: `QUICKSTART.md`, `BACKEND_README.md`, etc.
- **Configuration**: `.env.example` → copy to `.env`
- **Dependencies**: `requirements.txt`

---

This backend is **production-ready** and fully documented. Happy coding! 🚀
