// Global variables
let map;
let charts = {};
let realTimeInterval;
let isMonitoring = false;

// Initialize dashboard when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    initializeDashboard();
    updateTime();
    setInterval(updateTime, 1000);
    
    // Load data from backend
    loadBackendData();
    setInterval(loadBackendData, 10000); // Refresh every 10 seconds
});

// Load data from backend API
async function loadBackendData() {
    try {
        // Load dashboard stats
        const statsResponse = await fetch('/api/dashboard/stats');
        const stats = await statsResponse.json();
        updateDashboardStats(stats);

        // Load risk customers
        const customersResponse = await fetch('/api/risk-customers');
        const customers = await customersResponse.json();
        updateRiskCustomers(customers);

        // Load anomalies
        const anomaliesResponse = await fetch('/api/anomalies');
        const anomalies = await anomaliesResponse.json();
        updateAnomalies(anomalies);

        // Load model performance
        const performanceResponse = await fetch('/api/model/performance');
        const performance = await performanceResponse.json();
        updateModelPerformance(performance);

    } catch (error) {
        console.error('Error loading backend data:', error);
        // Fallback to static data if backend is not available
        useStaticData();
    }
}

// Update dashboard stats from backend
function updateDashboardStats(stats) {
    document.getElementById('totalTransactions').textContent = stats.total_transactions.toLocaleString();
    document.getElementById('fraudTransactions').textContent = stats.fraudulent_transactions;
    document.getElementById('fraudRate').textContent = stats.fraud_rate + '%';
    document.getElementById('highRiskAlerts').textContent = stats.high_risk_alerts;
}

// Update risk customers from backend
function updateRiskCustomers(customers) {
    const tbody = document.getElementById('riskCustomersTable');
    tbody.innerHTML = customers.map(customer => `
        <tr>
            <td>${customer.user_id}</td>
            <td>${customer.name}</td>
            <td><span class="badge ${customer.risk_score >= 90 ? 'bg-danger' : 'bg-warning'}">${customer.risk_score}</span></td>
            <td class="risk-high">$${Math.round(customer.fraud_amount).toLocaleString()}</td>
        </tr>
    `).join('');
}

// Update anomalies from backend
function updateAnomalies(anomalies) {
    const anomalyList = document.getElementById('anomalyList');
    anomalyList.innerHTML = anomalies.map(anomaly => `
        <div class="alert alert-${anomaly.severity === 'high' ? 'danger' : anomaly.severity === 'medium' ? 'warning' : 'info'} alert-dismissible fade show" role="alert">
            <strong>${anomaly.type}:</strong> ${anomaly.description}
            <br><small class="text-muted">${anomaly.time}</small>
        </div>
    `).join('');
}

// Update model performance from backend
function updateModelPerformance(performance) {
    updateGauge('accuracyGauge', performance.accuracy);
    updateGauge('precisionGauge', performance.precision);
    updateGauge('recallGauge', performance.recall);

    document.getElementById('accuracyValue').textContent = performance.accuracy.toFixed(1) + '%';
    document.getElementById('precisionValue').textContent = performance.precision.toFixed(1) + '%';
    document.getElementById('recallValue').textContent = performance.recall.toFixed(1) + '%';
}

// Fallback to static data
function useStaticData() {
    console.log('Using static data - backend not available');
    loadRiskCustomers();
    loadAnomalies();
    updateGauges();
}

// Initialize all dashboard components
function initializeDashboard() {
    initializeMap();
    initializeCharts();
}

// Update current time
function updateTime() {
    const now = new Date();
    document.getElementById('currentTime').textContent = now.toLocaleString();
}

// Initialize Leaflet map
function initializeMap() {
    map = L.map('map').setView([39.8283, -98.5795], 4);
    
    L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', {
        attribution: '© OpenStreetMap contributors'
    }).addTo(map);

    // Add sample fraud locations
    const fraudLocations = [
        {lat: 40.7128, lng: -74.0060, amount: 5800, city: "New York"},
        {lat: 34.0522, lng: -118.2437, amount: 6800, city: "Los Angeles"},
        {lat: 41.8781, lng: -87.6298, amount: 5200, city: "Chicago"},
        {lat: 29.7604, lng: -95.3698, amount: 4800, city: "Houston"},
        {lat: 33.4484, lng: -112.0740, amount: 3900, city: "Phoenix"}
    ];

    fraudLocations.forEach(location => {
        const circle = L.circle([location.lat, location.lng], {
            color: 'red',
            fillColor: '#f03',
            fillOpacity: 0.5,
            radius: 100000
        }).addTo(map);
        
        circle.bindPopup(`<strong>${location.city}</strong><br>Fraud Amount: $${location.amount.toLocaleString()}`);
    });
}

