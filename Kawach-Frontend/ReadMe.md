# Kawach Frontend - Docker Setup Guide

## Prerequisites

1. Docker and Docker Compose installed
2. The Kawach Core Services must be running first (on the `wafnet` network)

## Network Configuration

The Kawach Frontend containers need to connect to the same Docker network as the core services. The `docker-compose.yml` is configured to use an external network called `wafnet`.

### Determine Your Core Services Network Name

When Docker Compose creates a network, it prefixes it with the project folder name. For example:
- If your core services are in a folder named `kawach-core`, the network will be `kawach-core_wafnet`
- If in a folder named `ml-waf`, the network will be `ml-waf_wafnet`

To find the correct network name, run:
```bash
docker network ls | grep wafnet
```

### Update the Network Name

Edit `docker-compose.yml` and update the network name at the bottom:
```yaml
networks:
  wafnet:
    external: true
    name: <your-project-folder>_wafnet  # e.g., kawach-core_wafnet
```

## Starting the Services

### Step 1: Start Core Services First

Make sure your core services (ml-gateway, ml-inference-api, decision-api, etc.) are running:
```bash
cd /path/to/core-services
docker-compose up -d
```

### Step 2: Start Kawach Frontend

```bash
cd /path/to/Kawach-Frontend
docker-compose up -d --build
```

## Service Endpoints

Once running, the services are available at:

| Service | URL |
|---------|-----|
| Frontend (React) | http://localhost:3000 |
| Backend (FastAPI) | http://localhost:8000 |
| API Docs (Swagger) | http://localhost:8000/docs |
| Health Check | http://localhost:8000/health |

## Core Services Connected

The backend will communicate with these core services via the Docker network:

| Service | Internal URL | Port |
|---------|--------------|------|
| Admin API | http://admin-api:9006 | 9006 |
| Rule Generation | http://rule-generation-service:9005 | 9005 |
| ML Inference | http://ml-inference-api:9010 | 9010 |
| Async Inference | http://async-inference:9008 | 9008 |
| Dataset Generator | http://dataset-generator:9007 | 9007 |
| Model Retrain | http://model-retrain-api:9011 | 9011 |
| Decision API | http://decision-api:9004 | 9004 |
| Anomaly Engine | http://anomaly-engine:9003 | 9003 |
| Feature Extractor | http://feature-extractor:9002 | 9002 |

## Troubleshooting

### Check if containers can reach core services
```bash
# Enter the backend container
docker exec -it kawach-backend sh

# Test connectivity to a core service
curl http://admin-api:9006/health
```

### Check container logs
```bash
docker-compose logs -f kawach-backend
docker-compose logs -f kawach-frontend
```

### Verify network connectivity
```bash
# List networks
docker network ls

# Inspect the network
docker network inspect wafnet

# Should show both kawach containers and core service containers
```

### Rebuild containers
```bash
docker-compose down
docker-compose build --no-cache
docker-compose up -d
```

## Environment Variables

### Backend (.env.docker)

Copy `.env.docker` to `.env` when running in Docker, or the docker-compose.yml already sets these as environment variables.

### Frontend (.env)

The frontend uses:
- `REACT_APP_API_URL` - Backend API endpoint (http://localhost:8000/api)
- `REACT_APP_BACKEND_URL` - Backend base URL (http://localhost:8000)

## Development Without Docker

For local development without Docker:

1. Update `backend/.env` to use `localhost` URLs:
```env
ADMIN_API_URL=http://localhost:9006
RULE_GEN_API_URL=http://localhost:9005
# ... etc
```

2. Run backend:
```bash
cd backend
pip install -r requirements.txt
uvicorn app:app --reload --port 8000
```

3. Run frontend:
```bash
cd frontend
npm install
npm start
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                      Docker Network: wafnet                  │
│                                                              │
│  ┌─────────────────┐      ┌─────────────────┐               │
│  │ kawach-frontend │      │ kawach-backend  │               │
│  │   (React)       │─────▶│   (FastAPI)     │               │
│  │   :3000         │      │   :8000         │               │
│  └─────────────────┘      └────────┬────────┘               │
│                                    │                         │
│                                    ▼                         │
│  ┌──────────────────────────────────────────────────────┐   │
│  │                   Core Services                       │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │   │
│  │  │admin-api │ │rule-gen  │ │ml-infer  │ │decision  │ │   │
│  │  │  :9006   │ │  :9005   │ │  :9010   │ │  :9004   │ │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ │   │
│  │  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐ │   │
│  │  │anomaly   │ │feature   │ │async-inf │ │dataset   │ │   │
│  │  │  :9003   │ │  :9002   │ │  :9008   │ │  :9007   │ │   │
│  │  └──────────┘ └──────────┘ └──────────┘ └──────────┘ │   │
│  └──────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
```
