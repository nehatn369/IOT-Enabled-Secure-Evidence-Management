# Setup and Installation Guide

## 📋 Prerequisites

Before starting, ensure you have:
- Python 3.8+ installed
- Node.js 14+ and npm installed
- MySQL 8.0+ server running
- Git (optional, for version control)
- Azure account with Blob Storage access

## 🚀 Project Structure

```
Secure_storage/
├── frontend/                 # React GUI
├── backend/                  # Python Flask API
├── .github/                  # Configuration files
├── README.md                 # Main documentation
├── DATABASE_SETUP.md         # Database configuration
├── AZURE_SETUP.md           # Azure integration guide
└── INSTALLATION.md          # This file
```

---

## 🔧 Backend Setup (Python Flask)

### Step 1: Navigate to Backend Directory

```bash
cd backend
```

### Step 2: Create Python Virtual Environment

#### On Windows:
```bash
python -m venv venv
venv\Scripts\activate
```

#### On macOS/Linux:
```bash
python3 -m venv venv
source venv/bin/activate
```

### Step 3: Install Python Dependencies

```bash
pip install -r requirements.txt
```

Expected output: All packages installed successfully

### Step 4: Create Environment File

Copy the example environment file:
```bash
# On Windows
copy .env.example .env

# On macOS/Linux
cp .env.example .env
```

### Step 5: Configure `.env` File

Edit `backend/.env` with your settings:

```bash
# Flask Configuration
FLASK_ENV=development
FLASK_PORT=5000
SECRET_KEY=your-secret-key-change-this-in-production

# Database Configuration
DATABASE_URL=mysql+pymysql://root:password@localhost:3306/evidence_db

# JWT Configuration
JWT_SECRET_KEY=your-jwt-secret-key-change-this-in-production

# Azure Storage Configuration
AZURE_STORAGE_ACCOUNT_NAME=your_account_name
AZURE_STORAGE_ACCOUNT_KEY=your_account_key
AZURE_CONTAINER_NAME=evidence-storage
```

### Step 6: Setup MySQL Database

1. **Start MySQL Server** (if not running):
   ```bash
   # Windows
   net start MySQL80
   
   # macOS (with Homebrew)
   brew services start mysql-server
   
   # Linux
   sudo systemctl start mysql
   ```

2. **Create Database** (see [DATABASE_SETUP.md](DATABASE_SETUP.md) for details):
   ```bash
   mysql -u root -p < database_schema.sql
   ```

3. **Verify Connection**:
   ```bash
   mysql -u root -p
   USE evidence_db;
   SHOW TABLES;
   ```

### Step 7: Run Backend Server

```bash
python run.py
```

Expected output:
```
╔══════════════════════════════════════════════════════════╗
║   Secure Digital Evidence Management System              ║
║   Backend API Server                                     ║
╚══════════════════════════════════════════════════════════╝

Starting server on: http://localhost:5000
Environment: development
Debug Mode: True
```

**Backend is now running at**: `http://localhost:5000`

---

## 🎨 Frontend Setup (React)

### Step 1: Navigate to Frontend Directory

```bash
cd frontend
```

### Step 2: Install Node Modules

```bash
npm install
```

This will install all dependencies listed in `package.json`

### Step 3: Create Environment File

```bash
# On Windows
copy .env.example .env

# On macOS/Linux
cp .env.example .env
```

### Step 4: Configure `.env` File

Edit `frontend/.env`:

```bash
REACT_APP_API_URL=http://localhost:5000/api
REACT_APP_API_TIMEOUT=30000
```

### Step 5: Start React Development Server

```bash
npm start
```

Expected output:
```
Compiled successfully!

You can now view evidence-management-system in the browser.

  Local:            http://localhost:3000
  On Your Network:  http://192.168.x.x:3000
```

**Frontend is now running at**: `http://localhost:3000`

---

## 🔗 Connecting Frontend to Backend

1. Ensure backend is running on `http://localhost:5000`
2. Ensure frontend is running on `http://localhost:3000`
3. The frontend API calls will automatically connect to the backend

