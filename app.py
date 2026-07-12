import os
import threading
from datetime import datetime, timedelta
import time
from flask import Flask, render_template, request, jsonify, redirect, url_for, session, send_file, Response
from werkzeug.utils import secure_filename
from azure.storage.blob import BlobServiceClient
import secure1

app = Flask(__name__)
app.secret_key = "super_secure_secret_key_123"
app.config['UPLOAD_FOLDER'] = 'temp_uploads'
app.permanent_session_lifetime = timedelta(minutes=15)

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# In-memory Audit Log
audit_logs = []

def log_audit(action, user, details=""):
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    audit_logs.append({
        'timestamp': timestamp,
        'action': action,
        'user': user,
        'details': details
    })
    # Keep last 50 logs
    if len(audit_logs) > 50:
        audit_logs.pop(0)

# Generate keys if they don't exist
secure1.generate_keys()

# ==========================================
# AUTHENTICATION
# ==========================================

@app.route('/')
def index():
    if 'user' in session:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Simple hardcoded authentication for the dashboard
        if username == 'admin' and password == 'admin':
            session.permanent = True
            session['user'] = username
            log_audit("LOGIN", username, "User logged in")
            return redirect(url_for('dashboard'))
        else:
            return render_template('login.html', error="Invalid Credentials")
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    user = session.get('user', 'Unknown')
    log_audit("LOGOUT", user, "User logged out")
    session.pop('user', None)
    return redirect(url_for('login'))

# ==========================================
# DASHBOARD
# ==========================================

@app.route('/dashboard')
def dashboard():
    if 'user' not in session:
        return redirect(url_for('login'))
    return render_template('dashboard.html', username=session['user'])

# ==========================================
# API ENDPOINTS
# ==========================================

@app.route('/api/records')
def get_records():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        records = secure1.get_all_records()
    except Exception as e:
        return jsonify({'error': f"Database Connection Error: {e}"}), 500
        
    # Convert tuples to list of dicts
    result = []
    for r in records:
        result.append({
            'id': r[0],
            'file_name': r[1],
            'current_hash': r[2],
            'previous_hash': r[3],
            'timestamp': str(r[4]),
            'uploaded_by': r[5],
            'case_folder': r[6] if len(r) > 6 else 'Uncategorized'
        })
    return jsonify(result)

@app.route('/api/audit')
def get_audit_logs():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    return jsonify(audit_logs[::-1]) # Return newest first

@app.route('/api/upload', methods=['POST'])
def api_upload():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    if 'file' not in request.files:
        return jsonify({'error': 'No file part'}), 400
        
    file = request.files['file']
    password = request.form.get('password')
    case_folder = request.form.get('folderName', 'Uncategorized')
    if not case_folder.strip():
        case_folder = "Uncategorized"
    
    if file.filename == '':
        return jsonify({'error': 'No selected file'}), 400
        
    if not password:
        return jsonify({'error': 'Password is required'}), 400
        
    if file:
        filename = secure_filename(file.filename)
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        
        try:
            # 1. Encrypt File
            enc_file = secure1.encrypt_file(file_path, password)
            
            # 2. Hash
            current_hash = secure1.generate_hash(enc_file)
            
            # 3. Blockchain link
            previous_hash = secure1.get_last_hash()
            
            # 4. Upload & Store
            timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            secure1.upload_to_cloud(enc_file, current_hash, previous_hash, timestamp, session['user'], case_folder)
            
            # Clean up temp files
            os.remove(file_path)
            
            log_audit("FILE UPLOAD", session['user'], f"Uploaded {filename} to {case_folder}")
            
            return jsonify({'success': True, 'message': 'File securely uploaded and stored.'})
            
        except Exception as e:
            return jsonify({'error': str(e)}), 500

# ==========================================
# NEW API ENDPOINTS (PHASE 2)
# ==========================================

@app.route('/api/stats')
def api_stats():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    
    try:
        records = secure1.get_all_records()
        db_count = len(records)
    except Exception as e:
        return jsonify({'error': f"Database Error: {e}"}), 500
    
    cloud_count = 0
    cloud_size = 0
    
    try:
        blob_service = BlobServiceClient.from_connection_string(secure1.connection_string, connection_timeout=30)
        container_client = blob_service.get_container_client(secure1.container_name)
        if container_client.exists():
            blobs = container_client.list_blobs()
            for b in blobs:
                cloud_count += 1
                cloud_size += b.size
    except Exception as e:
        print("Stats error:", e)
        
    return jsonify({
        'db_count': db_count,
        'cloud_count': cloud_count,
        'cloud_size_mb': round(cloud_size / (1024 * 1024), 2)
    })

