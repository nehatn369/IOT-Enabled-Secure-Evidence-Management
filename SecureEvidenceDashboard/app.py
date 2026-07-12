import os
import sys
import time
import tempfile
import uuid
from datetime import datetime, timedelta
from functools import wraps
from urllib.parse import unquote

# Allow secure1 import from workspace root
ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import secure1
import mysql.connector
from azure.storage.blob import BlobServiceClient
from flask import (
    Flask,
    render_template,
    redirect,
    url_for,
    request,
    flash,
    session,
    send_file,
    jsonify,
)
from flask_bcrypt import Bcrypt
from flask_login import (
    LoginManager,
    UserMixin,
    login_user,
    logout_user,
    login_required,
    current_user,
)
from flask_wtf import FlaskForm, CSRFProtect
from werkzeug.utils import secure_filename
from wtforms import (
    StringField,
    PasswordField,
    BooleanField,
    SubmitField,
    TextAreaField,
    FileField,
    SelectField,
    HiddenField,
)
from wtforms.validators import DataRequired, Length, Email, EqualTo, Optional

# Configuration
DB_CONFIG = {
    'host': os.getenv('DB_HOST', 'localhost'),
    'user': os.getenv('DB_USER', 'root'),
    'password': os.getenv('DB_PASSWORD', 'neha123'),
    'database': os.getenv('DB_NAME', 'evidence_db'),
    'charset': 'utf8mb4',
    'use_unicode': True,
}

UPLOAD_FOLDER = os.path.join(os.path.dirname(__file__), 'uploads')
if not os.path.exists(UPLOAD_FOLDER):
    os.makedirs(UPLOAD_FOLDER, exist_ok=True)

ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'pdf', 'doc', 'docx', 'jpg', 'jpeg', 'png', 'enc'}
MAX_LOGIN_ATTEMPTS = 5
LOGIN_BLOCK_SECONDS = 300
SESSION_TIMEOUT_SECONDS = 900

app = Flask(__name__, template_folder='templates', static_folder='static')
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dashboard-secret-key')
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SECURE'] = os.getenv('FLASK_ENV', 'production') == 'production'
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(seconds=SESSION_TIMEOUT_SECONDS)
app.config['WTF_CSRF_TIME_LIMIT'] = None
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message_category = 'warning'
csrf = CSRFProtect(app)

login_attempts = {}


class AppUser(UserMixin):
    def __init__(self, user_id, username, password_hash, role, is_active):
        self.id = user_id
        self.username = username
        self.password_hash = password_hash
        self.role = role
        self.is_active = bool(is_active)

    @property
    def is_authenticated(self):
        return True

    @property
    def is_active_user(self):
        return self.is_active

    @staticmethod
    def from_row(row):
        if not row:
            return None
        return AppUser(
            user_id=row['id'],
            username=row['username'],
            password_hash=row['password_hash'],
            role=row['role'],
            is_active=row.get('is_active', 1),
        )

    @staticmethod
    def get_by_id(user_id):
        row = query_db('SELECT * FROM users WHERE id = %s', (user_id,), fetchone=True)
        return AppUser.from_row(row)

    @staticmethod
    def get_by_username(username):
        row = query_db('SELECT * FROM users WHERE username = %s', (username,), fetchone=True)
        return AppUser.from_row(row)

    @staticmethod
    def list_all():
        return query_db('SELECT * FROM users ORDER BY created_at DESC')

    @staticmethod
    def create(username, password, role='investigator'):
        password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
        query_db(
            'INSERT INTO users (username, password_hash, role, is_active) VALUES (%s, %s, %s, 1)',
            (username, password_hash, role),
            commit=True,
        )

    @staticmethod
    def update_role(user_id, role):
        query_db('UPDATE users SET role = %s WHERE id = %s', (role, user_id), commit=True)

    @staticmethod
    def disable(user_id):
        query_db('UPDATE users SET is_active = 0 WHERE id = %s', (user_id,), commit=True)

    @staticmethod
    def reset_password(user_id, password):
        password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
        query_db('UPDATE users SET password_hash = %s WHERE id = %s', (password_hash, user_id), commit=True)

    def verify_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)


