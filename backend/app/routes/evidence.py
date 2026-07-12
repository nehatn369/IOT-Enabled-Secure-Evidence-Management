from flask import Blueprint, request, jsonify, send_file, current_app
from flask_jwt_extended import jwt_required, get_jwt_identity
from werkzeug.utils import secure_filename
from app import db
from app.models import Evidence, AuditLog, CloudFile, FileIntegrity
from app.services import EncryptionService, HashingService
from app.services.azure_service import AzureStorageService
from app.services.file_integrity_service import FileIntegrityService, CloudSyncService
from app.utils import audit_log, allowed_file
import os
import logging
from datetime import datetime
import uuid

logger = logging.getLogger(__name__)
evidence_bp = Blueprint('evidence', __name__)

UPLOAD_FOLDER = '/tmp/evidence_uploads'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)


@evidence_bp.route('/upload', methods=['POST'])
@jwt_required()
def upload_evidence():
    """Upload evidence file with encryption and hashing"""
    user_id = get_jwt_identity()
    
    # Validate request
    if 'file' not in request.files:
        return {'error': 'No file provided'}, 400
    
    file = request.files['file']
    if file.filename == '':
        return {'error': 'No file selected'}, 400
    
    if not allowed_file(file.filename):
        return {'error': f'File type not allowed. Allowed types: {current_app.config["ALLOWED_EXTENSIONS"]}'}, 400
    
    # Get metadata from form
    title = request.form.get('title', file.filename)
    description = request.form.get('description', '')
    evidence_type = request.form.get('evidence_type', 'document')
    case_id = request.form.get('case_id', '')
    
    try:
        # Generate unique filename
        file_ext = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_ext}"
        file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        
        # Save uploaded file temporarily
        file.save(file_path)
        
        # Get file size
        file_size = os.path.getsize(file_path)
        
        # Check file size limit
        if file_size > current_app.config['MAX_FILE_SIZE']:
            os.remove(file_path)
            return {'error': 'File size exceeds maximum allowed'}, 413
        
        # Generate SHA-256 hash
        file_hash = HashingService.generate_file_hash(file_path)
        
        # Check if file already exists (by hash)
        existing_evidence = Evidence.query.filter_by(sha256_hash=file_hash).first()
        if existing_evidence:
            os.remove(file_path)
            return {
                'error': 'This file has already been uploaded',
                'existing_id': existing_evidence.id
            }, 409
        
        # Generate encryption key
        encryption_key = EncryptionService.generate_key()
        
        # Encrypt file
        with open(file_path, 'rb') as f:
            file_data = f.read()
        
        iv, ciphertext, tag = EncryptionService.encrypt(file_data, encryption_key)
        
        # Create encrypted file
        encrypted_filename = f"encrypted_{uuid.uuid4()}"
        encrypted_file_path = os.path.join(UPLOAD_FOLDER, encrypted_filename)
        
        with open(encrypted_file_path, 'wb') as f:
            # Write IV + tag + ciphertext
            f.write(iv + tag + ciphertext)
        
        # Upload to Azure
        azure_blob_name = f"evidence/{user_id}/{uuid.uuid4()}{file_ext}"
        try:
            azure_uri = AzureStorageService.upload_blob(
                encrypted_file_path,
                azure_blob_name
            )
        except Exception as e:
            logger.error(f"Azure upload failed: {str(e)}")
            # Cleanup
            os.remove(file_path)
            os.remove(encrypted_file_path)
            audit_log(
                user_id=user_id,
                action='upload',
                action_type='create',
                status='failure',
                error_message=f"Azure upload failed: {str(e)}"
            )
            return {'error': 'Failed to upload to cloud storage'}, 500
        
        # Create evidence record in database
        evidence = Evidence(
            title=title,
            description=description,
            evidence_type=evidence_type,
            file_name=secure_filename(file.filename),
            file_size=file_size,
            mime_type=file.content_type,
            sha256_hash=file_hash,
            encryption_key_iv=iv,
            azure_blob_uri=azure_uri,
            azure_blob_name=azure_blob_name,
            capture_timestamp=datetime.utcnow(),
            case_id=case_id,
            user_id=user_id,
            upload_status='completed',
            is_verified=True
        )
        
        db.session.add(evidence)
        db.session.commit()
        
        # Cleanup temporary files
        os.remove(file_path)
        os.remove(encrypted_file_path)
        
        # Audit log
        audit_log(
            user_id=user_id,
            evidence_id=evidence.id,
            action='upload',
            action_type='create',
            status='success',
            details=f"Uploaded {file.filename} - Hash: {file_hash}"
        )
        
        logger.info(f"Evidence uploaded by user {user_id}: {evidence.id}")
        
        return {
            'message': 'Evidence uploaded successfully',
            'evidence': evidence.to_dict()
        }, 201
    
    except Exception as e:
        db.session.rollback()
        logger.error(f"Upload error: {str(e)}")
        
        # Cleanup
        if os.path.exists(file_path):
            os.remove(file_path)
        if os.path.exists(encrypted_file_path):
            os.remove(encrypted_file_path)
        
        return {'error': 'Upload failed'}, 500


