# Quick Start - Centralized Server

## 📋 Summary

You now have a **centralized server** system where:
- ✅ Users register from their PC → data goes to central database
- ✅ Data is visible from any PC connected to the server  
- ✅ Same user can login from different PCs
- ✅ Admin can manage all users and licenses from one place

## 🚀 Quick Setup (5 minutes)

### 1️⃣ Choose a Server PC
Pick ONE PC that will always be on (or mostly on) to run the server.

### 2️⃣ Install Dependencies
On the server PC, run:
```bash
pip install flask flask-cors requests
```

### 3️⃣ Start Server
On the server PC, double-click:
- **start_backend_server.bat** (Windows Command Prompt)
- OR **start_backend_server.ps1** (Windows PowerShell)
- OR run: `python backend_server.py`

You should see:
```
============================================================
Reuse Tool Centralized Server
============================================================
Database: reuse_users.db
Starting server on http://localhost:5000
============================================================
```

### 4️⃣ Find Server IP Address
On the server PC, open Command Prompt and run:
```
ipconfig
```
Look for **IPv4 Address** (e.g., 192.168.1.100)

### 5️⃣ Configure Client PCs
On each client PC, **before** running the app:

**Windows Command Prompt:**
```cmd
set REUSE_SERVER_URL=http://192.168.1.100:5000
python -m streamlit run app_centralized.py
```

**Windows PowerShell:**
```powershell
$env:REUSE_SERVER_URL = "http://192.168.1.100:5000"
python -m streamlit run app_centralized.py
```

## 📂 New Files

| File | Purpose |
|------|---------|
| `backend_server.py` | Central API server (run on server PC) |
| `app_centralized.py` | App that connects to server (run on client PCs) |
| `license_app_centralized.py` | License admin tool (run on server PC) |
| `start_backend_server.bat` | Easy startup script (Windows batch) |
| `start_backend_server.ps1` | Easy startup script (PowerShell) |
| `CENTRALIZED_SERVER_GUIDE.md` | Detailed documentation |

## 🔄 How It Works

### User Registration (from any client PC)
1. User opens `app_centralized.py`
2. Clicks "Register" → enters email/password
3. Data is **immediately saved to central database**

### View All Users (from server PC)
1. Open `license_app_centralized.py` on server PC
2. See all registered users from all PCs
3. See which PC they registered from (PC Name)

### Assign License (admin)
1. In `license_app_centralized.py`
2. Generate license key
3. License is **instantly available** to user on any PC

## 🐛 Troubleshooting

**Q: "Cannot connect to server"**
- Make sure server PC's backend_server.py is running
- Correct IP address used (check with `ipconfig`)
- Both PCs on same network

**Q: Where's my data?**
- Check `reuse_users.db` file on server PC (SQLite database)
- Use `license_app_centralized.py` to view all users

**Q: Can I run the app without the server?**
- Use the original `app.py` for local-only mode
- Or keep server running on a dedicated PC

## 💡 Pro Tips

### Run Server on Startup
Create a task scheduler task to auto-start `backend_server.py`

### Network Setup
- Same WiFi: Use IP from `ipconfig`
- Different networks: Use port forwarding or ngrok tunnel

### Backup Database
Regularly backup `reuse_users.db` file

### Check Server Status
Visit `http://192.168.1.100:5000/health` in browser

## 📞 Support

For detailed info, see: `CENTRALIZED_SERVER_GUIDE.md`
