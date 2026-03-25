#!/usr/bin/env python3
"""
Main entry point for the AI Travel Planner with Gemini
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Add project root to path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

def check_environment():
    """Check if all required environment variables are set"""
    load_dotenv()
    
    # Now using Gemini instead of OpenAI as primary
    required_keys = {
        'GEMINI_API_KEY': 'Google Gemini API key for AI agents',
    }
    
    missing_required = []
    for key, description in required_keys.items():
        if not os.getenv(key):
            missing_required.append(f"  - {key}: {description}")
    
    if missing_required:
        print("Missing required environment variables:")
        print("\n".join(missing_required))
        print("\nPlease copy .env.example to .env and add your API keys:")
        print("  cp .env.example .env")
        print("  # Then edit .env with your actual API keys")
        return False
    
    print("All required environment variables found!")
    return True

def main():
    """Main function to run the application"""
    print("=" * 60)
    print("AI Travel Planner - Powered by Google Gemini")
    print("=" * 60)
    print()
    
    # Check environment variables
    if not check_environment():
        sys.exit(1)
    
    # Get the path to streamlit_app.py
    streamlit_app_path = project_root / "app" / "streamlit_app.py"
    
    if not streamlit_app_path.exists():
        print(f"Error: Could not find streamlit_app.py at {streamlit_app_path}")
        sys.exit(1)
    
    print("Launching Travel Planner UI with Gemini AI...")
    print("Opening browser at http://localhost:8501")
    print("Press Ctrl+C to stop the application")
    print()
    
    # Launch Streamlit app
    try:
        import subprocess
        subprocess.run([
            sys.executable, "-m", "streamlit", "run",
            str(streamlit_app_path),
            "--server.port", "8501",
            "--server.address", "0.0.0.0"
        ])
    except KeyboardInterrupt:
        print("\n\nShutting down Travel Planner...")
        sys.exit(0)
    except Exception as e:
        print(f"\nError launching application: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()