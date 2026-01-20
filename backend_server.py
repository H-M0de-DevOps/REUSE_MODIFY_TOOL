"""
Centralized Backend Server for Reuse Tool
Manages user registration, login, and license verification
for multiple clients from different PCs
"""
import json
import sqlite3
import os
from datetime import datetime, timedelta
from flask import Flask, request, jsonify
from flask_cors import CORS
from pathlib import Path

app = Flask(__name__)
CORS(app)

# Database setup
DB_FILE = "reuse_users.db"
CENTRALIZED_JSON = "centralized_users.json"

def init_db():
    """Initialize the database"""
    conn = sqlite3.connect(DB_FILE)
    c = conn.cursor()
    
    # Users table
    c.execute('''
        CREATE TABLE IF NOT EXISTS users (
            email TEXT PRIMARY KEY,
            password TEXT NOT NULL,
            license_key TEXT,
            license_expiry TEXT,
            registered_at TEXT NOT NULL,
            created_from_pc TEXT
        )
    ''')
    
    conn.commit()
    conn.close()
    
    # Initialize centralized JSON if doesn't exist
    if not os.path.exists(CENTRALIZED_JSON):
        with open(CENTRALIZED_JSON, 'w') as f:
            json.dump({}, f, indent=4)
    
    # Sync database to JSON on startup
    sync_to_json()

def get_db_connection():
    """Get database connection"""
    conn = sqlite3.connect(DB_FILE)
    conn.row_factory = sqlite3.Row
    return conn

def sync_to_json():
    """Sync all users from database to JSON file"""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        c.execute("SELECT email, password, license_key, license_expiry, registered_at, created_from_pc FROM users")
        users = c.fetchall()
        conn.close()
        
        users_dict = {}
        for user in users:
            user_data = {
                "password": user[1],
                "registered_at": user[4],
                "created_from_pc": user[5] or "Unknown"
            }
            if user[2]:  # license_key
                user_data["license"] = user[2]
            if user[3]:  # license_expiry
                user_data["license_expiry"] = user[3]
            
            users_dict[user[0]] = user_data
        
        with open(CENTRALIZED_JSON, 'w') as f:
            json.dump(users_dict, f, indent=4)
    except Exception as e:
        print(f"Error syncing to JSON: {e}")

@app.route('/register', methods=['POST'])
def register():
    """Register a new user"""
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        pc_name = data.get('pc_name', 'Unknown')
        
        if not email or not password:
            return jsonify({"success": False, "message": "Email and password required"}), 400
        
        conn = get_db_connection()
        c = conn.cursor()
        
        # Check if user exists
        c.execute("SELECT * FROM users WHERE email = ?", (email,))
        if c.fetchone():
            conn.close()
            return jsonify({"success": False, "message": "Email already registered"}), 400
        
        # Register user
        registered_at = datetime.now().isoformat()
        c.execute('''
            INSERT INTO users (email, password, registered_at, created_from_pc)
            VALUES (?, ?, ?, ?)
        ''', (email, password, registered_at, pc_name))
        
        conn.commit()
        conn.close()
        
        # Sync to JSON file
        sync_to_json()
        
        return jsonify({
            "success": True,
            "message": "Registration successful",
            "email": email
        }), 201
    
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/login', methods=['POST'])
def login():
    """Login a user"""
    try:
        data = request.get_json()
        email = data.get('email')
        password = data.get('password')
        
        if not email or not password:
            return jsonify({"success": False, "message": "Email and password required"}), 400
        
        conn = get_db_connection()
        c = conn.cursor()
        
        c.execute("SELECT * FROM users WHERE email = ?", (email,))
        user = c.fetchone()
        conn.close()
        
        if not user:
            return jsonify({"success": False, "message": "Invalid email or password"}), 401
        
        if user['password'] != password:
            return jsonify({"success": False, "message": "Invalid email or password"}), 401
        
        user_data = {
            "email": user['email'],
            "license": user['license_key'],
            "license_expiry": user['license_expiry'],
            "registered_at": user['registered_at']
        }
        
        return jsonify({
            "success": True,
            "message": "Login successful",
            "user": user_data
        }), 200
    
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/verify-license', methods=['POST'])
def verify_license():
    """Verify and activate license for a user"""
    try:
        data = request.get_json()
        email = data.get('email')
        license_key = data.get('license_key')
        days = data.get('days', 30)
        
        if not email or not license_key:
            return jsonify({"success": False, "message": "Email and license key required"}), 400
        
        conn = get_db_connection()
        c = conn.cursor()
        
        # Check if user exists
        c.execute("SELECT * FROM users WHERE email = ?", (email,))
        if not c.fetchone():
            conn.close()
            return jsonify({"success": False, "message": "User not found"}), 404
        
        # Update license
        expiry = datetime.now() + timedelta(days=int(days))
        c.execute('''
            UPDATE users 
            SET license_key = ?, license_expiry = ?
            WHERE email = ?
        ''', (license_key, expiry.isoformat(), email))
        
        conn.commit()
        conn.close()
        
        # Sync to JSON file
        sync_to_json()
        
        return jsonify({
            "success": True,
            "message": "License verified",
            "expiry": expiry.isoformat()
        }), 200
    
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/users', methods=['GET'])
def get_users():
    """Get all registered users (admin view)"""
    try:
        conn = get_db_connection()
        c = conn.cursor()
        
        c.execute("SELECT email, registered_at, license_expiry, created_from_pc FROM users ORDER BY registered_at DESC")
        users = [dict(row) for row in c.fetchall()]
        conn.close()
        
        return jsonify({
            "success": True,
            "users": users,
            "total": len(users)
        }), 200
    
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint"""
    return jsonify({"status": "Server is running"}), 200

if __name__ == '__main__':
    init_db()
    print("=" * 60)
    print("Reuse Tool Centralized Server")
    print("=" * 60)
    print(f"Database: {DB_FILE}")
    print("Starting server on http://localhost:5000")
    print("=" * 60)
    app.run(host='0.0.0.0', port=5000, debug=False)
