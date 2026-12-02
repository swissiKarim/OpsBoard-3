# scenario-id: US-02/SC-2
"""SC-2: BR-01 — SEV1 open incident causes service status outage."""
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


# Create a service
_, svc = post("/api/services/", {"name": "SC2-Service", "description": "", "team": ""})
svc_id = svc["id"]

# Create a SEV1 open incident
post("/api/incidents/", {
    "title": "SEV1 incident",
    "service_id": svc_id,
    "severity": "SEV1",
    "description": "",
})

# Get derived service status
status, body = get(f"/api/services/{svc_id}")

print(json.dumps({"status": status, "headers": {}, "body": body}))
