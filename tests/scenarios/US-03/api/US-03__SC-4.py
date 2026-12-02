# scenario-id: US-03/SC-4
"""SC-4: PUT /api/services/{id} updates name, description and team."""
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


def put(path, data):
    payload = json.dumps(data).encode()
    req = urllib.request.Request(
        f"{base_url}{path}",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="PUT",
    )
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())


# Create a service first
_, svc = post("/api/services/", {"name": "OriginalName", "description": "orig", "team": "original"})
svc_id = svc["id"]

# Update via PUT
status, body = put(f"/api/services/{svc_id}", {"name": "Updated", "description": "updated desc", "team": "platform"})

print(json.dumps({"status": status, "headers": {}, "body": body}))
