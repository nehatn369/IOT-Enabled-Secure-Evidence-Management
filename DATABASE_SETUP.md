# Database Setup Guide

## MySQL Schema for Evidence Management System

### Database Creation

```sql
-- Create database
CREATE DATABASE evidence_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE evidence_db;
```

### Tables

#### 1. Users Table
```sql
CREATE TABLE users (
  id VARCHAR(36) PRIMARY KEY,
  username VARCHAR(120) UNIQUE NOT NULL,
  email VARCHAR(120) UNIQUE NOT NULL,
  password_hash VARCHAR(255) NOT NULL,
  first_name VARCHAR(120),
  last_name VARCHAR(120),
  role VARCHAR(50) DEFAULT 'viewer',
  is_active BOOLEAN DEFAULT TRUE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  INDEX idx_username (username),
  INDEX idx_email (email)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

#### 2. Evidence Table
```sql
CREATE TABLE evidence (
  id VARCHAR(36) PRIMARY KEY,
  title VARCHAR(255) NOT NULL,
  description TEXT,
  evidence_type VARCHAR(50) NOT NULL,
  file_name VARCHAR(255) NOT NULL,
  file_size INT,
  mime_type VARCHAR(50),
  sha256_hash VARCHAR(64) UNIQUE NOT NULL,
  encryption_key_iv LONGBLOB,
  azure_blob_uri VARCHAR(512) UNIQUE,
  azure_blob_name VARCHAR(255),
  capture_timestamp DATETIME NOT NULL,
  gps_location VARCHAR(255),
  case_id VARCHAR(100),
  evidence_chain TEXT,
  user_id VARCHAR(36) NOT NULL,
  upload_status VARCHAR(50) DEFAULT 'pending',
  is_verified BOOLEAN DEFAULT FALSE,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE,
  INDEX idx_title (title),
  INDEX idx_case_id (case_id),
  INDEX idx_sha256_hash (sha256_hash),
  INDEX idx_azure_blob_name (azure_blob_name),
  INDEX idx_user_id (user_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

#### 3. Audit Logs Table
```sql
CREATE TABLE audit_logs (
  id VARCHAR(36) PRIMARY KEY,
  user_id VARCHAR(36),
  evidence_id VARCHAR(36),
  action VARCHAR(100) NOT NULL,
  action_type VARCHAR(50),
  details TEXT,
  ip_address VARCHAR(50),
  user_agent VARCHAR(255),
  status VARCHAR(50) DEFAULT 'success',
  error_message TEXT,
  created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
  FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
  FOREIGN KEY (evidence_id) REFERENCES evidence(id) ON DELETE SET NULL,
  INDEX idx_user_id (user_id),
  INDEX idx_evidence_id (evidence_id),
  INDEX idx_action (action),
  INDEX idx_created_at (created_at)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
```

## Quick Setup

### 1. Using MySQL Command Line

```bash
# Login to MySQL
mysql -u root -p

# Run the database creation scripts
```

### 2. Database Configuration

Update your backend `.env` file:

```bash
DATABASE_URL=mysql+pymysql://root:your_password@localhost:3306/evidence_db
```

## Connection String Examples

- **MySQL**: `mysql+pymysql://username:password@host:port/database_name`
- **Local Development**: `mysql+pymysql://root:password@localhost:3306/evidence_db`
- **With Specific Port**: `mysql+pymysql://user:pass@192.168.1.100:3306/evidence_db`

## Testing the Connection

```python
from sqlalchemy import create_engine

engine = create_engine('mysql+pymysql://root:password@localhost:3306/evidence_db')
connection = engine.connect()
print("Connection successful!")
connection.close()
```

## Performance Optimization

### Indexes
The tables include strategic indexes on frequently queried columns:
- User lookups by username/email
- Evidence lookups by hash, case ID, and user
- Audit log filtering by user, evidence, and timestamps

### Connection Pooling
The Flask app is configured with connection pooling:
```python
SQLALCHEMY_ENGINE_OPTIONS = {
    'pool_size': 10,
    'pool_recycle': 3600,
    'pool_pre_ping': True,
}
```

## Backup and Recovery

### Backup Database
```bash
mysqldump -u root -p evidence_db > evidence_db_backup.sql
```

### Restore Database
```bash
mysql -u root -p evidence_db < evidence_db_backup.sql
```

## User Roles

- **admin**: Full access to all evidence and user management
- **uploader**: Can upload and manage their own evidence
- **viewer**: Can only view evidence (read-only access)
