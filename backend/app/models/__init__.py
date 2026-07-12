from app import db
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
import uuid

class User(db.Model):
    """User model for authentication"""
    __tablename__ = 'users'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    username = db.Column(db.String(120), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    first_name = db.Column(db.String(120))
    last_name = db.Column(db.String(120))
    role = db.Column(db.String(50), default='viewer')  # admin, uploader, viewer
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    evidence = db.relationship('Evidence', backref='uploader', lazy=True)
    audit_logs = db.relationship('AuditLog', backref='user', lazy=True)
    
    def set_password(self, password):
        """Hash and set password"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verify password"""
        return check_password_hash(self.password_hash, password)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'role': self.role,
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }


class Evidence(db.Model):
    """Evidence model for storing metadata"""
    __tablename__ = 'evidence'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    title = db.Column(db.String(255), nullable=False, index=True)
    description = db.Column(db.Text)
    evidence_type = db.Column(db.String(50), nullable=False)  # video, document, image, etc.
    file_name = db.Column(db.String(255), nullable=False)
    file_size = db.Column(db.Integer)  # in bytes
    mime_type = db.Column(db.String(50))
    
    # Cryptographic info
    sha256_hash = db.Column(db.String(64), nullable=False, unique=True, index=True)
    encryption_key_iv = db.Column(db.LargeBinary)  # IV for encryption
    
    # Storage info
    azure_blob_uri = db.Column(db.String(512), unique=True, index=True)
    azure_blob_name = db.Column(db.String(255))
    
    # Evidence metadata
    capture_timestamp = db.Column(db.DateTime, nullable=False)
    gps_location = db.Column(db.String(255))  # Optional: lat,long
    case_id = db.Column(db.String(100), index=True)
    evidence_chain = db.Column(db.Text)  # Chain of custody information
    
    # Relationships
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    
    # Status
    upload_status = db.Column(db.String(50), default='pending')  # pending, uploading, completed, failed
    is_verified = db.Column(db.Boolean, default=False)
    
    # Timestamps
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self, include_sensitive=False):
        """Convert to dictionary"""
        data = {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'evidence_type': self.evidence_type,
            'file_name': self.file_name,
            'file_size': self.file_size,
            'mime_type': self.mime_type,
            'sha256_hash': self.sha256_hash,
            'azure_blob_uri': self.azure_blob_uri,
            'capture_timestamp': self.capture_timestamp.isoformat(),
            'gps_location': self.gps_location,
            'case_id': self.case_id,
            'upload_status': self.upload_status,
            'is_verified': self.is_verified,
            'created_at': self.created_at.isoformat(),
            'updated_at': self.updated_at.isoformat()
        }
        
        if include_sensitive:
            data['user_id'] = self.user_id
            data['encryption_key_iv'] = self.encryption_key_iv.hex() if self.encryption_key_iv else None
        
        return data


class AuditLog(db.Model):
    """Audit log for tracking all operations"""
    __tablename__ = 'audit_logs'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=True)
    evidence_id = db.Column(db.String(36), db.ForeignKey('evidence.id'), nullable=True)
    action = db.Column(db.String(100), nullable=False)  # upload, download, verify, delete, etc.
    action_type = db.Column(db.String(50))  # create, read, update, delete
    details = db.Column(db.Text)  # JSON details of the action
    ip_address = db.Column(db.String(50))
    user_agent = db.Column(db.String(255))
    status = db.Column(db.String(50), default='success')  # success, failure
    error_message = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'user_id': self.user_id,
            'evidence_id': self.evidence_id,
            'action': self.action,
            'action_type': self.action_type,
            'details': self.details,
            'ip_address': self.ip_address,
            'status': self.status,
            'created_at': self.created_at.isoformat()
        }


class FileIntegrity(db.Model):
    """File integrity tracking for tamper detection"""
    __tablename__ = 'file_integrity'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    evidence_id = db.Column(db.String(36), db.ForeignKey('evidence.id'), nullable=False, index=True)
    file_hash = db.Column(db.String(64), nullable=False)  # SHA-256 hash
    file_size = db.Column(db.Integer)  # file size in bytes
    azure_blob_name = db.Column(db.String(255), nullable=False)
    check_timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    is_tampered = db.Column(db.Boolean, default=False)
    previous_hash = db.Column(db.String(64))  # previous hash for tracking changes
    tamper_details = db.Column(db.Text)  # details about tampering if detected
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    # Relationships
    evidence = db.relationship('Evidence', backref='integrity_records')
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'evidence_id': self.evidence_id,
            'file_hash': self.file_hash,
            'file_size': self.file_size,
            'azure_blob_name': self.azure_blob_name,
            'check_timestamp': self.check_timestamp.isoformat(),
            'is_tampered': self.is_tampered,
            'tamper_details': self.tamper_details,
            'created_at': self.created_at.isoformat()
        }


class CloudFile(db.Model):
    """Tracks files in Azure cloud storage"""
    __tablename__ = 'cloud_files'
    
    id = db.Column(db.String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    blob_name = db.Column(db.String(512), nullable=False, unique=True, index=True)
    blob_uri = db.Column(db.String(512), nullable=False)
    file_size = db.Column(db.Integer)
    content_hash = db.Column(db.String(64))  # for integrity check
    user_id = db.Column(db.String(36), db.ForeignKey('users.id'), nullable=False)
    case_folder = db.Column(db.String(255), default='Uncategorized')
    is_encrypted = db.Column(db.Boolean, default=True)
    sync_status = db.Column(db.String(50), default='synced')  # synced, pending, failed
    last_verified = db.Column(db.DateTime)
    uploaded_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        """Convert to dictionary"""
        return {
            'id': self.id,
            'blob_name': self.blob_name,
            'blob_uri': self.blob_uri,
            'file_size': self.file_size,
            'user_id': self.user_id,
            'case_folder': self.case_folder,
            'is_encrypted': self.is_encrypted,
            'sync_status': self.sync_status,
            'last_verified': self.last_verified.isoformat() if self.last_verified else None,
            'uploaded_at': self.uploaded_at.isoformat()
        }
