#!/usr/bin/env python
"""
Launcher script for Reuse Modify Tool
Runs the Streamlit app with proper environment handling
"""
import os
import sys
import subprocess

def main():
    # Add current directory to path
    current_dir = os.path.dirname(os.path.abspath(__file__))
    if current_dir not in sys.path:
        sys.path.insert(0, current_dir)
    
    # Run streamlit
    try:
        import streamlit.cli
        sys.argv = ["streamlit", "run", "app.py", "--logger.level=error"]
        streamlit.cli.main()
    except Exception as e:
        print(f"Error: {e}")
        input("Press Enter to exit...")
        sys.exit(1)

if __name__ == "__main__":
    main()
