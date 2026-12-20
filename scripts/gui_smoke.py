"""Exercise desktop startup against the seeded API without touching user data."""
import os
import sys
import tempfile
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(root), str(root / "desktop"), str(root / "server")]

import customtkinter as ctk
from fastapi.testclient import TestClient


class LocalClient:
    base_url = "http://testserver"

    def __init__(self, api):
        self.api = api

    def get(self, path, params=None):
        return self.api.get(path, params=params).raise_for_status().json()


with tempfile.TemporaryDirectory() as tmp:
    os.environ["WAREHOUSE_DB"] = str(Path(tmp) / "gui.db")
    from app.main import app
    from ui.main_window import MainWindow

    with TestClient(app) as api:
        window = ctk.CTk()
        window.withdraw()
        try:
            view = MainWindow(window, LocalClient(api))
            window.update_idletasks()
            if not view._current_rows:
                raise RuntimeError("No items shown")
            view._label_dialog(1, "Болт М10", "item", 1)
            window.update_idletasks()
            print("PASS desktop", len(view._current_rows), "rows")
        finally:
            window.destroy()