@login_manager.user_loader
def load_user(user_id):
    try:
        return AppUser.get_by_id(int(user_id))
    except Exception:
        return None


def get_db_connection():
    return mysql.connector.connect(**DB_CONFIG)


def query_db(query, params=None, fetchone=False, commit=False, dict_results=True):
    params = params or ()
    connection = get_db_connection()
    cursor = connection.cursor(dictionary=dict_results)
    cursor.execute(query, params)
    if commit:
        connection.commit()
        cursor.close()
        connection.close()
        return None
    result = cursor.fetchone() if fetchone else cursor.fetchall()
    cursor.close()
    connection.close()
    return result


def ensure_tables():
    query_db(
        '''
        CREATE TABLE IF NOT EXISTS users (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100) UNIQUE NOT NULL,
            password_hash VARCHAR(255) NOT NULL,
            role VARCHAR(20) NOT NULL DEFAULT 'investigator',
            is_active TINYINT(1) NOT NULL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        ''',
        commit=True,
    )
    query_db(
        '''
        CREATE TABLE IF NOT EXISTS audit_logs (
            id INT AUTO_INCREMENT PRIMARY KEY,
            username VARCHAR(100),
            action VARCHAR(255) NOT NULL,
            details TEXT,
            status VARCHAR(50) DEFAULT 'success',
            ip_address VARCHAR(100),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4
        ''',
        commit=True,
    )

    default_admin_password = os.getenv('ADMIN_PASSWORD', 'Admin@1234')
    existing_admin = query_db('SELECT id FROM users LIMIT 1', fetchone=True)
    if not existing_admin:
        query_db(
            'INSERT INTO users (username, password_hash, role, is_active) VALUES (%s, %s, %s, 1)',
            ('admin', bcrypt.generate_password_hash(default_admin_password).decode('utf-8'), 'admin'),
            commit=True,
        )
        print('Default admin created: username=admin password=', default_admin_password)


def add_audit_log(username, action, details=None, status='success'):
    query_db(
        'INSERT INTO audit_logs (username, action, details, status, ip_address) VALUES (%s, %s, %s, %s, %s)',
        (username, action, details, status, request.remote_addr if request else None, ),
        commit=True,
    )


def role_required(required_role):
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('login'))
            if current_user.role != required_role and current_user.role != 'admin':
                flash('You do not have permission to access this page.', 'danger')
                return redirect(url_for('dashboard'))
            return f(*args, **kwargs)
        return wrapper
    return decorator


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


def get_azure_client():
    return BlobServiceClient.from_connection_string(secure1.connection_string)


def list_azure_blobs():
    client = get_azure_client()
    container = client.get_container_client(secure1.container_name)
    blobs = []
    try:
        for blob in container.list_blobs():
            blobs.append({
                'name': blob.name,
                'size': blob.size,
                'last_modified': blob.last_modified,
            })
    except Exception:
        pass
    return blobs


def get_chain_status(records):
    valid = True
    for index, record in enumerate(records):
        if index == 0:
            continue
        previous = records[index - 1]
        if record['previous_hash'] != previous['current_hash']:
            record['tampered'] = True
            valid = False
        else:
            record['tampered'] = False
    return valid


def startup_tasks():
    secure1.generate_keys()
    ensure_tables()


@app.before_request
def enforce_session_timeout():
    session.permanent = True
    if current_user.is_authenticated:
        last_active = session.get('last_active_at')
        now_ts = time.time()
        if last_active and now_ts - last_active > SESSION_TIMEOUT_SECONDS:
            logout_user()
            session.pop('last_active_at', None)
            flash('Session expired due to inactivity.', 'warning')
            return redirect(url_for('login'))
        session['last_active_at'] = now_ts


class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=100)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8)])
    remember = BooleanField('Remember Me')
    submit = SubmitField('Login')


class UploadForm(FlaskForm):
    file = FileField('Select Evidence File', validators=[DataRequired()])
    password = PasswordField('Encryption Password', validators=[DataRequired(), Length(min=8)])
    submit = SubmitField('Upload Securely')


