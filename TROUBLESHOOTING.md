# 🔧 Troubleshooting Guide - Centralized Server

## Common Issues & Solutions

### 1. "Cannot connect to server"

**Error:** App shows "Cannot connect to server at http://localhost:5000"

**Causes & Solutions:**

❌ **Backend not running**
```
Solution: On server PC, run:
  python backend_server.py
```

❌ **Wrong IP address**
```
Check server IP:
  Command Prompt: ipconfig
  Look for IPv4 Address (e.g., 192.168.x.x)

Update client with correct IP:
  $env:REUSE_SERVER_URL = "http://CORRECT_IP:5000"
  python -m streamlit run app_centralized.py
```

❌ **Firewall blocking port 5000**
```
Windows Defender Firewall:
  1. Go to Settings → Firewall & network protection
  2. Click "Allow an app through firewall"
  3. Find Python, enable for Private networks
  4. Or manually open port 5000

Command line (run as admin):
  netsh advfirewall firewall add rule name="Allow 5000" dir=in action=allow protocol=tcp localport=5000
```

❌ **Different networks**
```
Same WiFi: Use IPv4 from ipconfig
Different networks: Need VPN or port forwarding
  - Configure router to forward port 5000 to server PC
  - Or use ngrok: pip install ngrok, then ngrok http 5000
```

---

### 2. "Connection Refused"

**Error:** ERR_CONNECTION_REFUSED

**Solutions:**

```bash
# Check if something is using port 5000
netstat -ano | findstr :5000

# If something is using it, find the process:
tasklist | findstr <PID_from_above>

# Kill the process (if needed):
taskkill /PID <PID> /F

# Then try again:
python backend_server.py
```

---

### 3. "Address already in use"

**Error:** OSError: [WinError 10048] Only one usage of each socket address

**Solution:**
```bash
# Find what's using port 5000
netstat -ano | findstr :5000

# Kill the process
taskkill /PID <process_id> /F

# Wait a few seconds, then start server again
python backend_server.py
```

Or use a different port:
```python
# Edit backend_server.py, change last line:
app.run(host='0.0.0.0', port=5001, debug=False)  # Use 5001 instead
```

---

### 4. "Database is locked"

**Error:** sqlite3.OperationalError: database is locked

**Solutions:**

```bash
# Close all running apps

# Delete database file to start fresh
del reuse_users.db

# Or kill all Python processes
taskkill /F /IM python.exe

# Wait 5 seconds
timeout /t 5

# Start server again
python backend_server.py
```

---

### 5. "User already registered"

**Error:** Registration fails - "Email already registered"

**Solutions:**

Check if user exists in database:
```bash
python
>>> import sqlite3
>>> conn = sqlite3.connect('reuse_users.db')
>>> c = conn.cursor()
>>> c.execute("SELECT * FROM users WHERE email='user@example.com'")
>>> print(c.fetchone())
```

To delete a user:
```python
import sqlite3
conn = sqlite3.connect('reuse_users.db')
c = conn.cursor()
c.execute("DELETE FROM users WHERE email='user@example.com'")
conn.commit()
conn.close()
```

---

### 6. Registration successful but no license

**Symptom:** User registered but app says "License expired" or "No license"

**Solutions:**

Generate license in license_app_centralized.py:
1. Open `license_app_centralized.py` on server PC
2. Enter user's email
3. Click "Generate License"

Or manually add via database:
```python
import sqlite3
from datetime import datetime, timedelta

conn = sqlite3.connect('reuse_users.db')
c = conn.cursor()

email = 'user@example.com'
license_key = 'ABC123XYZ789'
expiry = (datetime.now() + timedelta(days=30)).isoformat()

c.execute('''
    UPDATE users 
    SET license_key=?, license_expiry=? 
    WHERE email=?
''', (license_key, expiry, email))

conn.commit()
conn.close()
```

---

### 7. "Invalid email or password"

**Solutions:**

Verify in database:
```python
import sqlite3
conn = sqlite3.connect('reuse_users.db')
c = conn.cursor()
c.execute("SELECT * FROM users WHERE email=?", ('user@example.com',))
print(c.fetchone())
conn.close()
```

Check exact password (case-sensitive):
```python
import sqlite3
conn = sqlite3.connect('reuse_users.db')
c = conn.cursor()
c.execute("SELECT email, password FROM users")
for row in c.fetchall():
    print(f"{row[0]}: {row[1]}")
conn.close()
```

---

### 8. "ModuleNotFoundError: No module named 'flask'"

**Error:** When starting backend server

**Solution:**
```bash
pip install flask flask-cors requests

# Or install all at once:
pip install -r requirements.txt
```

---

### 9. Server starts but doesn't respond

**Symptoms:** Server shows "Starting..." but app can't connect

**Solutions:**

Check server is actually listening:
```bash
# On server PC, open browser:
http://localhost:5000/health

# Should show: {"status": "Server is running"}
```

Check network connectivity:
```bash
# On client PC, ping server
ping 192.168.1.100  (replace with server IP)

# On server PC, check listening ports:
netstat -an | findstr 5000
```

---

### 10. Users table not showing in license_app_centralized.py

**Solutions:**

