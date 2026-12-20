"""Export or compare the API contract without starting a server."""
import json
import sys
from pathlib import Path

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "server"))
from app.main import app

path = root / "docs/openapi.json"
schema = app.openapi()
if "--check" in sys.argv:
    if json.loads(path.read_text(encoding="utf-8")) != schema:
        sys.exit("Run python scripts/openapi.py and review the contract changes")
else:
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(schema, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