class DecryptForm(FlaskForm):
    file = FileField('Encrypted File', validators=[DataRequired()])
    password = PasswordField('Decryption Password', validators=[DataRequired(), Length(min=8)])
    submit = SubmitField('Decrypt File')


class CreateUserForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=100)])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=8)])
    role = SelectField('Role', choices=[('admin', 'Admin'), ('investigator', 'Investigator')], validators=[DataRequired()])
    submit = SubmitField('Create User')


@app.route('/')
def home():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))
    return redirect(url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    form = LoginForm()
    ip = request.remote_addr
    attempts = login_attempts.get(ip, {'count': 0, 'blocked_until': 0})

    if time.time() < attempts['blocked_until']:
        flash('Too many failed login attempts. Try again in a few minutes.', 'danger')
        return render_template('login.html', form=form)

    if form.validate_on_submit():
        user = AppUser.get_by_username(form.username.data.strip())
        if not user or not user.verify_password(form.password.data):
            attempts['count'] += 1
            if attempts['count'] >= MAX_LOGIN_ATTEMPTS:
                attempts['blocked_until'] = time.time() + LOGIN_BLOCK_SECONDS
                flash('Too many failed login attempts. Please wait and try again.', 'danger')
            else:
                flash('Invalid username or password.', 'danger')
            login_attempts[ip] = attempts
            add_audit_log(form.username.data.strip(), 'login_failed', details='Invalid credentials', status='failure')
            return render_template('login.html', form=form)

        if not user.is_active:
            flash('This account is disabled. Contact an administrator.', 'danger')
            add_audit_log(user.username, 'login_failed', details='Account disabled', status='failure')
            return render_template('login.html', form=form)

        login_user(user, remember=form.remember.data)
        session['last_active_at'] = time.time()
        login_attempts.pop(ip, None)
        add_audit_log(user.username, 'login_success', details='User logged in')
        return redirect(url_for('dashboard'))

    return render_template('login.html', form=form)


@app.route('/logout')
@login_required
def logout():
    add_audit_log(current_user.username, 'logout', details='User logged out')
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('login'))


@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.get_json() or {}
    username = data.get('username', '').strip()
    password = data.get('password', '')

    if not username or not password:
        return jsonify({'error': 'Username and password are required'}), 400

    user = AppUser.get_by_username(username)
    if not user or not user.verify_password(password):
        add_audit_log(username, 'login_failed', details='Invalid credentials', status='failure')
        return jsonify({'error': 'Invalid username or password'}), 401

    if not user.is_active:
        add_audit_log(username, 'login_failed', details='Account disabled', status='failure')
        return jsonify({'error': 'User account is disabled'}), 403

    login_user(user)
    session['last_active_at'] = time.time()
    add_audit_log(user.username, 'login_success', details='User logged in')
    return jsonify({'user': {'username': user.username, 'role': user.role}})


@app.route('/api/logout', methods=['POST'])
@login_required
def api_logout():
    add_audit_log(current_user.username, 'logout', details='User logged out')
    logout_user()
    return jsonify({'message': 'Logged out successfully'})


@app.route('/api/current_user', methods=['GET'])
def api_current_user():
    if not current_user.is_authenticated:
        return jsonify({'user': None}), 200
    return jsonify({'user': {'username': current_user.username, 'role': current_user.role}})


@app.route('/api/evidence', methods=['GET'])
@login_required
def api_evidence():
    search = request.args.get('search', '').strip()
    uploaded_by = request.args.get('uploaded_by', '').strip()
    date_from = request.args.get('date_from', '').strip()
    date_to = request.args.get('date_to', '').strip()

    query = 'SELECT id, file_name, uploaded_by, timestamp, current_hash, previous_hash FROM evidence_records WHERE 1=1'
    params = []

    if search:
        query += ' AND file_name LIKE %s'
        params.append(f'%{search}%')
    if uploaded_by:
        query += ' AND uploaded_by LIKE %s'
        params.append(f'%{uploaded_by}%')
    if date_from:
        query += ' AND timestamp >= %s'
        params.append(date_from)
    if date_to:
        query += ' AND timestamp <= %s'
        params.append(date_to)

    query += ' ORDER BY timestamp DESC LIMIT 200'
    records = query_db(query, tuple(params))

    response = []
    for record in records:
        response.append({
            'id': record['id'],
            'file_name': record['file_name'],
            'uploaded_by': record['uploaded_by'],
            'timestamp': record['timestamp'],
            'current_hash': record['current_hash'],
            'previous_hash': record['previous_hash'],
            'tamper_status': 'Tampered' if record['previous_hash'] != record['current_hash'] and record['previous_hash'] else 'Valid'
        })

    return jsonify({'records': response})


