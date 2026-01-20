# Reuse Modify Tool - Installation Guide

## ✅ Built Successfully!

Your executable has been created: `dist\Reuse Modify Tool.exe`

## Option 1: Run Directly (Quick Test)

1. Navigate to `M:\reuse\dist\`
2. Double-click `Reuse Modify Tool.exe`
3. The tool will launch in your default browser

## Option 2: Create Professional Installer (Recommended)

To create an installer like "Cosmos Product Calculator Setup.exe":

### Step 1: Download Inno Setup
1. Go to: https://jrsoftware.org/isdl.php
2. Download and install Inno Setup (it's free)

### Step 2: Build the Installer
1. Open `installer.iss` with Inno Setup Compiler
2. Click "Build" → "Compile"
3. Your installer will be created in the `installer` folder
4. The installer will be named: `Reuse Modify Tool Setup 1.0.0.exe`

### Step 3: Install
1. Double-click the setup file
2. Follow the installation wizard
3. The app will be added to Windows Start Menu
4. You can search for "Reuse Modify Tool" in Windows search
5. Click to launch!

## Option 3: Portable Version

Copy the entire `dist` folder to any location and run the .exe file directly.

## How It Works

- The executable automatically starts Streamlit
- Opens your browser to the app
- All files (users.json, session.json) are embedded
- No need to install Python or run commands!

## File Size

- Executable: ~66 MB (includes Python runtime and all dependencies)
- Installer (after Inno Setup): ~40-50 MB (compressed)

## Troubleshooting

If the app doesn't open:
1. Check Windows Firewall settings
2. Run as Administrator (right-click → Run as administrator)
3. Check the console window for error messages