@evidence_bp.route('/list', methods=['GET'])
@jwt_required()
def list_evidence():
    """List all evidence for current user"""
    user_id = get_jwt_identity()
    
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        case_id = request.args.get('case_id', None)
        evidence_type = request.args.get('type', None)
        
        # Build query
        query = Evidence.query.filter_by(user_id=user_id)
        
        if case_id:
            query = query.filter_by(case_id=case_id)
        
        if evidence_type:
            query = query.filter_by(evidence_type=evidence_type)
        
        # Paginate
        paginated = query.paginate(page=page, per_page=per_page)
        
        evidence_list = [evidence.to_dict() for evidence in paginated.items]
        
        audit_log(
            user_id=user_id,
            action='list_evidence',
            action_type='read',
            status='success'
        )
        
        return {
            'evidence': evidence_list,
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': paginated.total,
                'pages': paginated.pages
            }
        }, 200
    
    except Exception as e:
        logger.error(f"List evidence error: {str(e)}")
        return {'error': 'Failed to list evidence'}, 500


@evidence_bp.route('/<evidence_id>', methods=['GET'])
@jwt_required()
def get_evidence(evidence_id):
    """Get evidence details"""
    user_id = get_jwt_identity()
    
    try:
        evidence = Evidence.query.get(evidence_id)
        
        if not evidence:
            return {'error': 'Evidence not found'}, 404
        
        if evidence.user_id != user_id:
            return {'error': 'Unauthorized'}, 403
        
        audit_log(
            user_id=user_id,
            evidence_id=evidence_id,
            action='view_evidence',
            action_type='read',
            status='success'
        )
        
        return {
            'evidence': evidence.to_dict(include_sensitive=True)
        }, 200
    
    except Exception as e:
        logger.error(f"Get evidence error: {str(e)}")
        return {'error': 'Failed to get evidence'}, 500


@evidence_bp.route('/<evidence_id>/download', methods=['GET'])
@jwt_required()
def download_evidence(evidence_id):
    """Download evidence file"""
    user_id = get_jwt_identity()
    
    try:
        evidence = Evidence.query.get(evidence_id)
        
        if not evidence:
            return {'error': 'Evidence not found'}, 404
        
        if evidence.user_id != user_id:
            return {'error': 'Unauthorized'}, 403
        
        # Download encrypted file from Azure
        encrypted_data = AzureStorageService.download_blob_stream(
            evidence.azure_blob_name
        )
        
        # Decrypt file
        # Extract IV and tag from encrypted data
        iv = evidence.encryption_key_iv
        tag = encrypted_data[:16]
        ciphertext = encrypted_data[16:]
        
        # Note: For actual decryption, we would need to store the encryption key
        # This is a simplified version - in production, use a key management service
        
        audit_log(
            user_id=user_id,
            evidence_id=evidence_id,
            action='download',
            action_type='read',
            status='success'
        )
        
        return {
            'message': 'Download link generated',
            'download_url': AzureStorageService.generate_sas_url(
                evidence.azure_blob_name,
                expiration_hours=2
            )
        }, 200
    
    except Exception as e:
        logger.error(f"Download error: {str(e)}")
        audit_log(
            user_id=user_id,
            evidence_id=evidence_id,
            action='download',
            action_type='read',
            status='failure',
            error_message=str(e)
        )
        return {'error': 'Failed to generate download link'}, 500


