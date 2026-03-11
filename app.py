from flask import Flask, jsonify, request, render_template
from flask_cors import CORS
import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, precision_score, recall_score
import pickle
import datetime
import random
from data_generator import generate_transaction_data
from anomaly_detector import AnomalyDetector

app = Flask(__name__)
CORS(app)

# Initialize ML components
model = None
scaler = None
anomaly_detector = None

# Global data storage
transactions_data = []
model_performance = {}

def initialize_model():
    """Initialize and train the Random Forest model"""
    global model, scaler, anomaly_detector
    
    # Generate synthetic training data
    print("Generating training data...")
    df = generate_transaction_data(10000)
    
    # Prepare features
    feature_columns = ['amount', 'hour_of_day', 'day_of_week', 'merchant_risk_score', 
                     'customer_age', 'transaction_frequency', 'avg_transaction_amount']
    
    X = df[feature_columns]
    y = df['is_fraud']
    
    # Split data
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    # Scale features
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)
    
    # Train Random Forest model
    model = RandomForestClassifier(n_estimators=100, random_state=42, max_depth=10)
    model.fit(X_train_scaled, y_train)
    
    # Calculate performance metrics
    y_pred = model.predict(X_test_scaled)
    model_performance = {
        'accuracy': accuracy_score(y_test, y_pred) * 100,
        'precision': precision_score(y_test, y_pred) * 100,
        'recall': recall_score(y_test, y_pred) * 100
    }
    
    # Initialize anomaly detector
    anomaly_detector = AnomalyDetector()
    anomaly_detector.fit(X_train)
    
    # Store some sample transactions
    global transactions_data
    transactions_data = df.to_dict('records')[:1000]
    
    print(f"Model trained successfully! Accuracy: {model_performance['accuracy']:.2f}%")
    
    # Save model and scaler
    with open('fraud_model.pkl', 'wb') as f:
        pickle.dump(model, f)
    with open('scaler.pkl', 'wb') as f:
        pickle.dump(scaler, f)

def predict_fraud(transaction_features):
    """Predict if a transaction is fraudulent"""
    if model is None or scaler is None:
        initialize_model()
    
    # Prepare features in correct order
    feature_columns = ['amount', 'hour_of_day', 'day_of_week', 'merchant_risk_score', 
                     'customer_age', 'transaction_frequency', 'avg_transaction_amount']
    
    features = np.array([transaction_features[col] for col in feature_columns]).reshape(1, -1)
    features_scaled = scaler.transform(features)
    
    # Get prediction and probability
    prediction = model.predict(features_scaled)[0]
    probability = model.predict_proba(features_scaled)[0][1]  # Probability of fraud
    
    return {
        'is_fraud': bool(prediction),
        'fraud_probability': float(probability),
        'risk_score': int(probability * 100)
    }

def detect_anomaly(transaction_features):
    """Detect if a transaction is anomalous"""
    if anomaly_detector is None:
        initialize_model()
    
    feature_columns = ['amount', 'hour_of_day', 'day_of_week', 'merchant_risk_score', 
                     'customer_age', 'transaction_frequency', 'avg_transaction_amount']
    
    features = np.array([transaction_features[col] for col in feature_columns])
    is_anomaly = anomaly_detector.detect(features)
    
    return {
        'is_anomaly': is_anomaly,
        'anomaly_score': anomaly_detector.get_anomaly_score(features)
    }

# API Routes
@app.route('/')
def index():
    """Serve the main dashboard"""
    return render_template('index.html')

@app.route('/api/dashboard/stats')
def get_dashboard_stats():
    """Get dashboard statistics"""
    if not transactions_data:
        initialize_model()
    
    total_transactions = len(transactions_data)
    fraud_transactions = sum(1 for t in transactions_data if t['is_fraud'] == 1)
    fraud_rate = (fraud_transactions / total_transactions * 100) if total_transactions > 0 else 0
    
    # Generate some high-risk alerts
    high_risk_alerts = random.randint(40, 50)
    
    return jsonify({
        'total_transactions': total_transactions,
        'fraudulent_transactions': fraud_transactions,
        'fraud_rate': round(fraud_rate, 1),
        'high_risk_alerts': high_risk_alerts,
        'total_amount': sum(t['amount'] for t in transactions_data)
    })

