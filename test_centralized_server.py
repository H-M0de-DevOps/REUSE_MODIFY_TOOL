"""
Test Script for Centralized Server System
Verifies all components are working correctly
"""

import os
import sys
import subprocess
import socket
import json
from pathlib import Path

class Colors:
    GREEN = '\033[92m'
    RED = '\033[91m'
    YELLOW = '\033[93m'
    BLUE = '\033[94m'
    RESET = '\033[0m'

def print_header(text):
    print(f"\n{Colors.BLUE}{'='*60}")
    print(f"  {text}")
    print(f"{'='*60}{Colors.RESET}\n")

def print_success(text):
    print(f"{Colors.GREEN}✓ {text}{Colors.RESET}")

def print_error(text):
    print(f"{Colors.RED}✗ {text}{Colors.RESET}")

def print_warning(text):
    print(f"{Colors.YELLOW}⚠ {text}{Colors.RESET}")

def check_file_exists(filename):
    """Check if a file exists"""
    exists = os.path.exists(filename)
    if exists:
        print_success(f"File exists: {filename}")
    else:
        print_error(f"File missing: {filename}")
    return exists

def check_python_version():
    """Check Python version"""
    version = sys.version_info
    if version.major >= 3 and version.minor >= 7:
        print_success(f"Python version: {version.major}.{version.minor}.{version.micro}")
        return True
    else:
        print_error(f"Python version too old: {version.major}.{version.minor}")
        print_warning("Minimum required: Python 3.7")
        return False

def check_package_installed(package_name):
    """Check if a Python package is installed"""
    try:
        __import__(package_name)
        print_success(f"Package installed: {package_name}")
        return True
    except ImportError:
        print_error(f"Package missing: {package_name}")
        print_warning(f"Install with: pip install {package_name}")
        return False

def check_port_available(port=5000):
    """Check if a port is available"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(1)
        result = s.connect_ex(('127.0.0.1', port))
        s.close()
        
        if result == 0:
            print_warning(f"Port {port} is IN USE (backend server running)")
            return True  # Server is running
        else:
            print_success(f"Port {port} is available")
            return True  # Port is free
    except:
        return False

def check_database_format():
    """Check if SQLite database exists and has correct schema"""
    db_file = "reuse_users.db"
    
    if not os.path.exists(db_file):
        print_warning(f"Database not found: {db_file} (will be created on first server run)")
        return True
    
    try:
        import sqlite3
        conn = sqlite3.connect(db_file)
        c = conn.cursor()
        
        # Check if users table exists
        c.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users';")
        if c.fetchone():
            print_success(f"SQLite database valid: {db_file}")
            
            # Get row count
            c.execute("SELECT COUNT(*) FROM users;")
            count = c.fetchone()[0]
            print(f"   └─ Users in database: {count}")
            
            conn.close()
            return True
        else:
            print_error(f"Database corrupted - missing 'users' table")
            conn.close()
            return False
    except Exception as e:
        print_error(f"Cannot access database: {e}")
        return False

def main():
    print(f"{Colors.BLUE}")
    print("╔" + "="*58 + "╗")
    print("║" + " "*58 + "║")
    print("║" + "  Centralized Server System - Verification Test".center(58) + "║")
    print("║" + " "*58 + "║")
    print("╚" + "="*58 + "╝")
    print(Colors.RESET)
    
    all_passed = True
    
    # Test 1: Files
    print_header("1. Required Files Check")
    
    required_files = [
        "backend_server.py",
        "app_centralized.py",
        "license_app_centralized.py",
        "setup_centralized_server.py",
        "requirements.txt",
        "CENTRALIZED_SERVER_GUIDE.md",
        "QUICK_START_SERVER.md"
    ]
    
    for file in required_files:
        if not check_file_exists(file):
            all_passed = False
    
    # Test 2: Python Version
    print_header("2. Python Environment Check")
    
    if not check_python_version():
        all_passed = False
    
    # Test 3: Python Packages
    print_header("3. Python Packages Check")
    
    required_packages = [
        "flask",
        "requests",
        "streamlit",
        "pandas",
        "openpyxl"
    ]
    
    missing_packages = []
    for package in required_packages:
        if not check_package_installed(package):
            missing_packages.append(package)
            all_passed = False
    
    if missing_packages:
        print_warning(f"Install missing packages with:")
        print(f"  pip install {' '.join(missing_packages)}")
    
    # Test 4: Port Availability
    print_header("4. Network Configuration Check")
    
    if not check_port_available(5000):
        all_passed = False
    
    try:
        ip = socket.gethostbyname(socket.gethostname())
        print_success(f"Local IP Address: {ip}")
    except:
        print_error("Cannot determine local IP address")
        all_passed = False
    
    pc_name = socket.gethostname()
    print_success(f"PC Name: {pc_name}")
    
    # Test 5: Database
    print_header("5. Database Check")
    
    if not check_database_format():
        all_passed = False
    
    # Test 6: Configuration
    print_header("6. Environment Configuration Check")
    
    server_url = os.getenv("REUSE_SERVER_URL", "not set")
    if server_url == "not set":
        print_warning("REUSE_SERVER_URL environment variable not set")
        print("   This is OK for server PC")
        print("   Client PCs need: set REUSE_SERVER_URL=http://SERVER_IP:5000")
    else:
        print_success(f"REUSE_SERVER_URL is set to: {server_url}")
    
    # Test 7: Session File
    print_header("7. Session Management Check")
    
    session_file = "session.json"
    if os.path.exists(session_file):
        print_success(f"Session file exists: {session_file}")
        try:
            with open(session_file, 'r') as f:
                session_data = json.load(f)
            print(f"   └─ Logged in as: {session_data.get('user_email', 'N/A')}")
        except:
            print_warning("Session file corrupted")
    else:
        print_warning("No active session (you'll need to login first)")
    
    # Summary
    print_header("Test Summary")
    
    if all_passed:
        print_success("All checks passed! ✨")
        print("\nYour system is ready for:")
        print(f"  {Colors.YELLOW}Server PC:{Colors.RESET} python backend_server.py")
        print(f"  {Colors.YELLOW}Client PC:{Colors.RESET} python -m streamlit run app_centralized.py")
        return 0
    else:
        print_error("Some checks failed. Please see warnings above.")
        print("\nNext steps:")
        print("  1. Install missing packages: pip install -r requirements.txt")
        print("  2. Check file locations")
        print("  3. Run this test again")
        return 1

if __name__ == "__main__":
    try:
        exit_code = main()
        print()
        input("Press Enter to exit...")
        sys.exit(exit_code)
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}Test cancelled by user{Colors.RESET}")
        sys.exit(1)
    except Exception as e:
        print_error(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