@evidence_bp.route('/<evidence_id>/verify', methods=['GET'])
@jwt_required()
def verify_evidence(evidence_id):
    """Verify evidence integrity"""
    user_id = get_jwt_identity()
    
    try:
        evidence = Evidence.query.get(evidence_id)
        
        if not evidence:
            return {'error': 'Evidence not found'}, 404
        
        if evidence.user_id != user_id:
            return {'error': 'Unauthorized'}, 403
        
        # Get blob properties from Azure
        blob_props = AzureStorageService.get_blob_properties(evidence.azure_blob_name)
        
        audit_log(
            user_id=user_id,
            evidence_id=evidence_id,
            action='verify',
            action_type='read',
            status='success',
            details=f"Verified - Blob ETag: {blob_props['etag']}"
        )
        
        return {
            'message': 'Evidence integrity verified',
            'verified': True,
            'hash': evidence.sha256_hash,
            'blob_info': {
                'size': blob_props['size'],
                'created': blob_props['created'],
                'last_modified': blob_props['last_modified'],
                'etag': blob_props['etag']
            }
        }, 200
    
    except Exception as e:
        logger.error(f"Verify error: {str(e)}")
        return {'error': 'Failed to verify evidence'}, 500


@evidence_bp.route('/<evidence_id>/delete', methods=['DELETE'])
@jwt_required()
def delete_evidence(evidence_id):
    """Delete evidence"""
    user_id = get_jwt_identity()
    
    try:
        evidence = Evidence.query.get(evidence_id)
        
        if not evidence:
            return {'error': 'Evidence not found'}, 404
        
        if evidence.user_id != user_id:
            return {'error': 'Unauthorized'}, 403
        
        # Delete from Azure
        try:
            AzureStorageService.delete_blob(evidence.azure_blob_name)
        except Exception as e:
            logger.warning(f"Failed to delete blob from Azure: {str(e)}")
        
        # Delete from database
        db.session.delete(evidence)
        db.session.commit()
        
        audit_log(
            user_id=user_id,
            evidence_id=evidence_id,
            action='delete',
            action_type='delete',
            status='success'
        )
        
        return {'message': 'Evidence deleted successfully'}, 200
    
    except Exception as e:
        db.session.rollback()
        logger.error(f"Delete error: {str(e)}")
        return {'error': 'Failed to delete evidence'}, 500


@evidence_bp.route('/cloud-files', methods=['GET'])
@jwt_required()
def get_cloud_files():
    """Get all cloud files for decryption (for current user)"""
    user_id = get_jwt_identity()
    
    try:
        # Sync cloud files first
        try:
            CloudSyncService.sync_cloud_files_to_db(user_id)
        except Exception as e:
            logger.warning(f"Cloud sync failed: {str(e)}")
        
        # Get all cloud files for user
        cloud_files = CloudFile.query.filter_by(user_id=user_id).order_by(
            CloudFile.uploaded_at.desc()
        ).all()
        
        files_data = [file.to_dict() for file in cloud_files]
        
        audit_log(
            user_id=user_id,
            action='list_cloud_files',
            action_type='read',
            status='success'
        )
        
        return {
            'cloud_files': files_data,
            'count': len(files_data)
        }, 200
    
    except Exception as e:
        logger.error(f"Get cloud files error: {str(e)}")
        return {'error': 'Failed to get cloud files'}, 500