@app.route('/api/tamper-check')
def api_tamper_check():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    records = secure1.get_all_records()
    db_files = [r[1] for r in records] # file_name is at index 1
    
    azure_files = []
    try:
        blob_service = BlobServiceClient.from_connection_string(secure1.connection_string, connection_timeout=30)
        container_client = blob_service.get_container_client(secure1.container_name)
        if container_client.exists():
            blobs = container_client.list_blobs()
            azure_files = [os.path.basename(b.name) for b in blobs]
    except Exception as e:
        return jsonify({'error': str(e)}), 500
        
    missing_in_cloud = [f for f in db_files if f not in azure_files]
    untracked_in_db = [f for f in azure_files if f not in db_files]
    
    is_tampered = len(missing_in_cloud) > 0 or len(untracked_in_db) > 0
    
    log_audit("TAMPER CHECK", session['user'], f"Tamper Status: {'TAMPERED' if is_tampered else 'CLEAN'}")
    
    return jsonify({
        'is_tampered': is_tampered,
        'missing_in_cloud': missing_in_cloud,
        'untracked_in_db': untracked_in_db
    })

@app.route('/api/cloud-files')
def api_cloud_files():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
    try:
        blob_service = BlobServiceClient.from_connection_string(secure1.connection_string, connection_timeout=30)
        container_client = blob_service.get_container_client(secure1.container_name)
        if container_client.exists():
            blobs = container_client.list_blobs()
            return jsonify({'files': [b.name for b in blobs]})
        return jsonify({'files': []})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/decrypt', methods=['POST'])
def api_decrypt():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    filename_cloud = request.form.get('filename')
    password = request.form.get('password')
    
    if not filename_cloud:
        return jsonify({'error': 'No file selected'}), 400
    if not password:
        return jsonify({'error': 'Password required'}), 400
        
    try:
        # Download blob to temp folder
        blob_service = BlobServiceClient.from_connection_string(secure1.connection_string, connection_timeout=30)
        blob_client = blob_service.get_blob_client(container=secure1.container_name, blob=filename_cloud)
        
        local_filename = secure_filename(os.path.basename(filename_cloud))
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], local_filename)
        
        with open(file_path, "wb") as download_file:
            download_file.write(blob_client.download_blob().readall())
            
        secure1.decrypt_file(file_path, password)
        decrypted_path = file_path.replace(".enc", "_decrypted")
        
        if os.path.exists(decrypted_path):
            log_audit("FILE DECRYPTED", session['user'], f"Decrypted {filename_cloud}")
            return send_file(decrypted_path, as_attachment=True)
        else:
            return jsonify({'error': 'Decryption failed (File missing)'}), 500
    except ValueError as ve:
        return jsonify({'error': 'Invalid Password / Decryption Failed'}), 400
    except Exception as e:
        return jsonify({'error': str(e)}), 500

sensor_status_msg = "Idle"

@app.route('/video_feed')
def video_feed():
    if 'user' not in session:
        return "Unauthorized", 401
        
    def generate():
        while secure1.keep_running_sensor:
            frame = secure1.current_frame
            if frame is not None:
                yield (b'--frame\r\n'
                       b'Content-Type: image/jpeg\r\n\r\n' + frame + b'\r\n')
            time.sleep(0.05)
            
    return Response(generate(), mimetype='multipart/x-mixed-replace; boundary=frame')

@app.route('/api/sensor/status')
def api_sensor_status():
    global sensor_status_msg
    return jsonify({'status': sensor_status_msg, 'is_armed': secure1.keep_running_sensor})

@app.route('/api/sensor/stop', methods=['POST'])
def api_sensor_stop():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    secure1.keep_running_sensor = False
    global sensor_status_msg
    sensor_status_msg = "Idle"
    log_audit("SENSOR STOPPED", session['user'], "Disarmed the physical sensor")
    return jsonify({'success': True, 'message': 'Sensor disarmed'})

@app.route('/api/sensor', methods=['POST'])
def api_sensor():
    if 'user' not in session:
        return jsonify({'error': 'Unauthorized'}), 401
        
    if secure1.keep_running_sensor:
        return jsonify({'error': 'Sensor is already armed'}), 400
        
    password = request.json.get('password')
    case_folder = request.json.get('folderName', 'Uncategorized')
    if not case_folder.strip():
        case_folder = "Uncategorized"
        
    if not password:
        return jsonify({'error': 'Password is required'}), 400
        
    global sensor_status_msg
    sensor_status_msg = "Armed - Waiting for Motion"
    
    current_user = session['user']
    log_audit("SENSOR ARMED", current_user, f"Armed to case folder: {case_folder}")
    
    def run_sensor():
        global sensor_status_msg
        try:
            secure1.sensor_recording_pipeline(user=current_user, password=password, case_folder=case_folder)
            sensor_status_msg = "Idle"
        except Exception as e:
            sensor_status_msg = "Error: " + str(e)
            
    thread = threading.Thread(target=run_sensor)
    thread.daemon = True
    thread.start()
    
    return jsonify({'success': True, 'message': 'Sensor armed'})

if __name__ == '__main__':
    app.run(debug=False, port=5000, threaded=True, use_reloader=False)
