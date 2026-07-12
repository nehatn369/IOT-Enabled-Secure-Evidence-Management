# Secure Digital Evidence Management System

A comprehensive system for managing digital evidence in public safety applications with real-time object detection, encrypted cloud storage, and cryptographic validation.

## 📋 Project Overview

This system combines IoT-based sensing with secure cloud storage to create a reliable digital evidence management framework. Evidence collected through hardware sensors is encrypted and stored in Azure with hash verification to ensure authenticity and integrity.

### System Architecture

```
Hardware (ESP32 + Sensors)
        ↓
    Trigger Signal
        ↓
Laptop Application (Python + PySerial)
        ↓
    Video Capture (OpenCV + Webcam)
        ↓
React GUI (Evidence Upload)
        ↓
Python Backend (Encryption & Processing)
        ↓
├── AES-256 Encryption
├── SHA-256 Hashing
└── Azure Blob Storage
        ↓
MySQL Database (Metadata)
```

## 🛠️ Technology Stack

### Frontend
- **React.js** - GUI for evidence upload and management
- **Axios** - HTTP client for API communication
- **Bootstrap/Material-UI** - UI components

### Backend
- **Python 3.8+** - Main application language
- **Flask** - Web framework
- **SQLAlchemy** - ORM for database operations
- **PyCryptodome** - Cryptographic operations
- **azure-storage-blob** - Azure integration
- **MySQL** - Metadata database

### Security
- **AES-256** - Data encryption
- **SHA-256** - Data hashing
- **JWT** - Authentication tokens
- **SSL/TLS** - Encrypted communication

## 📁 Project Structure

```
Secure_storage/
├── frontend/                 # React GUI application
│   ├── src/
│   │   ├── components/      # React components
│   │   ├── pages/           # Page components
│   │   ├── services/        # API services
│   │   └── App.js           # Main app component
│   └── package.json
├── backend/                  # Python Flask API
│   ├── app/
│   │   ├── __init__.py
│   │   ├── routes/          # API endpoints
│   │   ├── models/          # Database models
│   │   ├── services/        # Business logic
│   │   └── utils/           # Utilities
│   ├── config.py            # Configuration
│   ├── requirements.txt      # Python dependencies
│   └── run.py               # Application entry point
├── .github/
│   └── copilot-instructions.md
└── README.md
```

## 🚀 Quick Start

### Prerequisites
- Node.js 14+ and npm
- Python 3.8+
- MySQL 8.0+
- Azure account with Blob Storage access

### Environment Setup

1. **Clone/Setup Repository**
   ```bash
   cd Secure_storage
   ```

2. **Create `.env` file in backend directory**
   ```bash
   # Azure Configuration
   AZURE_STORAGE_ACCOUNT_NAME=your_account_name
   AZURE_STORAGE_ACCOUNT_KEY=your_account_key
   AZURE_CONTAINER_NAME=evidence-storage
   
   # MySQL Configuration
   DB_HOST=localhost
   DB_USER=root
   DB_PASSWORD=your_password
   DB_NAME=evidence_db
   
   # Application Configuration
   FLASK_ENV=development
   SECRET_KEY=your_secret_key
   JWT_SECRET_KEY=your_jwt_secret
   ```

3. **Install Backend Dependencies**
   ```bash
   cd backend
   pip install -r requirements.txt
   python run.py
   ```

4. **Install Frontend Dependencies**
   ```bash
   cd frontend
   npm install
   npm start
   ```

## 📝 Implementation Roadmap

### Phase 1: Backend Setup ✅ IN PROGRESS
- [x] Project structure
- [ ] Flask application initialization
- [ ] Database models
- [ ] Encryption/decryption services
- [ ] Azure integration
- [ ] API endpoints

### Phase 2: Frontend Development
- [ ] React components
- [ ] Upload interface
- [ ] Metadata form
- [ ] Evidence viewer
- [ ] User dashboard

### Phase 3: Integration & Testing
- [ ] API integration testing
- [ ] End-to-end encryption testing
- [ ] Azure upload verification
- [ ] Security auditing

### Phase 4: Deployment
- [ ] Docker containerization
- [ ] Deployment to cloud
- [ ] Load testing
- [ ] Documentation

## 🔐 Security Features

- **Encryption**: AES-256 encryption for all evidence files before cloud storage
- **Integrity**: SHA-256 hash generation for tamper detection
- **Authentication**: JWT-based user authentication
- **Access Control**: Role-based access control (RBAC)
- **Audit Trail**: Comprehensive logging of all operations
- **Secure Communication**: TLS/SSL for all data transmission

## 📚 API Documentation

[API Documentation will be added after backend implementation]

## 🧪 Testing

```bash
# Backend tests
cd backend
pytest tests/

# Frontend tests
cd frontend
npm test
```

## 📖 Database Schema

[Database schema documentation will be added during backend setup]

## 🤝 Contributing

This project is developed as a collaborative effort:
- **Hardware Lead**: Your friend (sensor, ESP32, video capture)
- **Software Lead**: You (encryption, cloud storage, database, GUI)

## 📞 Support & Documentation

For questions or issues, refer to:
- [Azure Blob Storage Documentation](https://docs.microsoft.com/en-us/azure/storage/blobs/)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [React Documentation](https://reactjs.org/docs/)

## ⚖️ License

This project is designed for public safety applications. All data handling complies with relevant regulations and data protection standards.

---

**Status**: 🔄 IN DEVELOPMENT
**Last Updated**: May 4, 2026
