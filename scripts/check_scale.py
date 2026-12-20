"""Integration check for a running API with the simulation profile."""
import json
import sys
import time
from urllib.request import urlopen

base = sys.argv[1].rstrip("/") if len(sys.argv) > 1 else "http://127.0.0.1:8000"


def get(path):
    with urlopen(base + path, timeout=3) as response:
        return json.load(response)


if get("/health").get("status") != "ok":
    sys.exit("API unhealthy")
previous = None
for _ in range(25):
    state = get("/scale")
    if state["source"] == "simulation" and not state["stale"] and state["weight_g"] is not None:
        if previous and previous != state["updated_at"]:
            print("PASS two fresh simulated readings", state)
            break
        previous = state["updated_at"]
    time.sleep(1)
else:
    sys.exit("No consecutive fresh simulation readings")