Ensure server is running and accessible:
```bash
# Test from browser:
http://server_ip:5000/users
```

Clear any cached session files:
```bash
del session.json  # On both client and server
```

Check users exist in database:
```python
import sqlite3
conn = sqlite3.connect('reuse_users.db')
c = conn.cursor()
c.execute("SELECT COUNT(*) FROM users")
print(f"Total users: {c.fetchone()[0]}")
conn.close()
```

---

### 11. "CORS policy" error in browser console

**Error:** Access-Control-Allow-Origin error

**Solution:** 

The backend_server.py already has CORS enabled, so this shouldn't happen. If it does:

1. Verify `flask-cors` is installed: `pip install flask-cors`
2. Restart server: `python backend_server.py`
3. Verify header in response:
   - Open browser DevTools (F12)
   - Go to Network tab
   - Make request
   - Check response headers for `Access-Control-Allow-Origin`

---

### 12. Login works but no license info shown

**Solutions:**

1. Generate license in license_app_centralized.py

2. Or manually check user data:
```python
import sqlite3
conn = sqlite3.connect('reuse_users.db')
c = conn.cursor()
c.execute("SELECT * FROM users WHERE email=?", ('user@example.com',))
user = c.fetchone()
if user:
    print(f"Email: {user[0]}")
    print(f"License Key: {user[2]}")
    print(f"License Expiry: {user[3]}")
conn.close()
```

3. Refresh the app or logout/login again

---

### 13. Performance issues with many users

**Solutions:**

Add database index:
```python
import sqlite3
conn = sqlite3.connect('reuse_users.db')
c = conn.cursor()
c.execute("CREATE INDEX IF NOT EXISTS idx_email ON users(email)")
conn.commit()
conn.close()
```

Monitor database size:
```bash
# Check file size:
ls -lh reuse_users.db  (Linux/Mac)
dir reuse_users.db     (Windows)

# If >100MB, consider archiving old records
```

---

### 14. "Bad gateway" or "Timeout" errors

**Causes & Solutions:**

```
Server overloaded:
  - Check process CPU/Memory: Task Manager
  - Restart server: Close and run again
  
Network timeout:
  - Increase timeout in app_centralized.py (default 10s)
  - Edit: requests.post(..., timeout=30)
  
Large database:
  - Archive old records to separate database
  - Optimize queries
```

---

### 15. Environment variable not persisting

**Problem:** Set REUSE_SERVER_URL, but it's forgotten on next PowerShell

**Solutions:**

**Option 1: Create batch file** (Recommended)
```batch
@echo off
set REUSE_SERVER_URL=http://192.168.1.100:5000
python -m streamlit run app_centralized.py
pause
```
Save as `start_reuse_tool.bat` and double-click to start

**Option 2: Set permanent environment variable**
1. Right-click "This PC" → Properties
2. Click "Advanced system settings"
3. Click "Environment Variables"
4. Click "New" under User variables
5. Variable name: `REUSE_SERVER_URL`
6. Variable value: `http://192.168.1.100:5000`
7. Click OK and restart computer

**Option 3: PowerShell profile**
```powershell
# Add to PowerShell profile:
$profile  # Shows path

# Add these lines to that file:
$env:REUSE_SERVER_URL = "http://192.168.1.100:5000"
```

---

## 🆘 Diagnostic Steps

If you're stuck, run these steps in order:

### Step 1: Verify Files
```bash
python test_centralized_server.py
```

### Step 2: Test Backend
```bash
python backend_server.py
# Should show "Starting server on http://localhost:5000"
```

### Step 3: Test Database
```python
import sqlite3
conn = sqlite3.connect('reuse_users.db')
print("✓ Database accessible")
conn.close()
```

### Step 4: Test Network
```bash
# On client PC:
ping SERVER_IP
ping -4 SERVER_IP  (force IPv4)
```

### Step 5: Test API
```bash
# From client PC, use Postman or curl:
curl http://SERVER_IP:5000/health
```

---

## 📋 Quick Diagnostic Checklist

- [ ] Python 3.7+ installed? `python --version`
- [ ] Flask installed? `pip show flask`
- [ ] Port 5000 available? `netstat -ano | findstr :5000`
- [ ] Firewall allows port 5000?
- [ ] backend_server.py running?
- [ ] Correct IP address set?
- [ ] Same network (WiFi/LAN)?
- [ ] Can ping server? `ping IP_ADDRESS`
- [ ] Database exists? `dir reuse_users.db`
- [ ] Can access /health endpoint?

---

## 🔗 Related Files

- `backend_server.py` - Server code (read if API issues)
- `app_centralized.py` - Client code
- `CENTRALIZED_SERVER_GUIDE.md` - Detailed documentation
- `QUICK_START_SERVER.md` - Quick reference
- `test_centralized_server.py` - Automated testing

---

## 📞 When All Else Fails

1. **Check logs:** Look at server terminal output for error messages
2. **Restart everything:** Stop server, close apps, start fresh
3. **Clear database:** Delete `reuse_users.db` and start over
4. **Read the code:** Check comments in backend_server.py
5. **Search documentation:** See CENTRALIZED_SERVER_GUIDE.md

---

**Last Updated:** January 13, 2026
