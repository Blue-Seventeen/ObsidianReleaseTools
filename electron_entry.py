"""
Electron Main Process for Obsidian Publisher

This script runs the Electron main process which:
1. Creates a browser window loading the Flask app
2. Provides native file/folder dialogs via IPC
"""

import os
import sys
import subprocess
from pathlib import Path

# Check if we're running in Electron environment
IN_ELECTRON = 'ELECTRON_RUN_AS_NODE' in os.environ or '--electron' in sys.argv

if IN_ELECTRON:
    # Electron will launch this script, but we need to handle it differently
    # The actual Electron entry point is electron-main.js
    # This Python script is just a fallback
    print("Error: This script should be run with Python directly, not through Electron.")
    print("Use 'npm run electron-dev' to start the full application.")
    sys.exit(1)
else:
    # Normal Python Flask app startup
    from src.main.app import create_app

    app = create_app()

    if __name__ == '__main__':
        app.run(host='127.0.0.1', port=5000, debug=True)
