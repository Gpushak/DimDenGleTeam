"""Local API for browser tests. Never reuses a warehouse file."""
import os
import sys
import tempfile
from pathlib import Path

import uvicorn

if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "server"))
    with tempfile.TemporaryDirectory() as folder:
        os.environ["WAREHOUSE_DB"] = str(Path(folder) / "browser.db")
        os.environ["CORS_ORIGINS"] = "http://127.0.0.1:15173"
        uvicorn.run("app.main:app", host="127.0.0.1", port=18000)
