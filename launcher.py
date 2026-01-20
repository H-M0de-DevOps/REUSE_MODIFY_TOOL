#!/usr/bin/env python
"""
Reuse Modify Tool Launcher
Double-click this to run the application
"""
import sys
import os
import subprocess
import webbrowser
import time
import threading

def main():
    # Get the directory where bundled files are located
    if getattr(sys, 'frozen', False):
        # Running as compiled executable - PyInstaller extracts to _MEIPASS
        app_dir = sys._MEIPASS
        # Also set working directory to where users.json should be
        install_dir = os.path.dirname(sys.executable)
        os.chdir(install_dir)
    else:
        # Running as script
        app_dir = os.path.dirname(os.path.abspath(__file__))
    
    # Find app.py in the bundled location
    app_path = os.path.join(app_dir, 'app.py')
    
    if not os.path.exists(app_path):
        print(f"Error: app.py not found at {app_path}")
        print(f"App directory: {app_dir}")
        print(f"Working directory: {os.getcwd()}")
        input("Press Enter to exit...")
        return 1
    
    print("Starting Reuse Modify Tool...")
    print("This may take a moment on first launch...")
    
    # Open in app mode (looks like a desktop app, no address bar)
    def open_browser():
        time.sleep(4)
        try:
            # Try to open in Chrome/Edge app mode (looks like native app)
            import subprocess
            chrome_paths = [
                r"C:\Program Files\Google\Chrome\Application\chrome.exe",
                r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
            ]
            edge_path = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
            
            # Try Chrome first
            for chrome_path in chrome_paths:
                if os.path.exists(chrome_path):
                    subprocess.Popen([chrome_path, '--app=http://localhost:8501', '--window-size=1400,900'])
                    return
            
            # Try Edge
            if os.path.exists(edge_path):
                subprocess.Popen([edge_path, '--app=http://localhost:8501', '--window-size=1400,900'])
                return
            
            # Fallback to default browser
            webbrowser.open('http://localhost:8501')
        except:
            pass  # Silently fail if browser can't open
    
    browser_thread = threading.Thread(target=open_browser, daemon=True)
    browser_thread.start()
    
    # Run streamlit directly
    try:
        import streamlit.web.cli as stcli
        sys.argv = [
            "streamlit", 
            "run", 
            app_path,
            "--logger.level=error",
            "--client.showErrorDetails=false",
            "--server.headless=true"
        ]
        stcli.main()
    except SystemExit:
        # Streamlit exits normally with SystemExit, this is expected
        pass
    except Exception as e:
        # Only show error for real exceptions
        print("\n" + "=" * 50)
        print("Unable to start the application.")
        print("Error:", str(e))
        print("=" * 50)
        input("\nPress Enter to exit...")
        return 1
    
    return 0

if __name__ == '__main__':
    sys.exit(main())
