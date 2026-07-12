from azure.storage.blob import BlobServiceClient, generate_blob_sas, BlobSasPermissions
from datetime import datetime, timedelta
from flask import current_app
import logging

logger = logging.getLogger(__name__)


class AzureStorageService:
    """Service for Azure Blob Storage operations"""
    
    @staticmethod
    def get_blob_service_client():
        """Get Azure Blob Service Client"""
        account_name = current_app.config.get('AZURE_STORAGE_ACCOUNT_NAME')
        account_key = current_app.config.get('AZURE_STORAGE_ACCOUNT_KEY')
        
        if not account_name or not account_key:
            raise ValueError("Azure Storage credentials not configured")
        
        connection_string = (
            f"DefaultEndpointsProtocol=https;"
            f"AccountName={account_name};"
            f"AccountKey={account_key};"
            f"EndpointSuffix=core.windows.net"
        )
        
        return BlobServiceClient.from_connection_string(connection_string)
    
    @staticmethod
    def get_container_client(container_name=None):
        """Get Azure Container Client"""
        if container_name is None:
            container_name = current_app.config.get('AZURE_CONTAINER_NAME', 'evidence-storage')
        
        blob_service_client = AzureStorageService.get_blob_service_client()
        return blob_service_client.get_container_client(container_name)
    
    @staticmethod
    def upload_blob(file_path, blob_name, container_name=None):
        """
        Upload file to Azure Blob Storage
        
        Args:
            file_path: path to file to upload
            blob_name: name for blob in storage
            container_name: target container name
        
        Returns:
            str: blob URI
        """
        try:
            container_client = AzureStorageService.get_container_client(container_name)
            
            with open(file_path, 'rb') as data:
                blob_client = container_client.upload_blob(blob_name, data, overwrite=True)
            
            logger.info(f"Successfully uploaded blob: {blob_name}")
            return blob_client.url
        
        except Exception as e:
            logger.error(f"Error uploading blob: {str(e)}")
            raise
    
    @staticmethod
    def upload_blob_from_stream(file_stream, blob_name, container_name=None):
        """
        Upload file from stream to Azure Blob Storage
        
        Args:
            file_stream: file-like object
            blob_name: name for blob in storage
            container_name: target container name
        
        Returns:
            str: blob URI
        """
        try:
            container_client = AzureStorageService.get_container_client(container_name)
            blob_client = container_client.upload_blob(blob_name, file_stream, overwrite=True)
            
            logger.info(f"Successfully uploaded blob from stream: {blob_name}")
            return blob_client.url
        
        except Exception as e:
            logger.error(f"Error uploading blob from stream: {str(e)}")
            raise
    
    @staticmethod
    def download_blob(blob_name, output_path, container_name=None):
        """
        Download blob from Azure Storage
        
        Args:
            blob_name: name of blob to download
            output_path: path to save downloaded file
            container_name: source container name
        """
        try:
            container_client = AzureStorageService.get_container_client(container_name)
            blob_client = container_client.get_blob_client(blob_name)
            
            with open(output_path, 'wb') as download_file:
                download_file.write(blob_client.download_blob().readall())
            
            logger.info(f"Successfully downloaded blob: {blob_name}")
        
        except Exception as e:
            logger.error(f"Error downloading blob: {str(e)}")
            raise
    
    @staticmethod
    def download_blob_stream(blob_name, container_name=None):
        """
        Download blob as stream
        
        Args:
            blob_name: name of blob to download
            container_name: source container name
        
        Returns:
            bytes: blob data
        """
        try:
            container_client = AzureStorageService.get_container_client(container_name)
            blob_client = container_client.get_blob_client(blob_name)
            
            data = blob_client.download_blob().readall()
            logger.info(f"Successfully downloaded blob stream: {blob_name}")
            
            return data
        
        except Exception as e:
            logger.error(f"Error downloading blob stream: {str(e)}")
            raise
    
    @staticmethod
    def delete_blob(blob_name, container_name=None):
        """
        Delete blob from Azure Storage
        
        Args:
            blob_name: name of blob to delete
            container_name: source container name
        """
        try:
            container_client = AzureStorageService.get_container_client(container_name)
            container_client.delete_blob(blob_name)
            
            logger.info(f"Successfully deleted blob: {blob_name}")
        
        except Exception as e:
            logger.error(f"Error deleting blob: {str(e)}")
            raise
    
    @staticmethod
    def get_blob_properties(blob_name, container_name=None):
        """
        Get blob properties
        
        Args:
            blob_name: name of blob
            container_name: source container name
        
        Returns:
            dict: blob properties
        """
        try:
            container_client = AzureStorageService.get_container_client(container_name)
            blob_client = container_client.get_blob_client(blob_name)
            
            properties = blob_client.get_blob_properties()
            
            return {
                'name': blob_name,
                'size': properties.size,
                'created': properties.creation_time.isoformat(),
                'last_modified': properties.last_modified.isoformat(),
                'content_type': properties.content_settings.content_type,
                'etag': properties.etag
            }
        
        except Exception as e:
            logger.error(f"Error getting blob properties: {str(e)}")
            raise
    
    @staticmethod
    def generate_sas_url(blob_name, expiration_hours=24, container_name=None):
        """
        Generate SAS URL for secure temporary access to blob
        
        Args:
            blob_name: name of blob
            expiration_hours: how long SAS URL is valid (default 24 hours)
            container_name: source container name
        
        Returns:
            str: SAS URL for blob
        """
        try:
            account_name = current_app.config.get('AZURE_STORAGE_ACCOUNT_NAME')
            account_key = current_app.config.get('AZURE_STORAGE_ACCOUNT_KEY')
            
            if container_name is None:
                container_name = current_app.config.get('AZURE_CONTAINER_NAME', 'evidence-storage')
            
            # Generate SAS token
            sas_token = generate_blob_sas(
                account_name=account_name,
                container_name=container_name,
                blob_name=blob_name,
                account_key=account_key,
                permission=BlobSasPermissions(read=True),
                expiry=datetime.utcnow() + timedelta(hours=expiration_hours)
            )
            
            # Construct SAS URL
            sas_url = (
                f"https://{account_name}.blob.core.windows.net/"
                f"{container_name}/{blob_name}?{sas_token}"
            )
            
            logger.info(f"Generated SAS URL for blob: {blob_name}")
            return sas_url
        
        except Exception as e:
            logger.error(f"Error generating SAS URL: {str(e)}")
            raise
    
    @staticmethod
    def list_blobs(container_name=None, prefix=None):
        """
        List blobs in container
        
        Args:
            container_name: container name
            prefix: optional prefix filter
        
        Returns:
            list: list of blob names
        """
        try:
            container_client = AzureStorageService.get_container_client(container_name)
            
            blobs = []
            for blob in container_client.list_blobs(name_starts_with=prefix):
                blobs.append(blob.name)
            
            return blobs
        
        except Exception as e:
            logger.error(f"Error listing blobs: {str(e)}")
            raise
