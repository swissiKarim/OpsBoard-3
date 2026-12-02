# scenario-id: US-14/SC-3
"""SC-3: After seeding GET /api/services returns 6 services; GET /api/incidents returns >=25 incidents."""
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

root = Path(__file__).resolve().parents[4]
deps = str(root / ".deps")
env = os.environ.copy()
python_path = env.get("PYTHONPATH", "")
env["PYTHONPATH"] = f"{deps}:{python_path}" if python_path else deps

subprocess.run(
    [sys.executable, "-m", "app.seed"],
    check=False,
    capture_output=True,
    text=True,
    env=env,
    cwd=str(root),
)

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))

with urllib.request.urlopen(f"{base_url}/api/services/") as resp:
    services_body = json.loads(resp.read().decode())

with urllib.request.urlopen(f"{base_url}/api/incidents/") as resp:
    incidents_body = json.loads(resp.read().decode())

print(json.dumps({
    "services": {"total": services_body.get("total", 0)},
    "incidents": {"total": incidents_body.get("total", 0)},
}))
