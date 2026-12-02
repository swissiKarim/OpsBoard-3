# scenario-id: US-04/SC-2
"""SC-2: Resolving last open incident sets service back to operational."""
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


def get(path):
    req = urllib.request.Request(f"{base_url}{path}")
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())


# Create a service
_, svc = post("/api/services/", {"name": "SC2-Resolve-Service", "description": "", "team": ""})
svc_id = svc["id"]

# Create a SEV1 incident
_, inc = post("/api/incidents/", {
    "title": "SEV1 to resolve",
    "service_id": svc_id,
    "severity": "SEV1",
    "description": "",
})
inc_id = inc["id"]

# Transition open -> investigating
post(f"/api/incidents/{inc_id}/status", {"new_status": "investigating", "comment": "looking into it"})

# Transition investigating -> resolved
post(f"/api/incidents/{inc_id}/status", {"new_status": "resolved", "comment": "fixed"})

# GET service — must be operational now
svc_status, svc_body = get(f"/api/services/{svc_id}")

print(json.dumps({"status": svc_status, "headers": {}, "body": svc_body}))
