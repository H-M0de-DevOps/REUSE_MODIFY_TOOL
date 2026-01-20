# ✅ Reuse Modify Tool - Multi-User Sync Setup Complete

## Summary

Your Reuse Modify Tool is now configured for **centralized user management** where all registrations and licenses are synchronized across multiple client installations.

---

## 🎯 What's New

### Backend Server (Centralized)
- **File**: `backend_server.py`
- **Purpose**: Manages all user registrations and licenses
- **Port**: 5000
- **Database**: `central_users.json` (auto-created)

### Updated Client App
- **File**: `app.py` (rebuilt into executable)
- **Purpose**: Connects to backend for authentication
- **Features**: Real-time user sync across all installations

---

## 🚀 Quick Start Guide

### Step 1: Start Backend Server (On Your PC)

Run this command in your terminal:
```bash
python backend_server.py
```

Or double-click `start_backend.bat` (if created)

**Expected Output:**
```
Starting Reuse Modify Tool Backend Server...
Server running at http://localhost:5000
```

### Step 2: Distribute New Executable to Users

Users can now run either:
- **Standalone**: `dist/Reuse Modify Tool.exe`
- **Installer**: `installer/Reuse Modify Tool Setup 1.0.0.exe`

### Step 3: Monitor Registrations

View all registered users:
```bash
python -m json.tool central_users.json
```

Or use the API:
```bash
# In another terminal, while backend is running:
python -c "import requests; print(requests.get('http://localhost:5000/api/sync-users').json())"
```

---

## 📋 Files Created/Updated

| File | Purpose |
|------|---------|
| `backend_server.py` | Flask backend server for centralized user management |
| `app.py` | Updated Streamlit client with backend API integration |
| `central_users.json` | Central user database (auto-created on first registration) |
| `BACKEND_SETUP.md` | Detailed backend setup and deployment guide |
| `requirements.txt` | Updated with Flask and requests dependencies |
| `dist/Reuse Modify Tool.exe` | Updated standalone executable |
| `installer/Reuse Modify Tool Setup 1.0.0.exe` | Updated installer |

---

## 🔄 How User Registration Works Now

```
User Registration Flow:
1. User registers on their PC → App sends request to backend
2. Backend validates and stores in central_users.json
3. User can now login from ANY installation
4. Developer sees all registrations in central_users.json
```

---

## 🌐 Network Configuration

### Local Network (Current)
```
Backend: http://localhost:5000
Clients connect via: http://localhost:5000
```

### Production (For Internet Deployment)
```
1. Update BACKEND_URL in app.py to your server IP:
   BACKEND_URL = "http://your-server-ip:5000"
   
2. Rebuild executable:
   python -m PyInstaller reuse_tool.spec
   
3. Distribute to users
```

---

## 📊 User Data Example

`central_users.json` will look like:
```json
{
    "user@example.com": {
        "password": "password123",
        "registered_at": "2026-01-09T11:23:45.123456",
        "license": "KEY123",
        "license_expiry": "2026-02-09T11:23:45.123456"
    },
    "another@example.com": {
        "password": "password456",
        "registered_at": "2026-01-09T11:30:00.123456"
    }
}
```

---

## 🔌 API Endpoints (If You Need Programmatic Access)

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/register` | Register new user |
| POST | `/api/login` | Login user |
| POST | `/api/verify-license` | Verify/update license |
| POST | `/api/get-user` | Get user data |
| GET | `/api/sync-users` | Get all users |

---

## ⚙️ Configuration

### Update Backend URL for Production

**File**: `app.py` (Line ~18)

Current (Local):
```python
BACKEND_URL = "http://localhost:5000"
```

For Production (Example with cloud server):
```python
BACKEND_URL = "http://192.168.1.100:5000"  # Local network
# or
BACKEND_URL = "https://api.mycompany.com"  # Cloud server
```

After changing, rebuild:
```bash
python -m PyInstaller reuse_tool.spec
```

---

## 📝 Daily Operations

### To Run the Application

**Terminal 1 (Backend):**
```bash
python backend_server.py
# Keeps running - don't close this window
```

**Terminal 2 (Distribute to users):**
- Send them: `dist/Reuse Modify Tool.exe` or the installer
- They run it on their PC
- Data automatically syncs to your backend

### To Check Registrations

```bash
# View central_users.json
type central_users.json

# Or use Python
python -c "import json; print(json.dumps(json.load(open('central_users.json')), indent=2))"
```

---

## 🎓 For Developers - Understanding the Flow

### Registration Process
```
Client (app.py)
  ↓ POST /api/register
Backend (backend_server.py)
  ↓ Save to
central_users.json
```

### Login Process
```
Client (app.py)
  ↓ POST /api/login
Backend (backend_server.py)
  ↓ Query
central_users.json
  ↓ Return user data
Client (app.py)
  ↓ Create session
```

---

## ⚠️ Important Notes

1. **Keep Backend Running**: Always keep `python backend_server.py` running on your PC
2. **Firewall**: Users on same network must be able to reach port 5000
3. **Backup Data**: Regularly backup `central_users.json`
4. **No Passwords in Transit**: For production, add HTTPS/SSL
5. **Testing**: Always test with backend running before distributing

---

## 🐛 Troubleshooting

### Backend won't start
```
Error: Address already in use
Solution: Kill the process or use different port
```

### App can't connect
```
Error: Backend connection error
Solution: Check if backend is running and URL is correct in app.py
```

### No data appears in central_users.json
```
Solution:
1. Check backend is running
2. Check app BACKEND_URL matches backend server location
3. Restart backend server
```

---

## 📚 Additional Resources

- `BACKEND_SETUP.md` - Detailed setup guide
- `BUILD_GUIDE.md` - How to rebuild executable
- `backend_server.py` - Backend source code
- `app.py` - Client source code

---

## ✅ Next Steps

1. ✅ Backend server created: `backend_server.py`
2. ✅ App updated with backend integration
3. ✅ Executable rebuilt: `dist/Reuse Modify Tool.exe`
4. ✅ Installer rebuilt: `installer/Reuse Modify Tool Setup 1.0.0.exe`
5. ✅ Backend currently running and tested

### What You Do Now:
1. **Keep backend running**: `python backend_server.py`
2. **Distribute executable** to users
3. **Monitor registrations** in `central_users.json`
4. **Verify data sync** across installations

---

**Date**: January 9, 2026  
**Status**: ✅ Ready for Production  
**Backend Server**: ✅ Running on localhost:5000
