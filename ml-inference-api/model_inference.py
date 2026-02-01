import joblib
import pandas as pd
import numpy as np
from pathlib import Path
from typing import Dict, Any, List, Optional
import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class ModelInferenceEngine:
    """
    Handles loading and inference for multiple ML models
    """
    
    def __init__(self, model_dir: Path):
        """
        Initialize the inference engine
        
        Args:
            model_dir: Directory containing model artifacts (.joblib files)
        """
        self.model_dir = Path(model_dir)
        self.loaded_models = {}
        self.model_metadata = {}
        
        # Auto-load all available models
        self._discover_models()
        logger.info(f"ModelInferenceEngine initialized with {len(self.loaded_models)} models")
    
    def _discover_models(self):
        """Discover and load all available models from model directory"""
        if not self.model_dir.exists():
            logger.warning(f"Model directory {self.model_dir} does not exist")
            return
        
        model_files = list(self.model_dir.glob("*.joblib"))
        logger.info(f"Found {len(model_files)} model files")
        
        for model_file in model_files:
            model_name = model_file.stem
            try:
                self.load_model(model_name)
                logger.info(f"Successfully loaded model: {model_name}")
            except Exception as e:
                logger.error(f"Failed to load model {model_name}: {str(e)}")
    
    def load_model(self, model_name: str) -> bool:
        """
        Load a specific model from disk
        
        Args:
            model_name: Name of the model (without .joblib extension)
            
        Returns:
            True if successful, False otherwise
        """
        model_path = self.model_dir / f"{model_name}.joblib"
        
        if not model_path.exists():
            logger.error(f"Model file not found: {model_path}")
            return False
        
        try:
            artifact = joblib.load(model_path)
            
            # Handle both structured artifacts and simple sklearn models
            if isinstance(artifact, dict):
                # Check if it's a structured artifact (model and features are minimum required)
                min_required_keys = ["model", "features"]
                if all(key in artifact for key in min_required_keys):
                    # Valid structured artifact
                    self.loaded_models[model_name] = {
                        "model": artifact["model"],
                        "encoders": artifact.get("encoders", {}),
                        "target_encoder": artifact.get("target_encoder"),
                        "features": artifact["features"],
                        "loaded_at": datetime.now()
                    }
                    
                    # Get classes from target_encoder if available
                    classes = []
                    if artifact.get("target_encoder") is not None:
                        classes = [int(c) if isinstance(c, (np.integer, np.int64)) else str(c) for c in artifact["target_encoder"].classes_]
                    elif hasattr(artifact["model"], 'classes_'):
                        classes = [int(c) if isinstance(c, (np.integer, np.int64)) else str(c) for c in artifact["model"].classes_]
                    
                    self.model_metadata[model_name] = {
                        "name": model_name,
                        "features": artifact["features"],
                        "num_features": len(artifact["features"]),
                        "num_encoders": len(artifact.get("encoders", {})),
                        "classes": classes,
                        "loaded_at": datetime.now().isoformat(),
                        "type": "structured_artifact",
                        "confusion_matrix": artifact.get("confusion_matrix"),
                        "accuracy": artifact.get("accuracy"),
                        "precision": artifact.get("precision"),
                        "recall": artifact.get("recall")
                    }
                    logger.info(f"Model {model_name} loaded as structured artifact")
                    return True
                else:
                    # Dict but not a valid structured artifact - treat as simple model
                    logger.info(f"Dict found but not a valid structured artifact for {model_name}, treating as simple model")
                    artifact = artifact  # Will be treated as simple model below

            # Handle as simple sklearn model (either non-dict or invalid dict)
            self.loaded_models[model_name] = {
                "model": artifact,
                "encoders": {},
                "target_encoder": None,
                "features": [],  # Empty if not provided
                "is_simple_model": True,
                "loaded_at": datetime.now()
            }
            
            self.model_metadata[model_name] = {
                "name": model_name,
                "features": [],
                "num_features": 0,
                "num_encoders": 0,
                "classes": [int(c) if isinstance(c, (np.integer, np.int64)) else str(c) for c in artifact.classes_] if hasattr(artifact, 'classes_') else [],
                "loaded_at": datetime.now().isoformat(),
                "type": "sklearn_classifier"
            }
            
            logger.info(f"Model {model_name} loaded as simple sklearn model")
            return True
            
        except Exception as e:
            logger.error(f"Error loading model {model_name}: {str(e)}")
            return False
    
    def unload_model(self, model_name: str) -> bool:
        """
        Unload a model from memory
        
        Args:
            model_name: Name of the model to unload
            
        Returns:
            True if successful, False otherwise
        """
        if model_name in self.loaded_models:
            del self.loaded_models[model_name]
            if model_name in self.model_metadata:
                del self.model_metadata[model_name]
            logger.info(f"Model {model_name} unloaded successfully")
            return True
        return False
    
    def list_available_models(self) -> List[str]:
        """
        List all available models
        
        Returns:
            List of model names
        """
        return list(self.loaded_models.keys())
    
    def get_model_info(self, model_name: str) -> Optional[Dict[str, Any]]:
        """
        Get information about a specific model
        
        Args:
            model_name: Name of the model
            
        Returns:
            Dictionary with model information or None if not found
        """
        return self.model_metadata.get(model_name)
    
    def _preprocess_input(
        self, 
        raw_data: Dict[str, Any],
        features: List[str],
        encoders: Dict[str, Any]
    ) -> pd.DataFrame:
        """
        Preprocess raw input data for inference
        
        Args:
            raw_data: Raw feature data
            features: List of expected features
            encoders: Dictionary of label encoders
            
        Returns:
            Preprocessed DataFrame ready for inference
        """
        # Convert to DataFrame
        df = pd.DataFrame([raw_data])
        
        # Ensure all expected features are present
        for col in features:
            if col not in df.columns:
                df[col] = 'NA'  # Default value for missing features
        
        # Apply label encoding
        for col, encoder in encoders.items():
            if col in df.columns:
                # Handle unseen categories gracefully
                df[col] = df[col].astype(str).apply(
                    lambda x: encoder.transform([x])[0] if x in encoder.classes_ 
                    else encoder.transform(["UNKNOWN"])[0] if "UNKNOWN" in encoder.classes_
                    else 0  # Fallback to 0 if UNKNOWN is also not present
                )
        
        # Ensure column order matches trained model
        df = df[features]
        
        return df
    
    def predict(self, model_name: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Make a single prediction
        
        Args:
            model_name: Name of the model to use
            data: Raw feature data (dict with feature names as keys)
            
        Returns:
            Dictionary with prediction results
        """
        if model_name not in self.loaded_models:
            raise ValueError(f"Model '{model_name}' not loaded")
        
        model_artifact = self.loaded_models[model_name]
        model = model_artifact["model"]
        encoders = model_artifact.get("encoders", {})
        target_encoder = model_artifact.get("target_encoder")
        features = model_artifact.get("features", [])
        is_simple = model_artifact.get("is_simple_model", False)
        
        try:
            # Check if we have encoders - if yes, use structured model path
            has_encoders = bool(encoders) and target_encoder is not None and bool(features)
            
            if has_encoders:
                # Use structured model with proper label encoding
                logger.debug(f"Using structured model path for {model_name}")
                processed_input = self._preprocess_input(data, features, encoders)
                
                # Make prediction
                prediction_encoded = model.predict(processed_input)
                prediction_proba = model.predict_proba(processed_input)
                
                # Inverse transform to get original class label
                prediction_label = target_encoder.inverse_transform(prediction_encoded)
                
                # Get class probabilities as dictionary
                classes = target_encoder.classes_
                proba_dict = {
                    str(cls): float(prob) 
                    for cls, prob in zip(classes, prediction_proba[0])
                }
                
                # Calculate confidence (max probability)
                confidence = float(np.max(prediction_proba[0]))
                prediction_label = str(prediction_label[0])
                
            elif is_simple:
                # For simple models without encoders
                logger.debug(f"Using simple model path for {model_name}")
                if isinstance(data, dict):
                    # For CSIC model, use a standard feature order
                    csic_feature_order = [
                        'Method', 'User-Agent', 'Pragma', 'Cache-Control', 'Accept',
                        'Accept-encoding', 'Accept-charset', 'language', 'host', 
                        'cookie', 'content-type', 'connection', 'lenght', 'content', 'URL'
                    ]
                    
                    # If this looks like a CSIC request (has these features), use that order
                    if any(key in data for key in csic_feature_order):
                        feature_values = []
                        for feat_name in csic_feature_order:
                            if feat_name in data:
                                val = data[feat_name]
                                # Ensure numeric type
                                feature_values.append(float(val) if isinstance(val, (int, float)) else val)
                            else:
                                feature_values.append(0)  # Default to 0 if missing
                    else:
                        # Generic dict - use values in order
                        feature_values = [float(v) if isinstance(v, (int, float)) else v 
                                        for v in data.values()]
                elif isinstance(data, list):
                    feature_values = data
                else:
                    feature_values = [data]
                
                # Convert to 2D array for sklearn
                X = np.array([feature_values], dtype=np.float64)
                
                # Make prediction on raw data
                prediction_encoded = model.predict(X)
                prediction_proba = model.predict_proba(X)
                
                # For simple models, class 0 = benign (0), class 1 = malicious (1)
                classes = list(model.classes_) if hasattr(model, 'classes_') else [0, 1]
                proba_dict = {
                    str(int(cls)): float(prob) 
                    for cls, prob in zip(classes, prediction_proba[0])
                }
                
                confidence = float(np.max(prediction_proba[0]))
                prediction_label = str(int(prediction_encoded[0]))
            else:
                # Fallback: try structured model path
                logger.debug(f"Fallback to structured model path for {model_name}")
                processed_input = self._preprocess_input(data, features, encoders)
                
                # Make prediction
                prediction_encoded = model.predict(processed_input)
                prediction_proba = model.predict_proba(processed_input)
                
                # Inverse transform to get original class label
                if target_encoder is not None:
                    prediction_label = target_encoder.inverse_transform(prediction_encoded)
                    classes = target_encoder.classes_
                else:
                    classes = list(model.classes_) if hasattr(model, 'classes_') else [0, 1]
                    prediction_label = [str(int(prediction_encoded[0]))]
                
                proba_dict = {
                    str(cls): float(prob) 
                    for cls, prob in zip(classes, prediction_proba[0])
                }
                
                confidence = float(np.max(prediction_proba[0]))
                prediction_label = str(prediction_label[0])
            
            result = {
                "prediction": prediction_label,
                "probabilities": proba_dict,
                "confidence": confidence
            }
            
            logger.debug(f"Prediction for {model_name}: {result}")
            return result
            
        except Exception as e:
            logger.error(f"Error during prediction with {model_name}: {str(e)}")
            raise
    
    def predict_batch(
        self, 
        model_name: str, 
        data_list: List[Dict[str, Any]]
    ) -> List[Optional[Dict[str, Any]]]:
        """
        Make batch predictions
        
        Args:
            model_name: Name of the model to use
            data_list: List of raw feature data dictionaries
            
        Returns:
            List of prediction results (None for failed predictions)
        """
        if model_name not in self.loaded_models:
            raise ValueError(f"Model '{model_name}' not loaded")
        
        results = []
        
        for idx, data in enumerate(data_list):
            try:
                result = self.predict(model_name, data)
                results.append(result)
            except Exception as e:
                logger.error(f"Error in batch prediction at index {idx}: {str(e)}")
                # Append None for failed predictions but continue processing
                results.append(None)
        
        success_count = sum(1 for r in results if r is not None)
        logger.info(f"Batch prediction completed: {success_count}/{len(data_list)} successful")
        
        return results
    
    def predict_batch_optimized(
        self, 
        model_name: str, 
        data_list: List[Dict[str, Any]]
    ) -> List[Optional[Dict[str, Any]]]:
        """
        Optimized batch prediction (processes all at once instead of one by one)
        
        Args:
            model_name: Name of the model to use
            data_list: List of raw feature data dictionaries
            
        Returns:
            List of prediction results
        """
        if model_name not in self.loaded_models:
            raise ValueError(f"Model '{model_name}' not loaded")
        
        model_artifact = self.loaded_models[model_name]
        model = model_artifact["model"]
        encoders = model_artifact["encoders"]
        target_encoder = model_artifact["target_encoder"]
        features = model_artifact["features"]
        
        try:
            # Convert all data to DataFrame
            df = pd.DataFrame(data_list)
            
            # Ensure all expected features are present
            for col in features:
                if col not in df.columns:
                    df[col] = 'NA'
            
            # Apply label encoding
            for col, encoder in encoders.items():
                if col in df.columns:
                    df[col] = df[col].astype(str).apply(
                        lambda x: encoder.transform([x])[0] if x in encoder.classes_ 
                        else encoder.transform(["UNKNOWN"])[0] if "UNKNOWN" in encoder.classes_
                        else 0
                    )
            
            # Ensure column order
            df = df[features]
            
            # Make predictions
            predictions_encoded = model.predict(df)
            predictions_proba = model.predict_proba(df)
            predictions_labels = target_encoder.inverse_transform(predictions_encoded)
            
            # Build results
            classes = target_encoder.classes_
            results = []
            
            for i in range(len(predictions_encoded)):
                proba_dict = {
                    str(cls): float(prob) 
                    for cls, prob in zip(classes, predictions_proba[i])
                }
                
                confidence = float(np.max(predictions_proba[i]))
                
                result = {
                    "prediction": str(predictions_labels[i]),
                    "prediction_encoded": int(predictions_encoded[i]),
                    "probabilities": proba_dict,
                    "confidence": confidence
                }
                results.append(result)
            
            logger.info(f"Optimized batch prediction completed: {len(results)} predictions")
            return results
            
        except Exception as e:
            logger.error(f"Error during optimized batch prediction with {model_name}: {str(e)}")
            raise
