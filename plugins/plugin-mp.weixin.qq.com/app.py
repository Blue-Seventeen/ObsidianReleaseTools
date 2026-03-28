from __future__ import annotations

import sys
from pathlib import Path


SRC_DIR = Path(__file__).resolve().parent / "src"
if str(SRC_DIR) not in sys.path:
    sys.path.insert(0, str(SRC_DIR))

from web.app import create_plugin_web_app


app = create_plugin_web_app()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=9010, debug=False)