@app.route('/api/predict', methods=['POST'])
def predict_transaction():
    """Predict fraud for a single transaction"""
    try:
        data = request.get_json()
        
        # Extract features
        transaction_features = {
            'amount': float(data.get('amount', 0)),
            'hour_of_day': int(data.get('hour_of_day', datetime.datetime.now().hour)),
            'day_of_week': int(data.get('day_of_week', datetime.datetime.now().weekday())),
            'merchant_risk_score': float(data.get('merchant_risk_score', random.uniform(0, 100))),
            'customer_age': int(data.get('customer_age', random.randint(18, 80))),
            'transaction_frequency': float(data.get('transaction_frequency', random.uniform(0, 10))),
            'avg_transaction_amount': float(data.get('avg_transaction_amount', random.uniform(50, 1000)))
        }
        
        # Get fraud prediction
        fraud_result = predict_fraud(transaction_features)
        
        # Get anomaly detection
        anomaly_result = detect_anomaly(transaction_features)
        
        return jsonify({
            'transaction_id': data.get('transaction_id', f"TXN_{random.randint(100000, 999999)}"),
            'fraud_prediction': fraud_result,
            'anomaly_detection': anomaly_result,
            'timestamp': datetime.datetime.now().isoformat(),
            'status': 'flagged' if fraud_result['is_fraud'] or anomaly_result['is_anomaly'] else 'approved'
        })
        
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/transactions')
def get_transactions():
    """Get recent transactions with fraud predictions"""
    if not transactions_data:
        initialize_model()
    
    # Get recent transactions
    recent_transactions = transactions_data[-100:]
    
    # Add predictions
    for transaction in recent_transactions:
        features = {k: transaction[k] for k in ['amount', 'hour_of_day', 'day_of_week', 
                                                  'merchant_risk_score', 'customer_age', 
                                                  'transaction_frequency', 'avg_transaction_amount']}
        prediction = predict_fraud(features)
        transaction.update(prediction)
    
    return jsonify(recent_transactions)

@app.route('/api/risk-customers')
def get_risk_customers():
    """Get high-risk customers"""
    if not transactions_data:
        initialize_model()
    
    # Aggregate by customer
    customer_risks = {}
    for transaction in transactions_data:
        customer_id = transaction['customer_id']
        if customer_id not in customer_risks:
            customer_risks[customer_id] = {
                'customer_id': customer_id,
                'name': f"Customer {customer_id}",
                'total_amount': 0,
                'fraud_count': 0,
                'transaction_count': 0
            }
        
        customer_risks[customer_id]['total_amount'] += transaction['amount']
        customer_risks[customer_id]['transaction_count'] += 1
        if transaction['is_fraud'] == 1:
            customer_risks[customer_id]['fraud_count'] += 1
    
    # Calculate risk scores and sort
    risk_customers = []
    for customer_data in customer_risks.values():
        fraud_ratio = customer_data['fraud_count'] / customer_data['transaction_count']
        risk_score = min(100, fraud_ratio * 100 + random.uniform(0, 20))
        
        risk_customers.append({
            'user_id': f"U{customer_data['customer_id']}",
            'name': customer_data['name'],
            'risk_score': int(risk_score),
            'fraud_amount': customer_data['total_amount'] * fraud_ratio
        })
    
    # Sort by risk score and return top 10
    risk_customers.sort(key=lambda x: x['risk_score'], reverse=True)
    return jsonify(risk_customers[:10])

@app.route('/api/model/performance')
def get_model_performance():
    """Get model performance metrics"""
    if not model_performance:
        initialize_model()
    
    return jsonify(model_performance)

@app.route('/api/anomalies')
def get_anomalies():
    """Get recent anomalies"""
    if not transactions_data:
        initialize_model()
    
    # Detect anomalies in recent transactions
    recent_transactions = transactions_data[-50:]
    anomalies = []
    
    for transaction in recent_transactions:
        features = {k: transaction[k] for k in ['amount', 'hour_of_day', 'day_of_week', 
                                                  'merchant_risk_score', 'customer_age', 
                                                  'transaction_frequency', 'avg_transaction_amount']}
        anomaly_result = detect_anomaly(features)
        
        if anomaly_result['is_anomaly']:
            anomalies.append({
                'type': 'Anomaly Detected',
                'description': f"Unusual pattern detected (Score: {anomaly_result['anomaly_score']:.2f})",
                'severity': 'high' if anomaly_result['anomaly_score'] > 0.8 else 'medium',
                'time': f"{random.randint(1, 30)} mins ago",
                'transaction_id': transaction.get('transaction_id', f"TXN_{random.randint(100000, 999999)}")
            })
    
    return jsonify(anomalies[:10])

@app.route('/api/real-time/transaction')
def generate_real_time_transaction():
    """Generate a real-time transaction for monitoring"""
    # Generate random transaction
    transaction = generate_transaction_data(1).iloc[0].to_dict()
    
    # Get prediction
    features = {k: transaction[k] for k in ['amount', 'hour_of_day', 'day_of_week', 
                                              'merchant_risk_score', 'customer_age', 
                                              'transaction_frequency', 'avg_transaction_amount']}
    prediction = predict_fraud(features)
    
    transaction.update(prediction)
    transaction['merchant'] = random.choice(['Amazon', 'Best Buy', 'Walmart', 'Target', 'Unknown Merchant'])
    transaction['timestamp'] = datetime.datetime.now().isoformat()
    
    return jsonify(transaction)

if __name__ == '__main__':
    print("Initializing Fraud Detection System...")
    initialize_model()
    print("Starting Flask server...")
    app.run(debug=True, host='0.0.0.0', port=5000)
