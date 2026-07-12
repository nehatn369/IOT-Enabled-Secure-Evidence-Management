# Azure Integration Setup Guide

## Overview
This guide explains how to configure Microsoft Azure Blob Storage for the Evidence Management System.

## Prerequisites
- Azure Account (https://portal.azure.com/#home)
- Azure Subscription
- Access to Azure Storage services

## Step 1: Create Azure Storage Account

### Via Azure Portal
1. Go to [Azure Portal](https://portal.azure.com)
2. Click "Create a resource" → Search for "Storage account"
3. Click "Storage account" → Create
4. Fill in the details:
   - **Subscription**: Select your subscription
   - **Resource Group**: Create new (e.g., "evidence-management-rg")
   - **Storage account name**: Must be globally unique (e.g., "evidencestg2024")
   - **Region**: Choose closest to your location
   - **Performance**: Standard
   - **Redundancy**: Locally-redundant storage (LRS) or Geo-redundant (GRS)
5. Review and Create

### Via Azure CLI
```bash
az storage account create \
  --name evidencestg2024 \
  --resource-group evidence-management-rg \
  --location eastus \
  --sku Standard_LRS
```

## Step 2: Get Access Keys

1. Navigate to your Storage Account
2. Go to "Settings" → "Access keys"
3. Copy:
   - **Storage account name** (from the left panel)
   - **Key1** (connection key)
4. Store these securely in your `.env` file

```
AZURE_STORAGE_ACCOUNT_NAME=your_storage_account_name
AZURE_STORAGE_ACCOUNT_KEY=your_access_key_1
```

## Step 3: Create Container

### Via Azure Portal
1. In your Storage Account, go to "Containers"
2. Click "+ Container"
3. Name: `evidence-storage`
4. Public access level: Private
5. Create

### Via Azure CLI
```bash
az storage container create \
  --account-name evidencestg2024 \
  --name evidence-storage \
  --account-key your_access_key_1
```

### Via Python
```python
from azure.storage.blob import BlobServiceClient

connection_string = "DefaultEndpointsProtocol=https;AccountName=evidencestg2024;AccountKey=your_key;EndpointSuffix=core.windows.net"
blob_service_client = BlobServiceClient.from_connection_string(connection_string)
container_client = blob_service_client.create_container(name="evidence-storage")
```

## Step 4: Configure Backend

### Update `.env` file
```bash
# Azure Storage Configuration
AZURE_STORAGE_ACCOUNT_NAME=evidencestg2024
AZURE_STORAGE_ACCOUNT_KEY=your_access_key_here
AZURE_CONTAINER_NAME=evidence-storage
```

### Update `config.py` (already configured)
```python
AZURE_STORAGE_ACCOUNT_NAME = os.getenv('AZURE_STORAGE_ACCOUNT_NAME')
AZURE_STORAGE_ACCOUNT_KEY = os.getenv('AZURE_STORAGE_ACCOUNT_KEY')
AZURE_CONTAINER_NAME = os.getenv('AZURE_CONTAINER_NAME', 'evidence-storage')
```

## Step 5: Test Connection

```python
from app.services.azure_service import AzureStorageService

# Test connection
try:
    blobs = AzureStorageService.list_blobs()
    print("Connection successful!")
    print(f"Blobs in container: {blobs}")
except Exception as e:
    print(f"Connection failed: {e}")
```

## Step 6: Security Best Practices

### Enable Storage Account Firewall
1. Go to Storage Account → "Networking"
2. Set "Public network access" to "Disabled" or "Selected networks"
3. Add your IP address to "Firewall"

### Use SAS Tokens Instead of Keys
```python
from azure.storage.blob import generate_blob_sas, BlobSasPermissions
from datetime import datetime, timedelta

sas_token = generate_blob_sas(
    account_name='your_account_name',
    container_name='evidence-storage',
    blob_name='evidence/file.mp4',
    account_key='your_account_key',
    permission=BlobSasPermissions(read=True),
    expiry=datetime.utcnow() + timedelta(hours=24)
)
```

### Enable Encryption at Rest
- Azure Storage automatically encrypts data at rest
- Verify: Storage Account → "Encryption" tab

### Enable Soft Delete
1. Storage Account → "Data protection"
2. Enable "Blob soft delete" (30 days minimum)
3. Enable "Container soft delete" (7 days minimum)

## Step 7: Cost Optimization

### Set Up Lifecycle Management
1. Storage Account → "Lifecycle management"
2. Add rules to:
   - Move old blobs to Cool tier after 30 days
   - Move to Archive tier after 90 days
   - Delete after 365 days

```json
{
  "rules": [
    {
      "name": "archive-old-evidence",
      "enabled": true,
      "type": "Lifecycle",
      "definition": {
        "filters": {
          "blobTypes": ["blockBlob"]
        },
        "actions": {
          "baseBlob": {
            "tierToCool": {
              "daysAfterModificationGreaterThan": 30
            },
            "tierToArchive": {
              "daysAfterModificationGreaterThan": 90
            }
          }
        }
      }
    }
  ]
}
```

## Troubleshooting

### Connection String Not Working
- Verify storage account name and key
- Check if storage account still exists
- Verify firewall settings aren't blocking connection

### Authentication Failed
- Ensure you're using the latest Azure SDK
- Re-generate access keys if needed
- Check for special characters in the key

### Slow Upload Speeds
- Check your internet connection
- Use multiple parallel uploads
- Consider using ExpressRoute for large volumes

### Quota Exceeded
- Check storage account capacity limits
- Review Azure subscription limits
- Set up alerting for capacity warnings

## Monitoring and Logging

### Enable Diagnostics
1. Storage Account → "Diagnostic settings"
2. Enable logging for read, write, and delete operations
3. Store logs in Log Analytics or Event Hubs

### Set Up Alerts
1. Storage Account → "Alerts"
2. Create alert rules for:
   - Failed uploads
   - High latency
   - Quota threshold exceeded

## References
- [Azure Storage Documentation](https://docs.microsoft.com/en-us/azure/storage/)
- [Azure Blob Storage SDK for Python](https://github.com/Azure/azure-sdk-for-python/tree/main/sdk/storage/azure-storage-blob)
- [Azure CLI Reference](https://docs.microsoft.com/en-us/cli/azure/storage)
