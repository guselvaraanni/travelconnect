"""Local entry point for TravelConnect.

Usage:
    python run.py
"""

from __future__ import annotations

import os

from app import create_app

app = create_app(os.getenv("FLASK_ENV", "development"))


if __name__ == "__main__":
    host = os.getenv("FLASK_RUN_HOST", "127.0.0.1")
    port = int(os.getenv("FLASK_RUN_PORT", "5000"))
    debug = os.getenv("FLASK_DEBUG", "1") in {"1", "true", "True", "yes"}
    app.run(host=host, port=port, debug=debug)