@app.route('/api/blockchain', methods=['GET'])
@login_required
def api_blockchain():
    records = query_db('SELECT id, file_name, timestamp, current_hash, previous_hash FROM evidence_records ORDER BY id ASC')
    payload = []
    previous_hash = None

    for record in records:
        valid = True
        if previous_hash is not None and record['previous_hash'] != previous_hash:
            valid = False
        payload.append({
            'id': record['id'],
            'file_name': record['file_name'],
            'timestamp': record['timestamp'],
            'current_hash': record['current_hash'],
            'previous_hash': record['previous_hash'],
            'status': 'VALID' if valid else 'TAMPERED'
        })
        previous_hash = record['current_hash']

    return jsonify({'records': payload})


@app.route('/api/azure/blobs', methods=['GET'])
@login_required
def api_azure_blobs():
    return jsonify({'blobs': list_azure_blobs()})


@app.route('/api/audit', methods=['GET'])
@login_required
def api_audit_logs():
    logs = query_db('SELECT username, action, details, status, created_at FROM audit_logs ORDER BY created_at DESC LIMIT 200')
    return jsonify({'logs': logs})


@app.route('/api/users', methods=['GET'])
@login_required
@role_required('admin')
def api_users():
    users_list = query_db('SELECT id, username, role, is_active, created_at FROM users ORDER BY created_at DESC')
    return jsonify({'users': users_list})


@app.route('/api/users/action', methods=['POST'])
@login_required
@role_required('admin')
def api_user_action():
    data = request.get_json() or {}
    action = data.get('action')
    user_id = data.get('user_id')
    if not action or not user_id:
        return jsonify({'error': 'Invalid request'}), 400

    if action == 'disable':
        AppUser.disable(user_id)
        add_audit_log(current_user.username, 'disable_user', details=f'Disabled user {user_id}')
        return jsonify({'message': 'User disabled'})
    if action == 'make_admin':
        AppUser.update_role(user_id, 'admin')
        add_audit_log(current_user.username, 'change_role', details=f'Set user {user_id} as admin')
        return jsonify({'message': 'User promoted to admin'})
    if action == 'make_investigator':
        AppUser.update_role(user_id, 'investigator')
        add_audit_log(current_user.username, 'change_role', details=f'Set user {user_id} as investigator')
        return jsonify({'message': 'User role updated to investigator'})
    if action == 'reset_password':
        password = data.get('password')
        if not password or len(password) < 8:
            return jsonify({'error': 'Password must be at least 8 characters'}), 400
        AppUser.reset_password(user_id, password)
        add_audit_log(current_user.username, 'reset_password', details=f'Reset password for user {user_id}')
        return jsonify({'message': 'User password reset'})

    return jsonify({'error': 'Unknown action'}), 400


@app.route('/api/monitor/status', methods=['GET'])
@login_required
def api_monitor_status():
    latest = query_db('SELECT file_name, timestamp FROM evidence_records ORDER BY id DESC LIMIT 1', fetchone=True)
    if latest:
        return jsonify({
            'sensor_status': 'ONLINE',
            'camera_status': 'ACTIVE',
            'last_recorded_file': latest['file_name'],
            'last_upload_time': str(latest['timestamp'])
        })
    return jsonify({
        'sensor_status': 'ONLINE',
        'camera_status': 'ACTIVE',
        'last_recorded_file': 'N/A',
        'last_upload_time': 'No uploads yet'
    })


