# Centralized Server Setup Guide

## Overview
This setup creates a centralized server to manage user registrations and licenses across multiple PCs. When a user registers from their PC, their data is saved to a central database that all PCs can access.

## Architecture

```
PC 1 (User A)         PC 2 (User B)         PC 3 (Admin)
   app.py                app.py              license_app.py
     ↓                     ↓                     ↓
    API Calls            API Calls            API Calls
     ↓                     ↓                     ↓
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
    Backend Server (backend_server.py)
    ├── Flask API
    ├── SQLite Database (reuse_users.db)
    └── Stores: Email, Password, License, PC Name, Registration Time
```

## Files

1. **backend_server.py** - Centralized backend API server
2. **app_centralized.py** - Modified app.py for connecting to server
3. **license_app_centralized.py** - Modified license_app.py for server

## Installation

### Step 1: Install Required Packages

```bash
pip install flask flask-cors requests
```

### Step 2: Choose Server Location

The backend server should run on one central PC. This could be:
- Your main/office PC
- A dedicated server
- A Raspberry Pi or similar device on your network

### Step 3: Start the Backend Server

On the central PC, run:

```bash
python backend_server.py
```

Output should show:
```
============================================================
Reuse Tool Centralized Server
============================================================
Database: reuse_users.db
Starting server on http://localhost:5000
============================================================
```

## Configuration on Client PCs

### For Local Network (Same WiFi/LAN)

1. Find the server PC's IP address:
   - Windows: Open Command Prompt, type `ipconfig`, find IPv4 address
   - Linux/Mac: Run `ifconfig`

2. On each client PC, set the environment variable before running the app:

   **Windows (PowerShell):**
   ```powershell
   $env:REUSE_SERVER_URL = "http://192.168.x.x:5000"  # Replace with server IP
   python -m streamlit run app_centralized.py
   ```

   **Windows (Command Prompt):**
   ```cmd
   set REUSE_SERVER_URL=http://192.168.x.x:5000
   python -m streamlit run app_centralized.py
   ```

   **Linux/Mac:**
   ```bash
   export REUSE_SERVER_URL="http://192.168.x.x:5000"
   python -m streamlit run app_centralized.py
   ```

### For Internet Access (Different Networks)

Use port forwarding or expose the server:

1. Configure router port forwarding (port 5000)
2. Use a tunneling service like ngrok:
   ```bash
   pip install ngrok
   ngrok http 5000
   ```
   This gives you a public URL like: `https://xxxx-xx-xxx-xx-xxx.ngrok.io`

3. On client PCs:
   ```bash
   set REUSE_SERVER_URL=https://xxxx-xx-xxx-xx-xxx.ngrok.io
   python -m streamlit run app_centralized.py
   ```

## Usage Flow

### User Registration (From Any PC)

1. Open `app_centralized.py` on their PC
2. Click "Register" tab
3. Enter email and password
4. Click "Register"
5. **Their data is now on the central server** and visible from any PC

### Admin License Generation (On Server PC)

1. Open `license_app_centralized.py` on the server PC or any PC with server access
2. Enter user email and password
3. Enter license duration (days)
4. Click "Generate License"
5. License is assigned to that user on the central server

### User Login (From Any PC)

1. User can login from ANY PC using their registered email/password
2. Their license and account data is fetched from central server
3. No need to re-register on different PCs

## Database Structure

The SQLite database (`reuse_users.db`) contains one table:

```sql
CREATE TABLE users (
    email TEXT PRIMARY KEY,
    password TEXT NOT NULL,
    license_key TEXT,
    license_expiry TEXT,
    registered_at TEXT NOT NULL,
    created_from_pc TEXT
);
```

Fields:
- **email**: User's email (unique identifier)
- **password**: User's password
- **license_key**: License key assigned to user
- **license_expiry**: License expiration datetime
- **registered_at**: When user registered
- **created_from_pc**: Which PC they registered from

## API Endpoints

### POST /register
Register a new user
```json
{
  "email": "user@example.com",
  "password": "password123",
  "pc_name": "Office-PC"
}
```

### POST /login
Login user
```json
{
  "email": "user@example.com",
  "password": "password123"
}
```

### POST /verify-license
Assign/verify license
```json
{
  "email": "user@example.com",
  "license_key": "ABC123DEF456",
  "days": 30
}
```

### GET /users
Get all registered users (admin view)

### GET /health
Health check

## Troubleshooting

### "Cannot connect to server"
- Check if backend_server.py is running
- Verify the server URL is correct
- Check firewall settings (port 5000 should be open)
- On Windows: Run `netstat -ano | findstr :5000` to see if port is in use

### "Connection Refused"
- Server might be on different network
- Check IP address with `ipconfig`
- Ensure PC has network access to server PC

### Database Locked Error
- Close all instances of the app
- Delete `reuse_users.db` and let server recreate it
- Or use: `pkill -f "python backend_server.py"`

## Running on Startup (Windows)

Create a batch file `start_server.bat`:
```batch
@echo off
python backend_server.py
pause
```

Schedule it to run at startup:
1. Press Win+R, type `taskscheduler.msc`
2. Create new task
3. Set to run at startup

## Security Notes

⚠️ **Current Setup** stores passwords in plain text. For production:
1. Use password hashing (bcrypt/werkzeug)
2. Add SSL/TLS encryption
3. Use authentication tokens
4. Add rate limiting
5. Add database backups

## Next Steps

To upgrade security, modify `backend_server.py`:

```python
from werkzeug.security import generate_password_hash, check_password_hash

# On registration:
hashed = generate_password_hash(password)

# On login:
check_password_hash(stored_hash, provided_password)
```

## Support

If you have issues:
1. Check the terminal output of backend_server.py
2. Verify network connectivity
3. Check Windows Defender/Firewall allows the app
4. Try restarting the server
