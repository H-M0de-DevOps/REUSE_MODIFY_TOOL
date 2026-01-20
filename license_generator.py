"""
License Key Generator for Reuse Modify Tool
Generates a license key based on user email.
"""
import hashlib
import json
import os
from datetime import datetime

SALT = "reuse_modify_salt_2025"  # Change this to a secure salt

def generate_license(email):
    """Generate a license key for the given email."""
    timestamp = datetime.now().isoformat()
    key = hashlib.sha256((email + SALT + timestamp).encode()).hexdigest()[:16].upper()
    return key

def add_user(email, password, license_key=None, days=30):
    """Add a user to users.json with a configurable license duration."""
    users_file = "users.json"
    if os.path.exists(users_file):
        with open(users_file, "r") as f:
            users = json.load(f)
    else:
        users = {}
    
    from datetime import datetime, timedelta
    expiry = datetime.now() + timedelta(days=days)
    users[email] = {
        "password": password,
        "license": license_key,
        "license_expiry": expiry.isoformat()
    }
    
    with open(users_file, "w") as f:
        json.dump(users, f, indent=4)
    
    print(f"User {email} added.")
    print(f"License key for {email}: {license_key}")
    print(f"License expires: {expiry.strftime('%d-%m-%y')}")

if __name__ == "__main__":
    email = input("Enter email: ")
    password = input("Enter password: ")
    days = input("License duration in days (default 30): ") or "30"
    license_key = generate_license(email)
    add_user(email, password, license_key, int(days))
    print(f"Generated license key: {license_key}")