@app.route('/api/upload', methods=['POST'])
@login_required
def api_upload():
    file_obj = request.files.get('file')
    password = request.form.get('password', '')
    if not file_obj or file_obj.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    if not password:
        return jsonify({'error': 'Encryption password is required'}), 400

    filename = secure_filename(file_obj.filename)
    local_file = os.path.join(app.config['UPLOAD_FOLDER'], f'{uuid.uuid4()}_{filename}')
    encrypted_path = None
    file_obj.save(local_file)

    try:
        current_hash = secure1.generate_hash(local_file)
        previous_hash = secure1.get_last_hash()
        encrypted_path = secure1.encrypt_file(local_file, password)
        timestamp = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
        secure1.upload_to_cloud(encrypted_path, current_hash, previous_hash, timestamp, current_user.username)
        add_audit_log(current_user.username, 'upload_evidence', details=f'Uploaded {filename}')
        return jsonify({'message': 'Evidence uploaded successfully'})
    except Exception as exc:
        add_audit_log(current_user.username, 'upload_failed', details=str(exc), status='failure')
        return jsonify({'error': 'Upload failed', 'details': str(exc)}), 500
    finally:
        try:
            if os.path.exists(local_file):
                os.remove(local_file)
            if encrypted_path and os.path.exists(encrypted_path):
                os.remove(encrypted_path)
        except Exception:
            pass


@app.route('/api/decrypt', methods=['POST'])
@login_required
def api_decrypt():
    file_obj = request.files.get('file')
    password = request.form.get('password', '')
    if not file_obj or not password:
        return jsonify({'error': 'Encrypted file and password are required'}), 400

    filename = secure_filename(file_obj.filename)
    local_file = os.path.join(app.config['UPLOAD_FOLDER'], f'{uuid.uuid4()}_{filename}')
    file_obj.save(local_file)
    decrypted_file = None

    try:
        secure1.decrypt_file(local_file, password)
        decrypted_file = local_file.replace('.enc', '_decrypted')
        if not os.path.exists(decrypted_file):
            return jsonify({'error': 'Decryption completed but output file was not found'}), 500
        return send_file(decrypted_file, as_attachment=True, download_name=os.path.basename(decrypted_file))
    except ValueError as exc:
        return jsonify({'error': str(exc)}), 401
    except Exception as exc:
        return jsonify({'error': 'Decryption error', 'details': str(exc)}), 500
    finally:
        try:
            if os.path.exists(local_file):
                os.remove(local_file)
            if decrypted_file and os.path.exists(decrypted_file):
                os.remove(decrypted_file)
        except Exception:
            pass


@app.route('/dashboard')
@login_required
def dashboard():
    evidence_rows = query_db('SELECT id, file_name, uploaded_by, timestamp, current_hash, previous_hash FROM evidence_records')
    total_records = len(evidence_rows)
    tampered_count = 0
    for row in evidence_rows:
        row['tampered'] = row['previous_hash'] != row['current_hash'] if row['previous_hash'] else False
        if row['tampered']:
            tampered_count += 1

    user_count = len(query_db('SELECT id FROM users WHERE is_active = 1'))
    azure_files = list_azure_blobs()
    azure_count = len(azure_files)
    blockchain_validity = 'VALID' if tampered_count == 0 else 'TAMPERED'

    monthly_uploads = query_db(
        """
        SELECT DATE_FORMAT(timestamp, '%%Y-%%m') AS month, COUNT(*) AS total
        FROM evidence_records
        GROUP BY month
        ORDER BY month DESC
        LIMIT 6
        """
    ) or []
    active_users = query_db(
        """
        SELECT username, COUNT(*) AS actions
        FROM audit_logs
        GROUP BY username
        ORDER BY actions DESC
        LIMIT 5
        """
    ) or []

    monthly_labels = [row['month'] for row in reversed(monthly_uploads)]
    monthly_counts = [row['total'] for row in reversed(monthly_uploads)]

    return render_template(
        'dashboard.html',
        total_records=total_records,
        azure_count=azure_count,
        blockchain_validity=blockchain_validity,
        tampered_count=tampered_count,
        user_count=user_count,
        monthly_labels=monthly_labels,
        monthly_counts=monthly_counts,
        active_users=active_users,
        current_user=current_user,
    )