### Testing the Connection:

**Backend Health Check**:
```bash
curl http://localhost:5000/health
```

Expected response:
```json
{
  "status": "healthy",
  "message": "Evidence Management System API is running"
}
```

---

## 📝 First Time Setup Checklist

- [ ] Python virtual environment created and activated
- [ ] Backend dependencies installed
- [ ] MySQL database created and running
- [ ] `.env` file configured with credentials
- [ ] Azure Blob Storage configured (see [AZURE_SETUP.md](AZURE_SETUP.md))
- [ ] Backend server running on port 5000
- [ ] Node modules installed for frontend
- [ ] Frontend `.env` configured
- [ ] Frontend running on port 3000
- [ ] Can access http://localhost:3000 in browser

---

## 🧪 Testing the System

### 1. Test User Registration

```bash
curl -X POST http://localhost:5000/api/auth/register \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "email": "test@example.com",
    "password": "TestPassword123!",
    "first_name": "Test",
    "last_name": "User"
  }'
```

### 2. Test User Login

```bash
curl -X POST http://localhost:5000/api/auth/login \
  -H "Content-Type: application/json" \
  -d '{
    "username": "testuser",
    "password": "TestPassword123!"
  }'
```

### 3. Access Dashboard

Open browser: `http://localhost:3000` and login with testuser credentials

---

## 🐛 Troubleshooting

### Port Already in Use

If port 5000 or 3000 is already in use:

```bash
# Find process using port (macOS/Linux)
lsof -i :5000
lsof -i :3000

# Kill process
kill -9 <PID>

# Or change port in .env
FLASK_PORT=5001
REACT_APP_API_URL=http://localhost:5001/api
```

### Database Connection Error

```
Error: (pymysql.err.OperationalError) (2003, "Can't connect to MySQL server")
```

Solutions:
- Verify MySQL is running: `mysql -u root -p`
- Check DATABASE_URL in `.env`
- Ensure database exists: `mysql -u root -p -e "USE evidence_db;"`

### Module Not Found

```bash
# For Python
pip install -r requirements.txt --upgrade

# For Node.js
rm -rf node_modules package-lock.json
npm install
```

### CORS Issues

If frontend can't connect to backend:
1. Verify backend is running: `curl http://localhost:5000/health`
2. Check API_URL in frontend `.env`
3. Restart frontend: Stop and run `npm start` again

### Azure Connection Failed

- Verify credentials in `.env`
- Check if container exists in Azure
- Review [AZURE_SETUP.md](AZURE_SETUP.md)

---

## 📚 Next Steps

1. **Create first user** through the registration page
2. **Upload test evidence** through the GUI
3. **Verify encryption** by checking Azure storage
4. **Review API documentation** for advanced features
5. **Set up monitoring and logging**

---

## 📖 Documentation

- [README.md](README.md) - Project overview
- [DATABASE_SETUP.md](DATABASE_SETUP.md) - Database configuration
- [AZURE_SETUP.md](AZURE_SETUP.md) - Azure integration
- [API_DOCUMENTATION.md](API_DOCUMENTATION.md) - API endpoints (coming soon)

---

## 🆘 Getting Help

If you encounter issues:

1. Check the troubleshooting section above
2. Review relevant documentation files
3. Check backend logs: `logs/app.log`
4. Enable debug mode: Set `FLASK_ENV=debug` in backend `.env`
5. Check browser console for frontend errors (F12)

---

## ✅ Verification Checklist

After setup, verify:

- [ ] Backend server starts without errors
- [ ] Frontend loads at http://localhost:3000
- [ ] Can register a new user
- [ ] Can login with credentials
- [ ] Dashboard displays correctly
- [ ] File upload interface appears
- [ ] Can upload a test file
- [ ] File appears in evidence list
- [ ] Can verify file integrity
- [ ] Can download evidence

---

**Installation Complete! Your Evidence Management System is ready to use.** 🎉

For production deployment, see [DEPLOYMENT.md](DEPLOYMENT.md) (coming soon)
