# Example: Creating and saving a model artifact for the inference API

import joblib
from sklearn.preprocessing import LabelEncoder
from sklearn.ensemble import RandomForestClassifier
import pandas as pd
import numpy as np

# This is an example of how to structure your model artifact
# Replace this with your actual trained model

def create_example_model():
    """
    Example function showing how to create and save a model artifact
    compatible with the inference API
    """
    
    # Example: Create sample data
    data = {
        'method': ['GET', 'POST', 'GET', 'POST', 'DELETE'],
        'url': ['/home', '/login', '/admin', '/api', '/user'],
        'normalizedURL': ['/home', '/login', '/admin', '/api', '/user'],
        'payload': ['', 'user=test', '', 'id=1', ''],
        'label': ['normal', 'normal', 'anomalous', 'normal', 'anomalous']
    }
    df = pd.DataFrame(data)
    
    # Separate features and target
    X = df.drop('label', axis=1)
    y = df['label']
    
    # Initialize encoders dictionary
    encoders = {}
    
    # Encode categorical features
    X_encoded = X.copy()
    for col in X.columns:
        encoder = LabelEncoder()
        # Add UNKNOWN class for unseen categories during inference
        encoder.fit(list(X[col].unique()) + ['UNKNOWN'])
        X_encoded[col] = encoder.transform(X[col])
        encoders[col] = encoder
    
    # Encode target
    target_encoder = LabelEncoder()
    y_encoded = target_encoder.fit_transform(y)
    
    # Train model
    model = RandomForestClassifier(n_estimators=100, random_state=42)
    model.fit(X_encoded, y_encoded)
    
    # Create artifact dictionary
    artifact = {
        "model": model,
        "encoders": encoders,
        "target_encoder": target_encoder,
        "features": list(X.columns)
    }
    
    # Save the artifact
    joblib.dump(artifact, "csic_rf_model.joblib")
    print("Model saved successfully as csic_rf_model.joblib")
    
    return artifact


def load_and_test_model():
    """
    Example of loading and testing the model
    """
    # Load the artifact
    artifact = joblib.load("csic_rf_model.joblib")
    
    model = artifact["model"]
    encoders = artifact["encoders"]
    target_encoder = artifact["target_encoder"]
    features = artifact["features"]
    
    # Test data
    test_sample = {
        'method': 'GET',
        'url': '/admin',
        'normalizedURL': '/admin',
        'payload': ''
    }
    
    # Convert to DataFrame
    df = pd.DataFrame([test_sample])
    
    # Encode using the saved encoders
    for col, encoder in encoders.items():
        if col in df.columns:
            df[col] = df[col].apply(
                lambda x: encoder.transform([x])[0] if x in encoder.classes_ 
                else encoder.transform(['UNKNOWN'])[0]
            )
    
    # Ensure correct feature order
    df = df[features]
    
    # Predict
    prediction = model.predict(df)
    prediction_proba = model.predict_proba(df)
    prediction_label = target_encoder.inverse_transform(prediction)
    
    print(f"\nTest Prediction:")
    print(f"  Input: {test_sample}")
    print(f"  Predicted class: {prediction_label[0]}")
    print(f"  Probabilities: {prediction_proba[0]}")


if __name__ == "__main__":
    print("Creating example model artifact...")
    create_example_model()
    
    print("\n" + "="*50)
    print("Testing model loading and inference...")
    load_and_test_model()
    
    print("\n" + "="*50)
    print("Now you can:")
    print("1. Move the .joblib file to ml-inference-api/models/")
    print("2. Start the inference API server")
    print("3. Use the API to make predictions")