@app.route('/upload', methods=['GET', 'POST'])
@login_required
def upload():
    form = UploadForm()
    if form.validate_on_submit():
        file_obj = request.files.get('file')
        if not file_obj or file_obj.filename == '':
            flash('Please select a file to upload.', 'danger')
            return redirect(url_for('upload'))
        if not allowed_file(file_obj.filename):
            flash('This file type is not permitted.', 'danger')
            return redirect(url_for('upload'))

        secure_name = secure_filename(file_obj.filename)
        local_path = os.path.join(app.config['UPLOAD_FOLDER'], f'{uuid.uuid4()}_{secure_name}')
        encrypted_path = None
        file_obj.save(local_path)

        try:
            current_hash = secure1.generate_hash(local_path)
            previous_hash = secure1.get_last_hash()
            encrypted_path = secure1.encrypt_file(local_path, form.password.data)
            timestamp = datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S')
            secure1.upload_to_cloud(encrypted_path, current_hash, previous_hash, timestamp, current_user.username)
            add_audit_log(current_user.username, 'upload_evidence', details=f'Uploaded {secure_name}')
            flash('Evidence uploaded securely and stored in Azure.', 'success')
            return redirect(url_for('evidence'))
        except Exception as exc:
            flash('Upload failed. Verify the encryption password and try again.', 'danger')
            add_audit_log(current_user.username, 'upload_failed', details=str(exc), status='failure')
        finally:
            try:
                if os.path.exists(local_path):
                    os.remove(local_path)
                if encrypted_path and os.path.exists(encrypted_path):
                    os.remove(encrypted_path)
            except Exception:
                pass

    return render_template('upload.html', form=form)


@app.route('/evidence')
@login_required
def evidence():
    search = request.args.get('search', '').strip()
    uploaded_by = request.args.get('uploaded_by', '').strip()
    date_from = request.args.get('date_from', '').strip()
    date_to = request.args.get('date_to', '').strip()
    query = 'SELECT id, file_name, uploaded_by, timestamp, current_hash, previous_hash FROM evidence_records WHERE 1=1'
    params = []

    if search:
        query += ' AND file_name LIKE %s'
        params.append(f'%{search}%')
    if uploaded_by:
        query += ' AND uploaded_by LIKE %s'
        params.append(f'%{uploaded_by}%')
    if date_from:
        query += ' AND timestamp >= %s'
        params.append(date_from)
    if date_to:
        query += ' AND timestamp <= %s'
        params.append(date_to)

    query += ' ORDER BY timestamp DESC LIMIT 200'
    records = query_db(query, tuple(params))
    for record in records:
        record['tamper_status'] = 'Tampered' if record['previous_hash'] != record['current_hash'] and record['previous_hash'] else 'Valid'

    return render_template('evidence.html', records=records, search=search, uploaded_by=uploaded_by, date_from=date_from, date_to=date_to)


@app.route('/evidence/<int:record_id>/download')
@login_required
def download_evidence(record_id):
    record = query_db('SELECT file_name, uploaded_by FROM evidence_records WHERE id = %s', (record_id,), fetchone=True)
    if not record:
        flash('Evidence record not found.', 'danger')
        return redirect(url_for('evidence'))

    blob_name = record['file_name']
    client = get_azure_client()
    container = client.get_container_client(secure1.container_name)
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix='.enc')
    try:
        with open(temp_file.name, 'wb') as download_file:
            download_stream = container.download_blob(blob_name)
            download_file.write(download_stream.readall())

        add_audit_log(current_user.username, 'download_evidence', details=f'Downloaded {blob_name}')
        return send_file(temp_file.name, as_attachment=True, download_name=blob_name)
    except Exception as exc:
        flash('Unable to download evidence from Azure storage.', 'danger')
        add_audit_log(current_user.username, 'download_evidence_failed', details=str(exc), status='failure')
        return redirect(url_for('evidence'))