// Initialize all charts
function initializeCharts() {
    // Fraud vs Non-Fraud Pie Chart
    const pieCtx = document.getElementById('fraudPieChart').getContext('2d');
    charts.pieChart = new Chart(pieCtx, {
        type: 'doughnut',
        data: {
            labels: ['Legit', 'Fraud'],
            datasets: [{
                data: [14910, 320],
                backgroundColor: ['#10b981', '#ef4444'],
                borderWidth: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    position: 'bottom'
                }
            }
        }
    });

    // Fraud Trend Line Chart
    const trendCtx = document.getElementById('fraudTrendChart').getContext('2d');
    const dates = Array.from({length: 30}, (_, i) => {
        const date = new Date();
        date.setDate(date.getDate() - (29 - i));
        return date.toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
    });

    charts.trendChart = new Chart(trendCtx, {
        type: 'line',
        data: {
            labels: dates,
            datasets: [{
                label: 'Fraudulent Transactions',
                data: generateRandomTrendData(30, 8, 15),
                borderColor: '#ef4444',
                backgroundColor: 'rgba(239, 68, 68, 0.1)',
                tension: 0.4
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });

    // Transaction Amount Distribution Bar Chart
    const amountCtx = document.getElementById('amountDistributionChart').getContext('2d');
    charts.amountChart = new Chart(amountCtx, {
        type: 'bar',
        data: {
            labels: ['$0-$100', '$100-$500', '$500-$1k', '$1k-$5k', '$5k-$10k', '>$10k'],
            datasets: [{
                label: 'Number of Transactions',
                data: [3200, 4800, 2900, 2100, 1800, 430],
                backgroundColor: '#3b82f6'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: {
                    display: false
                }
            },
            scales: {
                y: {
                    beginAtZero: true
                }
            }
        }
    });
}

// Generate random trend data
function generateRandomTrendData(days, min, max) {
    return Array.from({length: days}, () => 
        Math.floor(Math.random() * (max - min + 1)) + min
    );
}

// Load risk customers table
function loadRiskCustomers() {
    const customers = [
        {id: 'U1023', name: 'John Smith', riskScore: 92, amount: 5800},
        {id: 'U1010', name: 'Curis Casey', riskScore: 92, amount: 6800},
        {id: 'U1027', name: 'Jihn Smith', riskScore: 91, amount: 6800},
        {id: 'U1024', name: 'Peter Walder', riskScore: 92, amount: 5800},
        {id: 'U1031', name: 'Sarah Johnson', riskScore: 89, amount: 4200}
    ];

    const tbody = document.getElementById('riskCustomersTable');
    tbody.innerHTML = customers.map(customer => `
        <tr>
            <td>${customer.id}</td>
            <td>${customer.name}</td>
            <td><span class="badge ${customer.riskScore >= 90 ? 'bg-danger' : 'bg-warning'}">${customer.riskScore}</span></td>
            <td class="risk-high">$${customer.amount.toLocaleString()}</td>
        </tr>
    `).join('');
}

// Load AI detected anomalies
function loadAnomalies() {
    const anomalies = [
        {type: 'Unusual Location', description: 'Transaction from new geographic location', severity: 'high', time: '2 mins ago'},
        {type: 'Amount Spike', description: 'Transaction 5x higher than average', severity: 'medium', time: '5 mins ago'},
        {type: 'Frequency Anomaly', description: 'Multiple transactions in short time', severity: 'high', time: '8 mins ago'},
        {type: 'Time Pattern', description: 'Transaction at unusual hour', severity: 'low', time: '12 mins ago'}
    ];

    const anomalyList = document.getElementById('anomalyList');
    anomalyList.innerHTML = anomalies.map(anomaly => `
        <div class="alert alert-${anomaly.severity === 'high' ? 'danger' : anomaly.severity === 'medium' ? 'warning' : 'info'} alert-dismissible fade show" role="alert">
            <strong>${anomaly.type}:</strong> ${anomaly.description}
            <br><small class="text-muted">${anomaly.time}</small>
        </div>
    `).join('');
}

// Update performance gauges
function updateGauges() {
    const accuracy = 97.5;
    const precision = 94.8;
    const recall = 96.2;

    updateGauge('accuracyGauge', accuracy);
    updateGauge('precisionGauge', precision);
    updateGauge('recallGauge', recall);

    document.getElementById('accuracyValue').textContent = accuracy + '%';
    document.getElementById('precisionValue').textContent = precision + '%';
    document.getElementById('recallValue').textContent = recall + '%';
}

// Update individual gauge
function updateGauge(gaugeId, value) {
    const gauge = document.getElementById(gaugeId);
    const rotation = (value / 100) * 180 - 90;
    gauge.style.transform = `rotate(${rotation}deg)`;
}

// Real-time monitoring functions
async function startRealTimeMonitoring() {
    if (isMonitoring) return;
    
    isMonitoring = true;
    realTimeInterval = setInterval(async () => {
        await generateRealTimeTransaction();
    }, 3000);
    
    showNotification('Real-time monitoring started', 'success');
}

function stopRealTimeMonitoring() {
    if (!isMonitoring) return;
    
    isMonitoring = false;
    clearInterval(realTimeInterval);
    showNotification('Real-time monitoring stopped', 'warning');
}

async function generateRealTimeTransaction() {
    try {
        const response = await fetch('/api/real-time/transaction');
        const transaction = await response.json();
        
        const container = document.getElementById('realTimeTransactions');
        
        const status = transaction.fraud_prediction?.is_fraud ? 'fraud' : 
                      transaction.anomaly_detection?.is_anomaly ? 'review' : 'legit';
        
        const risk = transaction.fraud_prediction?.risk_score || 0;
        
        const transactionHtml = `
            <div class="alert alert-${status === 'fraud' ? 'danger' : status === 'review' ? 'warning' : 'success'} alert-dismissible fade show mb-2" role="alert">
                <div class="d-flex justify-content-between align-items-center">
                    <div>
                        <strong>$${transaction.amount?.toFixed(2) || '0.00'}</strong> - ${transaction.merchant || 'Unknown'}
                        <br><small>Risk Score: ${risk}%</small>
                    </div>
                    <span class="badge bg-${status === 'fraud' ? 'danger' : status === 'review' ? 'warning' : 'success'}">${status.toUpperCase()}</span>
                </div>
            </div>
        `;
        
        container.insertAdjacentHTML('afterbegin', transactionHtml);
        
        // Keep only last 5 transactions
        const alerts = container.querySelectorAll('.alert');
        if (alerts.length > 5) {
            alerts[alerts.length - 1].remove();
        }
    } catch (error) {
        console.error('Error generating real-time transaction:', error);
        // Fallback to static generation
        generateStaticRealTimeTransaction();
    }
}

// Fallback static real-time transaction generation
function generateStaticRealTimeTransaction() {
    const transactions = [
        {amount: 250, merchant: 'Amazon', status: 'legit', risk: 12},
        {amount: 1200, merchant: 'Best Buy', status: 'review', risk: 65},
        {amount: 4800, merchant: 'Unknown Merchant', status: 'fraud', risk: 89},
        {amount: 75, merchant: 'Starbucks', status: 'legit', risk: 8},
        {amount: 3500, merchant: 'Electronics Store', status: 'review', risk: 72}
    ];

    const transaction = transactions[Math.floor(Math.random() * transactions.length)];
    const container = document.getElementById('realTimeTransactions');
    
    const transactionHtml = `
        <div class="alert alert-${transaction.status === 'fraud' ? 'danger' : transaction.status === 'review' ? 'warning' : 'success'} alert-dismissible fade show mb-2" role="alert">
            <div class="d-flex justify-content-between align-items-center">
                <div>
                    <strong>$${transaction.amount}</strong> - ${transaction.merchant}
                    <br><small>Risk Score: ${transaction.risk}%</small>
                </div>
                <span class="badge bg-${transaction.status === 'fraud' ? 'danger' : transaction.status === 'review' ? 'warning' : 'success'}">${transaction.status.toUpperCase()}</span>
            </div>
        </div>
    `;
    
    container.insertAdjacentHTML('afterbegin', transactionHtml);
    
    // Keep only last 5 transactions
    const alerts = container.querySelectorAll('.alert');
    if (alerts.length > 5) {
        alerts[alerts.length - 1].remove();
    }
}

// Show notification
function showNotification(message, type) {
    const notification = document.createElement('div');
    notification.className = `alert alert-${type} alert-dismissible fade show position-fixed top-0 end-0 m-3`;
    notification.style.zIndex = '9999';
    notification.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    document.body.appendChild(notification);
    
    setTimeout(() => {
        notification.remove();
    }, 3000);
}

// Simulate real-time updates
setInterval(() => {
    // Update KPIs with small random changes
    const totalTrans = parseInt(document.getElementById('totalTransactions').textContent.replace(',', ''));
    const fraudTrans = parseInt(document.getElementById('fraudTransactions').textContent);
    const alerts = parseInt(document.getElementById('highRiskAlerts').textContent);
    
    document.getElementById('totalTransactions').textContent = (totalTrans + Math.floor(Math.random() * 5)).toLocaleString();
    
    if (Math.random() > 0.7) {
        document.getElementById('fraudTransactions').textContent = fraudTrans + 1;
        document.getElementById('highRiskAlerts').textContent = alerts + Math.floor(Math.random() * 3);
    }
    
    // Update fraud rate
    const newTotal = parseInt(document.getElementById('totalTransactions').textContent.replace(',', ''));
    const newFraud = parseInt(document.getElementById('fraudTransactions').textContent);
    const rate = ((newFraud / newTotal) * 100).toFixed(1);
    document.getElementById('fraudRate').textContent = rate + '%';
}, 10000);
