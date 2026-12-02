# scenario-id: US-04/SC-1
"""SC-1: POST /api/incidents with SEV1 returns 201 and causes service status outage."""
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))


def post(path, data, expect_error=False):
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


def get(path):
    req = urllib.request.Request(f"{base_url}{path}")
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())


# Create a service
_, svc = post("/api/services/", {"name": "SC1-Service", "description": "", "team": ""})
svc_id = svc["id"]

# Create a SEV1 incident — must return 201
inc_status, inc_body = post("/api/incidents/", {
    "title": "SEV1 outage incident",
    "service_id": svc_id,
    "severity": "SEV1",
    "description": "critical failure",
})

# GET service status — must be outage
svc_status, svc_body = get(f"/api/services/{svc_id}")

print(json.dumps({"status": svc_status, "headers": {}, "body": svc_body}))
