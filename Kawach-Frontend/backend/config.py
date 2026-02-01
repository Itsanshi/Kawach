"""
Configuration module for service clients
Centralized configuration for all external service connections
"""

import os
from typing import Dict
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

# Load environment variables from .env file
ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / '.env')

@dataclass
class ServiceConfig:
    """Configuration for external services"""
    
    # Admin API
    ADMIN_API_BASE_URL: str = os.getenv('ADMIN_API_URL', 'http://localhost:9006')
    
    # Rule Generation API
    RULE_GEN_API_BASE_URL: str = os.getenv('RULE_GEN_API_URL', 'http://localhost:9005')
    
    # ML Inference API
    ML_API_BASE_URL: str = os.getenv('ML_API_URL', 'http://localhost:9010')
    
    # Async Inference API (DDoS/PortScan detection)
    ASYNC_INFERENCE_BASE_URL: str = os.getenv('ASYNC_INFERENCE_URL', 'http://localhost:9008')
    
    # Dataset Generator API
    DATASET_GENERATOR_BASE_URL: str = os.getenv('DATASET_GENERATOR_URL', 'http://localhost:9007')
    
    # Model Retrain API
    MODEL_RETRAIN_BASE_URL: str = os.getenv('MODEL_RETRAIN_URL', 'http://localhost:9011')
    
    # Decision API (Internal)
    DECISION_API_BASE_URL: str = os.getenv('DECISION_API_URL', 'http://localhost:9004')
    
    # Anomaly Engine (Internal)
    ANOMALY_ENGINE_BASE_URL: str = os.getenv('ANOMALY_ENGINE_URL', 'http://localhost:9003')
    
    # Feature Extractor (Internal)
    FEATURE_EXTRACTOR_BASE_URL: str = os.getenv('FEATURE_EXTRACTOR_URL', 'http://localhost:9002')
    
    # MongoDB
    MONGO_URL: str = os.getenv('MONGO_URL', 'mongodb://localhost:27017')
    DB_NAME: str = os.getenv('DB_NAME', 'kawach')
    
    # HTTP Client settings
    REQUEST_TIMEOUT: int = int(os.getenv('REQUEST_TIMEOUT', 30))
    MAX_RETRIES: int = int(os.getenv('MAX_RETRIES', 3))
    RETRY_DELAY: int = int(os.getenv('RETRY_DELAY', 1))
    
    # Cache settings
    CACHE_TTL: int = int(os.getenv('CACHE_TTL', 300))  # 5 minutes
    
    # Gemini API
    GEMINI_API_KEY: str = os.getenv('GEMINI_API_KEY', '')
    
    # Application settings
    ENV: str = os.getenv('ENV', 'development')
    DEBUG: bool = ENV == 'development'
    LOG_LEVEL: str = os.getenv('LOG_LEVEL', 'INFO')

# Singleton instance
config = ServiceConfig()

# Service endpoints mapping for health checks
SERVICE_ENDPOINTS = {
    'admin_api': f"{config.ADMIN_API_BASE_URL}/health",
    'rule_generation': f"{config.RULE_GEN_API_BASE_URL}/health",
    'ml_inference': f"{config.ML_API_BASE_URL}/health",
    'async_inference': f"{config.ASYNC_INFERENCE_BASE_URL}/health",
    'dataset_generator': f"{config.DATASET_GENERATOR_BASE_URL}/health",
    'model_retrain': f"{config.MODEL_RETRAIN_BASE_URL}/health",
    'decision_api': f"{config.DECISION_API_BASE_URL}/health",
    'anomaly_engine': f"{config.ANOMALY_ENGINE_BASE_URL}/health",
    'feature_extractor': f"{config.FEATURE_EXTRACTOR_BASE_URL}/health",
}
