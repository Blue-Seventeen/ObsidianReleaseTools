#!/usr/bin/env python
"""Test Message Generator Web Console Entry Point.

Run this script to start the web console on port 9020.

Usage:
    python app.py [--port PORT] [--debug]

Options:
    --port PORT   Port to run the server on (default: 9020)
    --debug       Run in debug mode with auto-reload
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

# Add src to path
SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from web.app import run_server, DEFAULT_PORT


def main():
    parser = argparse.ArgumentParser(description="Test Message Generator Web Console")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT, help=f"Port to run server on (default: {DEFAULT_PORT})")
    parser.add_argument("--debug", action="store_true", help="Run in debug mode")
    args = parser.parse_args()

    print(f"Starting Test Message Generator Web Console...")
    print(f"Open http://127.0.0.1:{args.port} in your browser")
    print()

    run_server(port=args.port, debug=args.debug)


if __name__ == "__main__":
    main()
