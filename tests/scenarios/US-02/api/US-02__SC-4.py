# scenario-id: US-02/SC-4
"""SC-4: BR-01 — no open incidents means service is operational."""
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))


def post(path, data):
    payload = json.dumps(data).encode()
    req = urllib.request.Request(
        f"{base_url}{path}",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())


def get(path):
    req = urllib.request.Request(f"{base_url}{path}")
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())


# Create a service with no incidents
_, svc = post("/api/services/", {"name": "SC4-Service", "description": "", "team": ""})
svc_id = svc["id"]

# Get derived service status (no incidents → operational)
status, body = get(f"/api/services/{svc_id}")

print(json.dumps({"status": status, "headers": {}, "body": body}))
