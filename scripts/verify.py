"""Offline demo with an isolated SQLite database. Run from any directory."""
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "server"), str(ROOT)]


def check(ok, message):
    if not ok:
        raise RuntimeError(message)
    print("PASS", message)


def verify():
    from fastapi.testclient import TestClient
    from app.main import app
    from shared.protocol import make_qr_payload
    from shared.weight import rounded_grams

    with TestClient(app) as api:
        check(api.get("/health").json()["database"] == "ok", "SQLite")
        state = api.post("/scale", json={"line": "WEIGHT:125.50"}).raise_for_status().json()
        grams = rounded_grams(state["weight_g"])
        check(not api.get("/scale").json()["stale"] and grams == 126, "125.50 g -> 126 g")
        kind = api.post("/item-types", json={"name": "Demo 126", "weight_g": grams}).raise_for_status().json()
        item = api.post("/items", json={"item_type_id": kind["id"], "quantity": 2}).raise_for_status().json()
        path = f"/items/{item['id']}"
        qr = {"code": make_qr_payload("item", item["id"])}
        found = api.get("/lookup", params=qr).raise_for_status().json()["item"]
        check(found["id"] == item["id"] and found["total_weight_g"] == 252, qr["code"])
        api.patch(path, json={"quantity": 3}).raise_for_status()
    with TestClient(app) as api:
        check(api.get(path).json()["total_weight_g"] == 378, "3 x 126 g after restart")
        api.delete(path).raise_for_status()
        check(api.get("/lookup", params=qr).status_code == 404, "removed item -> 404")


if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        os.environ["WAREHOUSE_DB"] = str(Path(tmp) / "verify.db")
        verify()
