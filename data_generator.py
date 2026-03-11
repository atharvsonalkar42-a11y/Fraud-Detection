import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

def generate_transaction_data(num_samples=10000):
    """Generate synthetic transaction data for training and testing"""
    
    data = []
    
    for i in range(num_samples):
        # Base transaction
        transaction = {
            'transaction_id': f"TXN_{100000 + i}",
            'customer_id': random.randint(1000, 9999),
            'amount': generate_amount(),
            'timestamp': generate_timestamp(),
            'merchant_id': random.randint(100, 999),
            'customer_age': random.randint(18, 80),
            'transaction_frequency': random.uniform(0.1, 10.0),
            'avg_transaction_amount': random.uniform(50, 2000)
        }
        
        # Extract time-based features
        dt = datetime.fromisoformat(transaction['timestamp'])
        transaction['hour_of_day'] = dt.hour
        transaction['day_of_week'] = dt.weekday()
        
        # Merchant risk score (some merchants are riskier)
        transaction['merchant_risk_score'] = random.uniform(0, 100)
        
        # Determine if transaction is fraudulent (about 2-3% fraud rate)
        fraud_probability = calculate_fraud_probability(transaction)
        transaction['is_fraud'] = 1 if random.random() < fraud_probability else 0
        
        # Add some correlation between features for fraud
        if transaction['is_fraud'] == 1:
            transaction = enhance_fraud_characteristics(transaction)
        
        data.append(transaction)
    
    return pd.DataFrame(data)

def generate_amount():
    """Generate realistic transaction amounts"""
    # Most transactions are small, few are large
    amount_distribution = random.choices(
        [random.uniform(1, 100), random.uniform(100, 500), random.uniform(500, 2000), random.uniform(2000, 10000)],
        weights=[0.6, 0.25, 0.12, 0.03]
    )[0]
    return round(amount_distribution, 2)

def generate_timestamp():
    """Generate random timestamp within last 30 days"""
    days_ago = random.randint(0, 30)
    hours_ago = random.randint(0, 23)
    minutes_ago = random.randint(0, 59)
    
    timestamp = datetime.now() - timedelta(days=days_ago, hours=hours_ago, minutes=minutes_ago)
    return timestamp.isoformat()

def calculate_fraud_probability(transaction):
    """Calculate base probability of fraud based on transaction characteristics"""
    base_prob = 0.02  # 2% base fraud rate
    
    # Higher amounts have higher fraud probability
    if transaction['amount'] > 5000:
        base_prob += 0.15
    elif transaction['amount'] > 1000:
        base_prob += 0.08
    elif transaction['amount'] > 500:
        base_prob += 0.04
    
    # Unusual hours have higher fraud probability
    if transaction['hour_of_day'] < 6 or transaction['hour_of_day'] > 22:
        base_prob += 0.10
    
    # Risky merchants
    if transaction['merchant_risk_score'] > 80:
        base_prob += 0.12
    elif transaction['merchant_risk_score'] > 60:
        base_prob += 0.06
    
    # High transaction frequency
    if transaction['transaction_frequency'] > 8:
        base_prob += 0.08
    
    # Very young or very old customers (sometimes targeted)
    if transaction['customer_age'] < 25 or transaction['customer_age'] > 70:
        base_prob += 0.03
    
    return min(base_prob, 0.8)  # Cap at 80%

def enhance_fraud_characteristics(transaction):
    """Enhance fraudulent characteristics for realistic fraud patterns"""
    
    # Fraud patterns
    fraud_patterns = [
        # High amount, unusual time
        lambda: {
            'amount': random.uniform(2000, 8000),
            'hour_of_day': random.choice([2, 3, 4, 5, 23, 0, 1])
        },
        # Very high frequency
        lambda: {
            'transaction_frequency': random.uniform(8, 15),
            'amount': random.uniform(100, 500)
        },
        # Risky merchant with high amount
        lambda: {
            'merchant_risk_score': random.uniform(75, 100),
            'amount': random.uniform(1000, 5000)
        },
        # Amount significantly higher than average
        lambda: {
            'amount': transaction['avg_transaction_amount'] * random.uniform(5, 15),
            'transaction_frequency': random.uniform(0.1, 2)
        }
    ]
    
    # Apply a random fraud pattern
    pattern = random.choice(fraud_patterns)()
    transaction.update(pattern)
    
    return transaction

def generate_realtime_transaction():
    """Generate a single transaction for real-time monitoring"""
    return generate_transaction_data(1).iloc[0].to_dict()

if __name__ == "__main__":
    # Generate sample data
    print("Generating sample transaction data...")
    df = generate_transaction_data(1000)
    
    print(f"Generated {len(df)} transactions")
    print(f"Fraud rate: {df['is_fraud'].mean() * 100:.2f}%")
    print("\nSample data:")
    print(df.head())
    
    # Save to CSV for inspection
    df.to_csv('sample_transactions.csv', index=False)
    print("\nData saved to sample_transactions.csv")
