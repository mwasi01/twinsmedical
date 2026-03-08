"""
RENDER BRIDGE APP - Receives broadcasts from local clinic server
Deploy this on Render.com
"""

from flask import Flask, request, jsonify, render_template_string
from flask_cors import CORS
from datetime import datetime
import json
import os
import time

app = Flask(__name__)
CORS(app)

# Store the latest broadcast from local server
latest_broadcast = {
    'data': None,
    'timestamp': None,
    'server_ip': None,
    'status': 'offline'
}

# API key for authentication (set this in Render environment variables)
API_KEY = os.environ.get('SYNC_API_KEY', 'your-secure-key-here')

@app.route('/')
def index():
    """Redirect to web dashboard"""
    return render_template_string('''
        <html>
        <head><title>Clinic Bridge</title></head>
        <body style="font-family: Arial; text-align: center; padding: 50px;">
            <h1>🏥 Clinic Management Bridge</h1>
            <p>Connected to local server: 
               <strong style="color: {{ 'green' if status == 'online' else 'red' }}">
               {{ status }}</strong>
            </p>
            <p>Last update: {{ timestamp or 'Never' }}</p>
            <p><a href="/web/dashboard">View Live Dashboard</a></p>
            <p><a href="/status">Server Status</a></p>
        </body>
        </html>
    ''', status=latest_broadcast.get('status', 'offline'),
         timestamp=latest_broadcast.get('timestamp'))

@app.route('/sync', methods=['POST'])
def sync_data():
    """Receive data from local clinic server"""
    global latest_broadcast
    
    # Verify API key
    data = request.json
    if data.get('api_key') != API_KEY:
        return jsonify({'error': 'Unauthorized'}), 401
    
    # Update broadcast data
    latest_broadcast = {
        'data': data.get('data'),
        'timestamp': data.get('timestamp'),
        'server_ip': data.get('server_ip'),
        'status': 'online',
        'last_sync': datetime.now().isoformat()
    }
    
    return jsonify({
        'status': 'success',
        'message': 'Data received',
        'received_at': datetime.now().isoformat()
    })

@app.route('/web/dashboard')
def web_dashboard():
    """Web dashboard showing live data from local server"""
    if not latest_broadcast['data']:
        return render_template_string('''
            <html>
            <head><title>Waiting for connection...</title></head>
            <body style="font-family: Arial; text-align: center; padding: 50px;">
                <h1>⏳ Waiting for local server connection...</h1>
                <p>The clinic server is not broadcasting yet.</p>
                <meta http-equiv="refresh" content="5">
            </body>
            </html>
        ''')
    
    data = latest_broadcast['data']
    patients = data.get('patients', {})
    waiting_room = data.get('waiting_room', [])
    in_consultation = data.get('in_consultation', {})
    completed = data.get('completed', [])
    clinicians = data.get('clinicians', {})
    
    return render_template_string(WEB_DASHBOARD_HTML,
                                patients=patients,
                                waiting_room=waiting_room,
                                waiting_count=len(waiting_room),
                                in_consultation=in_consultation,
                                consultation_count=len(in_consultation),
                                completed=completed,
                                completed_today=sum(1 for c in completed if 
                                    datetime.fromisoformat(c['completion_time']).date() == datetime.now().date()),
                                total_patients=len(patients),
                                clinicians=clinicians,
                                server_ip=latest_broadcast.get('server_ip', 'Unknown'),
                                current_time=datetime.now().strftime("%H:%M:%S"),
                                last_sync=latest_broadcast.get('timestamp', 'Unknown'))

@app.route('/status')
def status():
    """Get bridge status"""
    return jsonify({
        'bridge_status': 'online',
        'local_server': latest_broadcast.get('status', 'offline'),
        'last_sync': latest_broadcast.get('timestamp'),
        'data_size': len(str(latest_broadcast.get('data', {}))) if latest_broadcast['data'] else 0
    })

@app.route('/api/data')
def get_data():
    """API endpoint for web clients"""
    return jsonify({
        'status': 'success',
        'data': latest_broadcast.get('data'),
        'timestamp': latest_broadcast.get('timestamp'),
        'server': latest_broadcast.get('server_ip')
    })

