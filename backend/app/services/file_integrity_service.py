import hashlib
import logging
from datetime import datetime
from app import db
from app.models import FileIntegrity, CloudFile, Evidence
from app.services.azure_service import AzureStorageService

logger = logging.getLogger(__name__)


class FileIntegrityService:
    """Service for tracking file integrity and detecting tampering"""
    
    @staticmethod
    def calculate_file_hash(data):
        """Calculate SHA-256 hash of data"""
        if isinstance(data, str):
            data = data.encode('utf-8')
        return hashlib.sha256(data).hexdigest()
    
    @staticmethod
    def create_integrity_record(evidence_id, file_hash, file_size, azure_blob_name):
        """Create a new file integrity record"""
        try:
            integrity = FileIntegrity(
                evidence_id=evidence_id,
                file_hash=file_hash,
                file_size=file_size,
                azure_blob_name=azure_blob_name,
                check_timestamp=datetime.utcnow()
            )
            db.session.add(integrity)
            db.session.commit()
            
            logger.info(f"Created integrity record for evidence {evidence_id}")
            return integrity
        except Exception as e:
            logger.error(f"Error creating integrity record: {str(e)}")
            db.session.rollback()
            raise
    
    @staticmethod
    def verify_file_integrity(evidence_id):
        """Verify if a file has been tampered with"""
        try:
            evidence = Evidence.query.get(evidence_id)
            if not evidence:
                return {'tampered': False, 'message': 'Evidence not found'}
            
            # Download file from Azure
            try:
                file_data = AzureStorageService.download_blob_stream(
                    evidence.azure_blob_name
                )
            except Exception as e:
                logger.error(f"Failed to download blob: {str(e)}")
                return {'tampered': None, 'message': 'Failed to download file from cloud'}
            
            # Calculate current hash
            current_hash = FileIntegrityService.calculate_file_hash(file_data)
            
            # Get last integrity record
            last_record = FileIntegrity.query.filter_by(
                evidence_id=evidence_id
            ).order_by(FileIntegrity.check_timestamp.desc()).first()
            
            # Check if hash matches
            if last_record:
                is_tampered = current_hash != last_record.file_hash
                
                if is_tampered:
                    # Create a new integrity record showing tampering
                    tampered_record = FileIntegrity(
                        evidence_id=evidence_id,
                        file_hash=current_hash,
                        file_size=len(file_data),
                        azure_blob_name=evidence.azure_blob_name,
                        is_tampered=True,
                        previous_hash=last_record.file_hash,
                        tamper_details=f"Hash mismatch detected. Previous: {last_record.file_hash}, Current: {current_hash}",
                        check_timestamp=datetime.utcnow()
                    )
                    db.session.add(tampered_record)
                    db.session.commit()
                    
                    logger.warning(f"Tampering detected for evidence {evidence_id}")
                    return {
                        'tampered': True,
                        'message': 'File has been modified',
                        'previous_hash': last_record.file_hash,
                        'current_hash': current_hash
                    }
                else:
                    # Update last verification time
                    last_record.check_timestamp = datetime.utcnow()
                    db.session.commit()
                    
                    logger.info(f"File integrity verified for evidence {evidence_id}")
                    return {
                        'tampered': False,
                        'message': 'File integrity verified',
                        'hash': current_hash
                    }
            else:
                # First verification, just record it
                FileIntegrityService.create_integrity_record(
                    evidence_id,
                    current_hash,
                    len(file_data),
                    evidence.azure_blob_name
                )
                return {
                    'tampered': False,
                    'message': 'Initial integrity record created',
                    'hash': current_hash
                }
        
        except Exception as e:
            logger.error(f"Error verifying file integrity: {str(e)}")
            return {'tampered': None, 'message': str(e)}
    
    @staticmethod
    def get_integrity_history(evidence_id):
        """Get integrity check history for a file"""
        try:
            records = FileIntegrity.query.filter_by(
                evidence_id=evidence_id
            ).order_by(FileIntegrity.check_timestamp.desc()).all()
            
            return [record.to_dict() for record in records]
        except Exception as e:
            logger.error(f"Error getting integrity history: {str(e)}")
            raise


class CloudSyncService:
    """Service for syncing files from Azure cloud to database"""
    
    @staticmethod
    def sync_cloud_files_to_db(user_id=None, container_name=None):
        """Sync all cloud files to CloudFile table"""
        try:
            # Get all blobs from Azure
            blobs = AzureStorageService.list_blobs(container_name)
            
            synced_count = 0
            for blob in blobs:
                try:
                    # Parse blob name to extract metadata
                    # Format: evidence/{user_id}/{timestamp}_{filename}
                    parts = blob.name.split('/')
                    
                    # Check if already exists
                    existing = CloudFile.query.filter_by(
                        blob_name=blob.name
                    ).first()
                    
                    if not existing:
                        cloud_file = CloudFile(
                            blob_name=blob.name,
                            blob_uri=blob.url if hasattr(blob, 'url') else f"https://{AzureStorageService.get_blob_service_client().account_name}.blob.core.windows.net/{container_name or 'evidence-storage'}/{blob.name}",
                            file_size=blob.size if hasattr(blob, 'size') else 0,
                            user_id=user_id or parts[1] if len(parts) > 1 else 'unknown',
                            case_folder=parts[0] if parts else 'Uncategorized',
                            is_encrypted=blob.name.endswith('.enc'),
                            sync_status='synced',
                            last_verified=datetime.utcnow()
                        )
                        db.session.add(cloud_file)
                        synced_count += 1
                    else:
                        # Update existing
                        existing.sync_status = 'synced'
                        existing.last_verified = datetime.utcnow()
                
                except Exception as e:
                    logger.warning(f"Error syncing blob {blob.name}: {str(e)}")
                    continue
            
            db.session.commit()
            logger.info(f"Successfully synced {synced_count} files from cloud")
            return synced_count
        
        except Exception as e:
            logger.error(f"Error syncing cloud files: {str(e)}")
            db.session.rollback()
            raise
    
    @staticmethod
    def get_cloud_files_for_user(user_id):
        """Get all cloud files for a user"""
        try:
            files = CloudFile.query.filter_by(user_id=user_id).order_by(
                CloudFile.uploaded_at.desc()
            ).all()
            
            return [file.to_dict() for file in files]
        except Exception as e:
            logger.error(f"Error getting cloud files: {str(e)}")
            raise
    
    @staticmethod
    def cleanup_cloud_files(user_id):
        """Verify and cleanup cloud files - remove deleted ones from DB"""
        try:
            cloud_files = CloudFile.query.filter_by(user_id=user_id).all()
            
            deleted_count = 0
            for cloud_file in cloud_files:
                try:
                    # Try to get blob properties
                    AzureStorageService.get_blob_properties(cloud_file.blob_name)
                except:
                    # Blob doesn't exist, remove from DB
                    db.session.delete(cloud_file)
                    deleted_count += 1
            
            db.session.commit()
            logger.info(f"Cleaned up {deleted_count} files from database")
            return deleted_count
        
        except Exception as e:
            logger.error(f"Error cleaning up cloud files: {str(e)}")
            db.session.rollback()
            raise
