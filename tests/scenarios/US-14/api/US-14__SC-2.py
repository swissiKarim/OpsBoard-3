# scenario-id: US-14/SC-2
"""SC-2: After seeding dashboard shows open_incidents>=1, degraded_or_outage_services>=1, mean_resolution_minutes>0."""
import json
import os
import subprocess
import sys
import urllib.request
from pathlib import Path

# Run seed first against the live service's database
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

req = urllib.request.Request(f"{base_url}/api/dashboard/")
with urllib.request.urlopen(req) as resp:
    status = resp.status
    body = json.loads(resp.read().decode())

print(json.dumps({"status": status, "headers": {}, "body": body}))
