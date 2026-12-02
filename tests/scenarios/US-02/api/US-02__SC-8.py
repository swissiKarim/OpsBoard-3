# scenario-id: US-02/SC-8
"""SC-8: BR-05 — incident list page returns at most 20 entries per page."""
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
_, svc = post("/api/services/", {"name": "SC8-Service", "description": "", "team": ""})
svc_id = svc["id"]

# Create 25 incidents (more than one page)
for i in range(25):
    post("/api/incidents/", {
        "title": f"SC8 incident {i}",
        "service_id": svc_id,
        "severity": "SEV3",
        "description": "",
    })

# Fetch page 1 — must return at most 20 items
status, body = get("/api/incidents/?page=1")

print(json.dumps({"status": status, "headers": {}, "body": body}))
