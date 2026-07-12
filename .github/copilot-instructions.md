<!-- Secure Digital Evidence Management System - Copilot Instructions -->

## Project Setup Progress

- [x] Project Requirements Clarified
- [x] Workspace Structure Scaffolded
- [ ] Frontend (React) Setup
- [ ] Backend (Python Flask) Setup
- [ ] Database Configuration
- [ ] Azure Integration Setup
- [ ] Encryption & Security Modules
- [ ] Project Compilation & Testing
- [ ] Launch Configuration
- [ ] Documentation Complete

## Project Context

**Secure Digital Evidence Management System for Public Safety Applications**

### Technology Stack:
- **Frontend**: React.js (GUI for uploading evidence)
- **Backend**: Python Flask (encryption, Azure integration, database)
- **Database**: MySQL (metadata storage)
- **Cloud Storage**: Microsoft Azure Blob Storage
- **Security**: AES-256 encryption, SHA-256 hashing, JWT authentication
- **Hardware Interface**: ESP32 microcontroller (handled by hardware team)

### Key Components to Implement:
1. React GUI with file upload interface
2. Flask backend with encryption/decryption services
3. Azure Blob Storage integration
4. MySQL database for metadata
5. JWT-based authentication system
6. Evidence integrity verification

### Team Status:
- Hardware/Sensor Part: ✅ COMPLETE (Friend's responsibility)
  - Object detection from sensor
  - Trigger to laptop
  - Video recording via webcam
- Software Part: 🔄 IN PROGRESS (Your responsibility)
  - Encryption & cloud storage implementation
  - GUI for evidence management
  - Database setup

---

## Instructions for Implementation

### Step 1: Frontend Setup
1. Initialize React application
2. Create evidence upload form component
3. Implement file input and preview
4. Add progress tracking for uploads
5. Create metadata input form (title, description, evidence type)

### Step 2: Backend Setup
1. Initialize Flask application with blueprints
2. Create encryption service (AES-256)
3. Create hashing service (SHA-256)
4. Create Azure Blob Storage client
5. Create database models for metadata
6. Create authentication middleware

### Step 3: Database Configuration
1. Design MySQL schema for evidence metadata
2. Set up connection pooling
3. Create ORM models (SQLAlchemy)
4. Set up migrations

### Step 4: Azure Integration
1. Configure Azure credentials
2. Create blob storage client
3. Implement upload/download functions
4. Add SAS token generation for secure access

### Step 5: Security Implementation
1. Implement AES encryption for file data
2. Implement SHA-256 hashing
3. Add JWT token generation
4. Implement user authentication
5. Add role-based access control

---

## Important Notes

- Store Azure credentials in environment variables (.env file)
- Never commit sensitive credentials to version control
- Use HTTPS for all API communications
- Implement rate limiting on API endpoints
- Add comprehensive logging for audit trails
- All uploads must be encrypted before Azure storage