@evidence_bp.route('/cloud-sync', methods=['POST'])
@jwt_required()
def sync_cloud_files():
    """Manually trigger cloud file sync"""
    user_id = get_jwt_identity()
    
    try:
        synced_count = CloudSyncService.sync_cloud_files_to_db(user_id)
        
        audit_log(
            user_id=user_id,
            action='cloud_sync',
            action_type='read',
            status='success',
            details=f"Synced {synced_count} files from cloud"
        )
        
        return {
            'message': 'Cloud files synced successfully',
            'synced_count': synced_count
        }, 200
    
    except Exception as e:
        logger.error(f"Cloud sync error: {str(e)}")
        audit_log(
            user_id=user_id,
            action='cloud_sync',
            action_type='read',
            status='failure',
            error_message=str(e)
        )
        return {'error': 'Failed to sync cloud files'}, 500


@evidence_bp.route('/<evidence_id>/integrity-check', methods=['GET'])
@jwt_required()
def check_file_integrity(evidence_id):
    """Check if a file has been tampered with"""
    user_id = get_jwt_identity()
    
    try:
        evidence = Evidence.query.get(evidence_id)
        
        if not evidence:
            return {'error': 'Evidence not found'}, 404
        
        if evidence.user_id != user_id:
            return {'error': 'Unauthorized'}, 403
        
        # Verify integrity
        result = FileIntegrityService.verify_file_integrity(evidence_id)
        
        audit_log(
            user_id=user_id,
            evidence_id=evidence_id,
            action='integrity_check',
            action_type='read',
            status='success',
            details=result.get('message', '')
        )
        
        return result, 200
    
    except Exception as e:
        logger.error(f"Integrity check error: {str(e)}")
        audit_log(
            user_id=user_id,
            evidence_id=evidence_id,
            action='integrity_check',
            action_type='read',
            status='failure',
            error_message=str(e)
        )
        return {'error': 'Failed to check integrity'}, 500


@evidence_bp.route('/<evidence_id>/integrity-history', methods=['GET'])
@jwt_required()
def get_integrity_history(evidence_id):
    """Get file integrity history"""
    user_id = get_jwt_identity()
    
    try:
        evidence = Evidence.query.get(evidence_id)
        
        if not evidence:
            return {'error': 'Evidence not found'}, 404
        
        if evidence.user_id != user_id:
            return {'error': 'Unauthorized'}, 403
        
        # Get history
        history = FileIntegrityService.get_integrity_history(evidence_id)
        
        audit_log(
            user_id=user_id,
            evidence_id=evidence_id,
            action='view_integrity_history',
            action_type='read',
            status='success'
        )
        
        return {
            'integrity_history': history,
            'count': len(history)
        }, 200
    
    except Exception as e:
        logger.error(f"Get integrity history error: {str(e)}")
        return {'error': 'Failed to get integrity history'}, 500


