# Quick Start Guide

## 🚀 Get Running in 5 Minutes

### Prerequisites
- Python 3.8+
- Node.js 14+
- MySQL 8.0+
- Azure Storage Account

---

## Terminal 1: Backend Setup

```bash
# Navigate to backend
cd backend

# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # macOS/Linux

# Install dependencies
pip install -r requirements.txt

# Copy and edit environment file
copy .env.example .env
# Edit .env with your MySQL and Azure credentials

# Run backend
python run.py
```

**Backend ready at**: `http://localhost:5000`

---

## Terminal 2: Frontend Setup

```bash
# Navigate to frontend
cd frontend

# Install dependencies
npm install

# Copy and edit environment file
copy .env.example .env
# Edit .env to match backend URL

# Start frontend
npm start
```

**Frontend ready at**: `http://localhost:3000`

---

## 🌐 Access the Application

1. Open browser: `http://localhost:3000`
2. Register a new account
3. Login with your credentials
4. Start uploading evidence!

---

## 🔐 Key Features

- ✅ **AES-256 Encryption** - All files encrypted before upload
- ✅ **SHA-256 Hashing** - Integrity verification
- ✅ **Azure Blob Storage** - Secure cloud storage
- ✅ **JWT Authentication** - Secure user sessions
- ✅ **Audit Logging** - Track all operations
- ✅ **User Management** - Role-based access control

---

## 📋 Default Admin Account

After database setup, create admin:

```sql
INSERT INTO users (id, username, email, password_hash, first_name, last_name, role, is_active)
VALUES (
  UUID(),
  'admin',
  'admin@evidence.local',
  'hashed_password_here',
  'Admin',
  'User',
  'admin',
  TRUE
);
```

---

## 🔧 Configuration Files

- **Backend**: `backend/.env`
- **Frontend**: `frontend/.env`
- **Database**: See `DATABASE_SETUP.md`
- **Azure**: See `AZURE_SETUP.md`

---

## 📚 Full Documentation

- [INSTALLATION.md](INSTALLATION.md) - Detailed setup guide
- [DATABASE_SETUP.md](DATABASE_SETUP.md) - Database configuration
- [AZURE_SETUP.md](AZURE_SETUP.md) - Azure integration
- [README.md](README.md) - Project overview

---

## 🆘 Quick Troubleshooting

| Problem | Solution |
|---------|----------|
| Port 5000 in use | Change `FLASK_PORT` in `.env` |
| Port 3000 in use | Run `npm start -- --port 3001` |
| MySQL connection error | Verify credentials in `DATABASE_URL` |
| CORS error | Check frontend API URL matches backend |
| No blobs in Azure | Verify Azure credentials in `.env` |

---

## ✅ Test the System

1. **Register**: Create test account at http://localhost:3000/register
2. **Login**: Login with your credentials
3. **Upload**: Upload a test file at http://localhost:3000/upload
4. **Verify**: Check file appears in evidence list
5. **Download**: Generate download link with SAS token

---

## 🎯 Next Steps

After getting running:

1. Review [AZURE_SETUP.md](AZURE_SETUP.md) for production Azure config
2. Set up proper database backups
3. Configure user roles and permissions
4. Set up monitoring and alerts
5. Plan production deployment

---

## 📞 Support

For detailed troubleshooting, see [INSTALLATION.md](INSTALLATION.md)

Enjoy your secure evidence management system! 🔐