@app.route('/evidence/<int:record_id>/verify')
@login_required
def verify_evidence(record_id):
    records = query_db('SELECT id, file_name, current_hash, previous_hash FROM evidence_records ORDER BY id ASC')
    if not records:
        flash('No evidence records available for verification.', 'warning')
        return redirect(url_for('evidence'))

    selected = None
    for row in records:
        if row['id'] == record_id:
            selected = row
            break

    if not selected:
        flash('Evidence record not found.', 'danger')
        return redirect(url_for('evidence'))

    index = records.index(selected)
    status = 'Valid'
    if index > 0:
        previous = records[index - 1]
        if selected['previous_hash'] != previous['current_hash']:
            status = 'Tampered'
    elif selected['previous_hash'] and selected['previous_hash'] != '0':
        status = 'Tampered'

    add_audit_log(current_user.username, 'verify_hash', details=f'Verified record {record_id} as {status}')
    flash(f'Evidence chain status: {status}', 'info' if status == 'Valid' else 'danger')
    return redirect(url_for('evidence'))


@app.route('/blockchain', methods=['GET', 'POST'])
@login_required
def blockchain():
    records = query_db('SELECT id, file_name, current_hash, previous_hash, timestamp FROM evidence_records ORDER BY id ASC')
    validation_status = []
    previous_hash = None

    for record in records:
        valid = True
        if previous_hash is not None and record['previous_hash'] != previous_hash:
            valid = False
        record['status'] = 'VALID' if valid else 'TAMPERED'
        validation_status.append(record)
        previous_hash = record['current_hash']

    if request.method == 'POST':
        message = 'All records are valid.' if all(record['status'] == 'VALID' for record in validation_status) else 'Tampered records were detected.'
        flash(message, 'success' if message == 'All records are valid.' else 'danger')
        add_audit_log(current_user.username, 'verify_blockchain', details=message)

    return render_template('blockchain.html', records=validation_status)


@app.route('/cloud')
@login_required
def cloud():
    blobs = list_azure_blobs()
    return render_template('cloud.html', blobs=blobs)


@app.route('/cloud/download/<path:blob_name>')
@login_required
def azure_download(blob_name):
    blob_name = unquote(blob_name)
    client = get_azure_client()
    container = client.get_container_client(secure1.container_name)
    temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.basename(blob_name))

    try:
        with open(temp_file.name, 'wb') as file_obj:
            download_stream = container.download_blob(blob_name)
            file_obj.write(download_stream.readall())
        add_audit_log(current_user.username, 'download_blob', details=f'Downloaded {blob_name}')
        return send_file(temp_file.name, as_attachment=True, download_name=os.path.basename(blob_name))
    except Exception as exc:
        flash('Failed to download blob from Azure.', 'danger')
        add_audit_log(current_user.username, 'download_blob_failed', details=str(exc), status='failure')
        return redirect(url_for('cloud'))


@app.route('/cloud/delete/<path:blob_name>', methods=['POST'])
@login_required
@role_required('admin')
def azure_delete(blob_name):
    blob_name = unquote(blob_name)
    client = get_azure_client()
    container = client.get_container_client(secure1.container_name)
    try:
        container.delete_blob(blob_name)
        flash('Blob deleted successfully.', 'success')
        add_audit_log(current_user.username, 'delete_blob', details=f'Deleted {blob_name}')
    except Exception as exc:
        flash('Failed to delete blob.', 'danger')
        add_audit_log(current_user.username, 'delete_blob_failed', details=str(exc), status='failure')
    return redirect(url_for('cloud'))


