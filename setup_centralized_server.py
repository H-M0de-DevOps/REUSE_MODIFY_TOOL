"""
Configuration Helper for Centralized Server
Helps you find your server IP and configure client PCs
"""

import socket
import sys
import subprocess
import os
from pathlib import Path

def get_local_ip():
    """Get local IP address"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except:
        return "127.0.0.1"

def get_pc_name():
    """Get PC name"""
    return socket.gethostname()

def test_server_connection(ip, port=5000):
    """Test if server is reachable"""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(2)
        result = s.connect_ex((ip, port))
        s.close()
        return result == 0
    except:
        return False

def main():
    print("\n" + "="*60)
    print("  Centralized Server Configuration Helper")
    print("="*60 + "\n")
    
    # Check if running on server PC or client PC
    print("STEP 1: Identify Your Role")
    print("-" * 60)
    role = input("Are you on the [S]erver PC or [C]lient PC? (S/C): ").upper().strip()
    
    if role == 'S':
        # Server PC instructions
        print("\n" + "="*60)
        print("  SERVER PC SETUP")
        print("="*60 + "\n")
        
        pc_name = get_pc_name()
        ip_address = get_local_ip()
        
        print(f"Your PC Name: {pc_name}")
        print(f"Your IP Address: {ip_address}\n")
        
        print("STEP 2: Start the Backend Server")
        print("-" * 60)
        print("Run one of these commands:\n")
        print("Option 1 (Batch file):")
        print("  Double-click: start_backend_server.bat\n")
        print("Option 2 (PowerShell):")
        print("  python start_backend_server.ps1\n")
        print("Option 3 (Direct Python):")
        print("  python backend_server.py\n")
        
        input("Press Enter once the server is running...")
        
        # Test if server is running
        print("\nTesting server connection...")
        if test_server_connection("127.0.0.1", 5000):
            print("✓ Server is running on this PC!")
            
            print("\n" + "="*60)
            print("  GIVE THIS TO CLIENT PCs:")
            print("="*60)
            print(f"\nServer Address: {ip_address}:5000")
            print(f"Server PC Name: {pc_name}\n")
            
            print("On each CLIENT PC, run this command in PowerShell:")
            print("-" * 60)
            print(f'$env:REUSE_SERVER_URL = "http://{ip_address}:5000"')
            print('python -m streamlit run app_centralized.py\n')
            
            print("OR in Command Prompt:")
            print("-" * 60)
            print(f'set REUSE_SERVER_URL=http://{ip_address}:5000')
            print('python -m streamlit run app_centralized.py\n')
            
        else:
            print("✗ Server is not running. Please start it first!")
            print("  Run: python backend_server.py")
    
    elif role == 'C':
        # Client PC instructions
        print("\n" + "="*60)
        print("  CLIENT PC SETUP")
        print("="*60 + "\n")
        
        print("STEP 2: Get Server Information")
        print("-" * 60)
        server_ip = input("Enter the Server PC's IP address (e.g., 192.168.1.100): ").strip()
        server_port = input("Enter the Server port (default 5000): ").strip() or "5000"
        
        server_url = f"http://{server_ip}:{server_port}"
        
        # Test connection
        print(f"\nTesting connection to {server_url}...")
        if test_server_connection(server_ip, int(server_port)):
            print("✓ Successfully connected to server!")
            
            print("\n" + "="*60)
            print("  CONFIGURE THIS PC")
            print("="*60 + "\n")
            
            pc_name = get_pc_name()
            print(f"This PC Name: {pc_name}\n")
            
            print("STEP 3: Start the App (Run in PowerShell or Command Prompt)")
            print("-" * 60)
            
            print("\nPowerShell:")
            print(f'  $env:REUSE_SERVER_URL = "{server_url}"')
            print('  python -m streamlit run app_centralized.py\n')
            
            print("Command Prompt:")
            print(f'  set REUSE_SERVER_URL={server_url}')
            print('  python -m streamlit run app_centralized.py\n')
            
            print("To make it permanent, create a .bat file:")
            print("-" * 60)
            
            bat_content = f'''@echo off
set REUSE_SERVER_URL={server_url}
python -m streamlit run app_centralized.py
pause
'''
            
            bat_file = "start_reuse_tool.bat"
            print(f"\nCreate file '{bat_file}' with content:")
            print("-" * 60)
            print(bat_content)
            
            create_bat = input(f"\nCreate '{bat_file}' now? (Y/N): ").upper().strip()
            if create_bat == 'Y':
                try:
                    with open(bat_file, 'w') as f:
                        f.write(bat_content)
                    print(f"✓ Created {bat_file}")
                    print(f"Double-click it to start the app in the future!")
                except:
                    print(f"✗ Could not create file. Permissions issue?")
            
        else:
            print(f"✗ Cannot connect to {server_url}")
            print("Please check:")
            print("  1. Server PC is running backend_server.py")
            print("  2. IP address is correct")
            print("  3. Both PCs are on the same network")
            print("  4. Firewall allows port 5000")
    
    else:
        print("Invalid choice. Please run again and enter S or C.")
    
    print("\n" + "="*60)
    print("  For more information, see CENTRALIZED_SERVER_GUIDE.md")
    print("="*60 + "\n")
    
    input("Press Enter to exit...")

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\nCancelled by user.")
    except Exception as e:
        print(f"\n✗ Error: {e}")
        input("Press Enter to exit...")
