# scenario-id: US-04/SC-6
"""SC-6: PUT /api/incidents/{id} updates title, severity and description."""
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
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


def put(path, data):
    payload = json.dumps(data).encode()
    req = urllib.request.Request(
        f"{base_url}{path}",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="PUT",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


# Create a service
_, svc = post("/api/services/", {"name": "SC6-Update-Service", "description": "", "team": ""})
svc_id = svc["id"]

# Create an incident
_, inc = post("/api/incidents/", {
    "title": "Original title",
    "service_id": svc_id,
    "severity": "SEV1",
    "description": "original description",
})
inc_id = inc["id"]

# PUT with updated fields
status, body = put(f"/api/incidents/{inc_id}", {
    "title": "Updated title",
    "severity": "SEV2",
    "description": "updated description",
})

print(json.dumps({"status": status, "headers": {}, "body": body}))