@app.route('/decrypt', methods=['GET', 'POST'])
@login_required
def decrypt():
    form = DecryptForm()
    if form.validate_on_submit():
        file_obj = request.files.get('file')
        if not file_obj or file_obj.filename == '':
            flash('Please choose an encrypted file.', 'danger')
            return redirect(url_for('decrypt'))

        if not allowed_file(file_obj.filename):
            flash('File type not allowed.', 'danger')
            return redirect(url_for('decrypt'))

        filename = secure_filename(file_obj.filename)
        input_path = os.path.join(app.config['UPLOAD_FOLDER'], f'{uuid.uuid4()}_{filename}')
        file_obj.save(input_path)

        try:
            secure1.decrypt_file(input_path, form.password.data)
            decrypted_path = input_path.replace('.enc', '_decrypted')
            if os.path.exists(decrypted_path):
                add_audit_log(current_user.username, 'decrypt_file', details=f'Decrypted file {filename}')
                return send_file(decrypted_path, as_attachment=True, download_name=os.path.basename(decrypted_path))
            flash('Decryption succeeded but decrypted file was not found.', 'warning')
        except ValueError as exc:
            flash('Decryption failed: wrong password or corrupted file.', 'danger')
            add_audit_log(current_user.username, 'decrypt_failed', details=str(exc), status='failure')
        except Exception as exc:
            flash('Decryption failed during processing.', 'danger')
            add_audit_log(current_user.username, 'decrypt_failed', details=str(exc), status='failure')
        finally:
            try:
                os.remove(input_path)
            except Exception:
                pass

    return render_template('decrypt.html', form=form)


@app.route('/audit')
@login_required
def audit():
    logs = query_db('SELECT * FROM audit_logs ORDER BY created_at DESC LIMIT 200')
    return render_template('audit.html', logs=logs)


@app.route('/users', methods=['GET', 'POST'])
@login_required
@role_required('admin')
def users():
    form = CreateUserForm()
    users_list = query_db('SELECT * FROM users ORDER BY created_at DESC')

    if form.validate_on_submit():
        if AppUser.get_by_username(form.username.data.strip()):
            flash('User with that username already exists.', 'danger')
        else:
            AppUser.create(form.username.data.strip(), form.password.data, form.role.data)
            flash('New user created successfully.', 'success')
            add_audit_log(current_user.username, 'create_user', details=f'Created user {form.username.data.strip()}')
            return redirect(url_for('users'))

    return render_template('users.html', users=users_list, form=form)


@app.route('/users/action', methods=['POST'])
@login_required
@role_required('admin')
def user_action():
    action = request.form.get('action')
    user_id = request.form.get('user_id')
    if not action or not user_id:
        flash('Invalid request.', 'danger')
        return redirect(url_for('users'))

    if action == 'disable':
        AppUser.disable(user_id)
        flash('User account disabled.', 'success')
        add_audit_log(current_user.username, 'disable_user', details=f'Disabled user {user_id}')
    elif action == 'reset_password':
        new_password = request.form.get('new_password')
        if not new_password or len(new_password) < 8:
            flash('Password must be at least 8 characters.', 'danger')
        else:
            AppUser.reset_password(user_id, new_password)
            flash('Password reset successfully.', 'success')
            add_audit_log(current_user.username, 'reset_password', details=f'Reset password for user {user_id}')
    elif action == 'make_admin':
        AppUser.update_role(user_id, 'admin')
        flash('User role updated to Admin.', 'success')
        add_audit_log(current_user.username, 'change_role', details=f'Set user {user_id} as admin')
    elif action == 'make_investigator':
        AppUser.update_role(user_id, 'investigator')
        flash('User role updated to Investigator.', 'success')
        add_audit_log(current_user.username, 'change_role', details=f'Set user {user_id} as investigator')
    else:
        flash('Unknown user action.', 'danger')

    return redirect(url_for('users'))


@app.route('/monitor/status')
@login_required
def monitor_status():
    latest = query_db('SELECT * FROM evidence_records ORDER BY id DESC LIMIT 1', fetchone=True)
    if latest:
        last_upload = latest['timestamp']
        last_file = latest['file_name']
    else:
        last_upload = 'No uploads yet'
        last_file = 'N/A'

    return jsonify({
        'sensor_status': 'ONLINE',
        'camera_status': 'ACTIVE',
        'last_recorded_file': last_file,
        'last_upload_time': str(last_upload),
    })


if __name__ == '__main__':
    startup_tasks()
    app.run(host='0.0.0.0', port=int(os.getenv('PORT', 5000)), debug=os.getenv('FLASK_ENV', 'development') == 'development')
