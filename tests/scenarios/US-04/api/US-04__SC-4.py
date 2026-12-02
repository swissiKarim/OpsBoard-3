# scenario-id: US-04/SC-4
"""SC-4: GET /api/incidents/{id} returns full timeline array with at least one entry."""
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
_, svc = post("/api/services/", {"name": "SC4-Timeline-Service", "description": "", "team": ""})
svc_id = svc["id"]

# Create an incident (creates initial timeline entry)
_, inc = post("/api/incidents/", {
    "title": "incident with timeline",
    "service_id": svc_id,
    "severity": "SEV2",
    "description": "timeline test",
})
inc_id = inc["id"]

# Add a status transition to get more timeline entries
post(f"/api/incidents/{inc_id}/status", {"new_status": "investigating", "comment": "investigating now"})

# GET incident — must have timeline array with >= 1 entry
status, body = get(f"/api/incidents/{inc_id}")

print(json.dumps({"status": status, "headers": {}, "body": body}))
