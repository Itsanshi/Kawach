"""
Example usage of the Kawach ML Inference API
"""
import requests
import json

# Base URL
BASE_URL = "http://localhost:9010"


def test_health_check():
    """Test the health check endpoint"""
    print("=== Testing Health Check ===")
    response = requests.get(f"{BASE_URL}/health")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")


def test_list_models():
    """Test listing available models"""
    print("=== Testing List Models ===")
    response = requests.get(f"{BASE_URL}/models")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")


def test_single_prediction():
    """Test single prediction"""
    print("=== Testing Single Prediction ===")
    
    payload = {
        "data": {
            "method": "GET",
            "url": "/admin",
            "normalizedURL": "/admin",
            "payload": "",
            "headers": "User-Agent: Mozilla/5.0"
        }
    }
    
    response = requests.post(
        f"{BASE_URL}/predict/csic",
        json=payload
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")


def test_batch_prediction():
    """Test batch prediction"""
    print("=== Testing Batch Prediction ===")
    
    payload = {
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
            },
            {
                "method": "GET",
                "url": "/index.html",
                "normalizedURL": "/index.html",
                "payload": "",
                "headers": "User-Agent: Mozilla/5.0"
            },
            {
                "method": "POST",
                "url": "/api/data",
                "normalizedURL": "/api/data",
                "payload": "id=1' OR '1'='1",
                "headers": "Content-Type: application/x-www-form-urlencoded"
            },
            {
                "method": "GET",
                "url": "/search",
                "normalizedURL": "/search",
                "payload": "",
                "headers": "User-Agent: Mozilla/5.0"
            }
        ]
    }
    
    response = requests.post(
        f"{BASE_URL}/predict/csic/batch",
        json=payload
    )
    
    print(f"Status: {response.status_code}")
    result = response.json()
    print(f"Total: {result['total']}")
    print(f"Success: {result['success']}")
    print(f"Failed: {result['failed']}")
    print(f"\nPredictions:")
    for i, pred in enumerate(result['predictions'], 1):
        print(f"\n  Request {i}:")
        print(f"    Prediction: {pred['prediction']}")
        print(f"    Confidence: {pred['confidence']:.2%}")
        print(f"    Probabilities: {json.dumps(pred['probabilities'], indent=6)}")


def test_model_info():
    """Test getting model information"""
    print("\n=== Testing Model Info ===")
    response = requests.get(f"{BASE_URL}/models/csic_rf_model/info")
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")


def test_generic_endpoint():
    """Test generic model endpoint"""
    print("=== Testing Generic Model Endpoint ===")
    
    payload = {
        "data": {
            "method": "GET",
            "url": "/admin",
            "normalizedURL": "/admin",
            "payload": "",
            "headers": "User-Agent: Mozilla/5.0"
        }
    }
    
    # Using generic endpoint instead of model-specific
    response = requests.post(
        f"{BASE_URL}/predict/csic_rf_model",
        json=payload
    )
    
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}\n")


def benchmark_batch_sizes():
    """Benchmark different batch sizes"""
    import time
    
    print("=== Benchmarking Batch Sizes ===")
    
    sample_data = {
        "method": "GET",
        "url": "/test",
        "normalizedURL": "/test",
        "payload": "",
        "headers": "User-Agent: Mozilla/5.0"
    }
    
    batch_sizes = [1, 5, 10, 50, 100]
    
    for size in batch_sizes:
        payload = {"data": [sample_data.copy() for _ in range(size)]}
        
        start = time.time()
        response = requests.post(
            f"{BASE_URL}/predict/csic/batch",
            json=payload
        )
        elapsed = time.time() - start
        
        if response.status_code == 200:
            result = response.json()
            print(f"Batch size {size:3d}: {elapsed:.3f}s ({size/elapsed:.1f} req/s)")
        else:
            print(f"Batch size {size:3d}: Failed with status {response.status_code}")


if __name__ == "__main__":
    try:
        # Run all tests
        test_health_check()
        test_list_models()
        test_model_info()
        test_single_prediction()
        test_batch_prediction()
        test_generic_endpoint()
        
        # Uncomment to run benchmark
        # benchmark_batch_sizes()
        
    except requests.exceptions.ConnectionError:
        print("Error: Could not connect to the API.")
        print("Make sure the server is running on http://localhost:8000")
    except Exception as e:
        print(f"Error: {str(e)}")
