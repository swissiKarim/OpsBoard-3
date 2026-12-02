# scenario-id: US-02/SC-5
"""SC-5: BR-02/BR-03 — valid state transition open -> investigating succeeds."""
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


# Create service
_, svc = post("/api/services/", {"name": "SC5-Service", "description": "", "team": ""})
svc_id = svc["id"]

# Create incident
_, inc = post("/api/incidents/", {
    "title": "SC5 incident",
    "service_id": svc_id,
    "severity": "SEV2",
    "description": "",
})
inc_id = inc["id"]

# Transition open -> investigating
status, body = post(f"/api/incidents/{inc_id}/status", {
    "status": "investigating",
    "comment": "checking now",
})

print(json.dumps({"status": status, "headers": {}, "body": body}))
