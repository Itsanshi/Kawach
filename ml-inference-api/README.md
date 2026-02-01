# Kawach ML Inference API

FastAPI-based multi-model inference server for ML-powered security threat detection.

## Features

- **Multi-Model Support**: Load and serve multiple ML models simultaneously
- **Batch Processing**: Efficient batch inference for processing multiple requests at once
- **Model Management**: Dynamic loading/unloading of models
- **RESTful API**: Clean, documented REST endpoints
- **Automatic Discovery**: Auto-loads all models from the models directory
- **Robust Error Handling**: Graceful handling of unseen categories and missing features

## Directory Structure

```
ml-inference-api/
├── main.py                 # FastAPI application
├── model_inference.py      # Model inference engine
├── requirements.txt        # Python dependencies
├── Dockerfile             # Docker configuration
├── models/                # Model artifacts directory
│   ├── csic_rf_model.joblib
│   └── other_model.joblib
└── README.md
```

## Installation

### Local Setup

```bash
# Install dependencies
pip install -r requirements.txt

# Create models directory and place your .joblib files there
mkdir models
# Copy your model files: cp /path/to/csic_rf_model.joblib models/

# Run the server
python main.py
```

### Docker Setup

```bash
# Build the image
docker build -t kawach-ml-inference .

# Run the container
docker run -d -p 8000:8000 -v ./models:/app/models kawach-ml-inference
```

## Model Artifact Structure

Your model `.joblib` files should contain:

```python
artifact = {
    "model": trained_model,           # Scikit-learn model
    "encoders": {                     # Label encoders for features
        "feature1": LabelEncoder(),
        "feature2": LabelEncoder(),
    },
    "target_encoder": LabelEncoder(), # Target/label encoder
    "features": ["feature1", "feature2", ...]  # Feature list
}
```

## API Endpoints

### Health Check
```
GET /
GET /health
```

### List Models
```
GET /models
```

### Load Model
```
POST /models/{model_name}/load
```

### Unload Model
```
DELETE /models/{model_name}/unload
```

### Model Info
```
GET /models/{model_name}/info
```

### Single Prediction (CSIC Model)
```
POST /predict/csic
Content-Type: application/json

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

### Batch Prediction (CSIC Model)
```
POST /predict/csic/batch
Content-Type: application/json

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

### Generic Prediction (Any Model)
```
POST /predict/{model_name}
POST /predict/{model_name}/batch
```

## Response Format

### Single Prediction Response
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

### Batch Prediction Response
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

## Usage Examples

### Python
```python
import requests

# Single prediction
response = requests.post(
    "http://localhost:8000/predict/csic",
    json={
        "data": {
            "method": "GET",
            "url": "/admin",
            "normalizedURL": "/admin",
            "payload": "",
            "headers": "User-Agent: Mozilla/5.0"
        }
    }
)
print(response.json())

# Batch prediction
response = requests.post(
    "http://localhost:8000/predict/csic/batch",
    json={
        "data": [
            {"method": "GET", "url": "/admin"},
            {"method": "POST", "url": "/login"}
        ]
    }
)
print(response.json())
```

### cURL
```bash
# Single prediction
curl -X POST http://localhost:8000/predict/csic \
  -H "Content-Type: application/json" \
  -d '{"data": {"method": "GET", "url": "/admin", "normalizedURL": "/admin", "payload": "", "headers": "User-Agent: Mozilla/5.0"}}'

# Batch prediction
curl -X POST http://localhost:8000/predict/csic/batch \
  -H "Content-Type: application/json" \
  -d '{"data": [{"method": "GET", "url": "/admin"}, {"method": "POST", "url": "/login"}]}'

# List models
curl http://localhost:8000/models

# Model info
curl http://localhost:8000/models/csic_rf_model/info
```

## Adding New Models

1. Train your model and save as `.joblib` with the required structure
2. Place the `.joblib` file in the `models/` directory
3. The model will be auto-loaded on server start
4. Or use the load endpoint: `POST /models/{model_name}/load`

## Configuration

Server runs on `0.0.0.0:8000` by default. Modify in `main.py`:

```python
uvicorn.run(
    "main:app",
    host="0.0.0.0",
    port=8000,  # Change port here
    reload=True
)
```

## API Documentation

Once running, visit:
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc
