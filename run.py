#!/usr/bin/env python3
"""
Simple launcher for the AI Travel Planner
"""

import subprocess
import sys
import os
from pathlib import Path

def main():
    """Launch the Streamlit app"""
    app_path = Path(__file__).parent / "app" / "streamlit_app.py"
    
    if not app_path.exists():
        print(f"❌ Error: Could not find {app_path}")
        sys.exit(1)
    
    print("🚀 Launching AI Travel Planner...")
    print("🌐 Opening at http://localhost:8501\n")
    
    # Launch Streamlit
    subprocess.run([
        sys.executable, "-m", "streamlit", "run",
        str(app_path),
        "--server.port", "8501",
        "--server.address", "localhost"
    ])

if __name__ == "__main__":
    main()