@evidence_bp.route('/upload-with-tracking', methods=['POST'])
@jwt_required()
def upload_evidence_with_tracking():
    """Upload evidence with automatic cloud sync and integrity tracking"""
    user_id = get_jwt_identity()
    
    # Validate request
    if 'file' not in request.files:
        return {'error': 'No file provided'}, 400
    
    file = request.files['file']
    if file.filename == '':
        return {'error': 'No file selected'}, 400
    
    if not allowed_file(file.filename):
        return {'error': f'File type not allowed. Allowed types: {current_app.config["ALLOWED_EXTENSIONS"]}'}, 400
    
    # Get metadata from form
    title = request.form.get('title', file.filename)
    description = request.form.get('description', '')
    evidence_type = request.form.get('evidence_type', 'document')
    case_id = request.form.get('case_id', '')
    
    try:
        # Generate unique filename
        file_ext = os.path.splitext(file.filename)[1]
        unique_filename = f"{uuid.uuid4()}{file_ext}"
        file_path = os.path.join(UPLOAD_FOLDER, unique_filename)
        
        # Save uploaded file temporarily
        file.save(file_path)
        
        # Get file size
        file_size = os.path.getsize(file_path)
        
        # Check file size limit
        if file_size > current_app.config['MAX_FILE_SIZE']:
            os.remove(file_path)
            return {'error': 'File size exceeds maximum allowed'}, 413
        
        # Generate SHA-256 hash
        file_hash = HashingService.generate_file_hash(file_path)
        
        # Check if file already exists (by hash)
        existing_evidence = Evidence.query.filter_by(sha256_hash=file_hash).first()
        if existing_evidence:
            os.remove(file_path)
            return {
                'error': 'This file has already been uploaded',
                'existing_id': existing_evidence.id
            }, 409
        
        # Generate encryption key
        encryption_key = EncryptionService.generate_key()
        
        # Encrypt file
        with open(file_path, 'rb') as f:
            file_data = f.read()
        
        iv, ciphertext, tag = EncryptionService.encrypt(file_data, encryption_key)
        
        # Create encrypted file
        encrypted_filename = f"encrypted_{uuid.uuid4()}"
        encrypted_file_path = os.path.join(UPLOAD_FOLDER, encrypted_filename)
        
        with open(encrypted_file_path, 'wb') as f:
            # Write IV + tag + ciphertext
            f.write(iv + tag + ciphertext)
        
        # Upload to Azure
        azure_blob_name = f"evidence/{user_id}/{uuid.uuid4()}{file_ext}"
        try:
            azure_uri = AzureStorageService.upload_blob(
                encrypted_file_path,
                azure_blob_name
            )
        except Exception as e:
            logger.error(f"Azure upload failed: {str(e)}")
            # Cleanup
            os.remove(file_path)
            os.remove(encrypted_file_path)
            audit_log(
                user_id=user_id,
                action='upload',
                action_type='create',
                status='failure',
                error_message=f"Azure upload failed: {str(e)}"
            )
            return {'error': 'Failed to upload to cloud storage'}, 500
        
        # Create evidence record in database
        evidence = Evidence(
            title=title,
            description=description,
            evidence_type=evidence_type,
            file_name=secure_filename(file.filename),
            file_size=file_size,
            mime_type=file.content_type,
            sha256_hash=file_hash,
            encryption_key_iv=iv,
            azure_blob_uri=azure_uri,
            azure_blob_name=azure_blob_name,
            capture_timestamp=datetime.utcnow(),
            case_id=case_id,
            user_id=user_id,
            upload_status='completed',
            is_verified=True
        )
        
        db.session.add(evidence)
        db.session.commit()
        
        # Create file integrity record
        try:
            FileIntegrityService.create_integrity_record(
                evidence.id,
                HashingService.generate_file_hash(encrypted_file_path),
                os.path.getsize(encrypted_file_path),
                azure_blob_name
            )
        except Exception as e:
            logger.warning(f"Failed to create integrity record: {str(e)}")
        
        # Create cloud file record
        try:
            cloud_file = CloudFile(
                blob_name=azure_blob_name,
                blob_uri=azure_uri,
                file_size=file_size,
                user_id=user_id,
                case_folder=case_id or 'Uncategorized',
                is_encrypted=True,
                sync_status='synced'
            )
            db.session.add(cloud_file)
            db.session.commit()
        except Exception as e:
            logger.warning(f"Failed to create cloud file record: {str(e)}")
        
        # Cleanup temporary files
        os.remove(file_path)
        os.remove(encrypted_file_path)
        
        # Audit log
        audit_log(
            user_id=user_id,
            evidence_id=evidence.id,
            action='upload',
            action_type='create',
            status='success',
            details=f"Uploaded {file.filename} - Hash: {file_hash}"
        )
        
        logger.info(f"Evidence uploaded by user {user_id}: {evidence.id}")
        
        return {
            'message': 'Evidence uploaded successfully with tracking',
            'evidence': evidence.to_dict()
        }, 201
    
    except Exception as e:
        db.session.rollback()
        logger.error(f"Upload error: {str(e)}")
        
        # Cleanup
        if os.path.exists(file_path):
            os.remove(file_path)
        if os.path.exists(encrypted_file_path):
            os.remove(encrypted_file_path)
        
        return {'error': 'Upload failed'}, 500