# Web Dashboard HTML template
WEB_DASHBOARD_HTML = '''
<!DOCTYPE html>
<html>
<head>
    <title>🏥 Clinic Live Dashboard</title>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <meta http-equiv="refresh" content="10">
    <style>
        body {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            font-family: 'Segoe UI', sans-serif;
            padding: 20px;
            color: #333;
        }
        .container { max-width: 1400px; margin: 0 auto; }
        header {
            background: white;
            padding: 25px;
            border-radius: 15px;
            margin-bottom: 25px;
            text-align: center;
        }
        h1 { color: #2c3e50; font-size: 2.5rem; }
        .live-badge {
            background: #e74c3c;
            color: white;
            padding: 5px 15px;
            border-radius: 20px;
            display: inline-block;
            animation: pulse 2s infinite;
        }
        @keyframes pulse {
            0% { opacity: 1; }
            50% { opacity: 0.7; }
            100% { opacity: 1; }
        }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 20px;
            margin-bottom: 25px;
        }
        .stat-card {
            background: white;
            padding: 20px;
            border-radius: 10px;
            text-align: center;
        }
        .stat-number {
            font-size: 2.5rem;
            font-weight: bold;
            color: #667eea;
        }
        .dashboard-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 25px;
        }
        .card {
            background: white;
            padding: 25px;
            border-radius: 15px;
        }
        .patient-list { max-height: 500px; overflow-y: auto; }
        .patient-item {
            background: #f8f9fa;
            padding: 15px;
            margin: 10px 0;
            border-radius: 8px;
            border-left: 4px solid;
        }
        .patient-item.waiting { border-left-color: #f39c12; }
        .patient-item.consultation { border-left-color: #3498db; }
        .patient-item.completed { border-left-color: #2ecc71; }
        .connection-info {
            background: #f8f9fa;
            padding: 15px;
            border-radius: 10px;
            margin-top: 20px;
        }
        .refresh-info {
            text-align: center;
            color: white;
            margin-top: 20px;
        }
    </style>
</head>
<body>
    <div class="container">
        <header>
            <h1>🏥 Clinic Live Broadcast</h1>
            <span class="live-badge">🔴 LIVE</span>
            <p style="color: #7f8c8d;">Broadcasting from: {{ server_ip }}</p>
            <p>Last update: {{ current_time }}</p>
        </header>
        
        <div class="stats-grid">
            <div class="stat-card">
                <div class="stat-number">{{ waiting_count }}</div>
                <div>Waiting</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{{ consultation_count }}</div>
                <div>In Consultation</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{{ completed_today }}</div>
                <div>Completed Today</div>
            </div>
            <div class="stat-card">
                <div class="stat-number">{{ total_patients }}</div>
                <div>Total Patients</div>
            </div>
        </div>
        
        <div class="dashboard-grid">
            <!-- Waiting Room -->
            <div class="card">
                <h3>⏳ Waiting Room ({{ waiting_count }})</h3>
                <div class="patient-list">
                    {% for patient_id in waiting_room %}
                        {% if patient_id in patients %}
                            {% set p = patients[patient_id] %}
                            <div class="patient-item waiting">
                                <div class="patient-name">{{ p.name }} ({{ p.age }})</div>
                                <div>💉 {{ p.complaint }}</div>
                            </div>
                        {% endif %}
                    {% endfor %}
                </div>
            </div>
            
            <!-- In Consultation -->
            <div class="card">
                <h3>👨‍⚕️ In Consultation ({{ consultation_count }})</h3>
                <div class="patient-list">
                    {% for patient_id, clinician_name in in_consultation.items() %}
                        {% if patient_id in patients %}
                            {% set p = patients[patient_id] %}
                            <div class="patient-item consultation">
                                <div class="patient-name">{{ p.name }}</div>
                                <div>Dr. {{ clinician_name }}</div>
                            </div>
                        {% endif %}
                    {% endfor %}
                </div>
            </div>
        </div>
        
        <div class="connection-info">
            <p><strong>Live from:</strong> {{ server_ip }} (Clinic Server)</p>
            <p><strong>Last sync:</strong> {{ last_sync }}</p>
            <p><strong>Auto-refresh:</strong> Every 10 seconds</p>
        </div>
        
        <div class="refresh-info">
            🔄 Dashboard auto-updates every 10 seconds
        </div>
    </div>
</body>
</html>
'''

if __name__ == '__main__':
    port = int(os.environ.get('PORT', 5000))
    app.run(host='0.0.0.0', port=port)
