import numpy as np
from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
import pandas as pd

class AnomalyDetector:
    """AI-powered anomaly detection for fraud prevention"""
    
    def __init__(self, contamination=0.1):
        self.contamination = contamination
        self.isolation_forest = None
        self.scaler = None
        self.pca = None
        self.is_fitted = False
        
    def fit(self, X):
        """Train the anomaly detection model"""
        # Convert to DataFrame if it's a dict
        if isinstance(X, dict):
            X = pd.DataFrame([X])
        elif isinstance(X, list):
            X = pd.DataFrame(X)
        
        # Scale the features
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X)
        
        # Apply PCA for dimensionality reduction (optional but helps with high-dimensional data)
        if X_scaled.shape[1] > 3:
            self.pca = PCA(n_components=min(3, X_scaled.shape[1]))
            X_scaled = self.pca.fit_transform(X_scaled)
        
        # Train Isolation Forest
        self.isolation_forest = IsolationForest(
            contamination=self.contamination,
            random_state=42,
            n_estimators=100
        )
        self.isolation_forest.fit(X_scaled)
        self.is_fitted = True
        
    def detect(self, transaction_features):
        """Detect if a transaction is anomalous"""
        if not self.is_fitted:
            raise ValueError("Model must be fitted before detection")
        
        # Convert to array if needed
        if isinstance(transaction_features, dict):
            features = np.array([transaction_features[k] for k in sorted(transaction_features.keys())]).reshape(1, -1)
        else:
            features = np.array(transaction_features).reshape(1, -1)
        
        # Scale features
        features_scaled = self.scaler.transform(features)
        
        # Apply PCA if it was used during fitting
        if self.pca is not None:
            features_scaled = self.pca.transform(features_scaled)
        
        # Predict anomaly (-1 for anomaly, 1 for normal)
        prediction = self.isolation_forest.predict(features_scaled)[0]
        
        return prediction == -1
    
    def get_anomaly_score(self, transaction_features):
        """Get anomaly score (lower means more anomalous)"""
        if not self.is_fitted:
            raise ValueError("Model must be fitted before scoring")
        
        # Convert to array if needed
        if isinstance(transaction_features, dict):
            features = np.array([transaction_features[k] for k in sorted(transaction_features.keys())]).reshape(1, -1)
        else:
            features = np.array(transaction_features).reshape(1, -1)
        
        # Scale features
        features_scaled = self.scaler.transform(features)
        
        # Apply PCA if it was used during fitting
        if self.pca is not None:
            features_scaled = self.pca.transform(features_scaled)
        
        # Get anomaly score
        score = self.isolation_forest.decision_function(features_scaled)[0]
        
        # Convert to 0-1 scale (where 1 is most anomalous)
        normalized_score = 1 - (score + 0.5)  # Isolation Forest scores are typically around -0.5 to 0.5
        normalized_score = max(0, min(1, normalized_score))
        
        return normalized_score
    
    def explain_anomaly(self, transaction_features):
        """Provide explanation for why a transaction is considered anomalous"""
        if not self.is_fitted:
            raise ValueError("Model must be fitted before explanation")
        
        anomaly_score = self.get_anomaly_score(transaction_features)
        
        explanations = []
        
        # Check for specific anomaly patterns
        if isinstance(transaction_features, dict):
            # High amount anomaly
            if transaction_features.get('amount', 0) > 5000:
                explanations.append("Unusually high transaction amount")
            
            # Unusual time anomaly
            hour = transaction_features.get('hour_of_day', 12)
            if hour < 6 or hour > 22:
                explanations.append("Transaction at unusual hour")
            
            # High frequency anomaly
            if transaction_features.get('transaction_frequency', 0) > 8:
                explanations.append("High transaction frequency")
            
            # Risky merchant anomaly
            if transaction_features.get('merchant_risk_score', 0) > 80:
                explanations.append("High-risk merchant")
            
            # Amount vs average mismatch
            amount = transaction_features.get('amount', 0)
            avg_amount = transaction_features.get('avg_transaction_amount', 0)
            if avg_amount > 0 and amount > avg_amount * 5:
                explanations.append("Amount significantly higher than customer average")
        
        if not explanations:
            explanations.append("Unusual pattern detected in transaction features")
        
        return {
            'anomaly_score': anomaly_score,
            'is_anomaly': anomaly_score > 0.7,
            'explanations': explanations,
            'severity': 'high' if anomaly_score > 0.8 else 'medium' if anomaly_score > 0.6 else 'low'
        }

class RealTimeAnomalyDetector:
    """Real-time anomaly detection with streaming capabilities"""
    
    def __init__(self, window_size=100, threshold=0.7):
        self.window_size = window_size
        self.threshold = threshold
        self.transaction_history = []
        self.anomaly_detector = AnomalyDetector()
        self.is_initialized = False
        
    def add_transaction(self, transaction_features):
        """Add a new transaction and update the model if needed"""
        self.transaction_history.append(transaction_features)
        
        # Keep only recent transactions
        if len(self.transaction_history) > self.window_size:
            self.transaction_history = self.transaction_history[-self.window_size:]
        
        # Re-train model periodically
        if len(self.transaction_history) >= 50 and len(self.transaction_history) % 20 == 0:
            self.anomaly_detector.fit(self.transaction_history)
            self.is_initialized = True
        
        # Detect anomaly if model is ready
        if self.is_initialized:
            return self.anomaly_detector.detect(transaction_features)
        else:
            # Simple rule-based detection before model is ready
            return self._simple_anomaly_check(transaction_features)
    
    def _simple_anomaly_check(self, transaction_features):
        """Simple rule-based anomaly detection before model is trained"""
        if isinstance(transaction_features, dict):
            # Simple threshold-based checks
            amount = transaction_features.get('amount', 0)
            hour = transaction_features.get('hour_of_day', 12)
            
            if amount > 10000:  # Very high amount
                return True
            if hour < 3 or hour > 23:  # Very unusual hour
                return True
        
        return False

# Utility function to create anomaly detector with default settings
def create_anomaly_detector():
    """Create and return a configured anomaly detector"""
    return AnomalyDetector(contamination=0.05)  # 5% expected anomaly rate

if __name__ == "__main__":
    # Test the anomaly detector
    print("Testing Anomaly Detector...")
    
    # Create sample data
    np.random.seed(42)
    normal_data = np.random.normal(0, 1, (1000, 5))  # Normal transactions
    anomaly_data = np.random.normal(5, 1, (50, 5))    # Anomalous transactions
    
    # Combine data
    X = np.vstack([normal_data, anomaly_data])
    
    # Create and fit detector
    detector = AnomalyDetector(contamination=0.05)
    detector.fit(X)
    
    # Test on some samples
    test_normal = np.random.normal(0, 1, (5, 5))
    test_anomaly = np.random.normal(5, 1, (5, 5))
    
    print("Normal samples detection:")
    for i, sample in enumerate(test_normal):
        is_anomaly = detector.detect(sample)
        score = detector.get_anomaly_score(sample)
        print(f"Sample {i+1}: Anomaly={is_anomaly}, Score={score:.3f}")
    
    print("\nAnomalous samples detection:")
    for i, sample in enumerate(test_anomaly):
        is_anomaly = detector.detect(sample)
        score = detector.get_anomaly_score(sample)
        print(f"Sample {i+1}: Anomaly={is_anomaly}, Score={score:.3f}")
