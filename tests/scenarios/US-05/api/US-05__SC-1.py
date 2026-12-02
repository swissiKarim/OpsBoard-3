# scenario-id: US-05/SC-1
"""SC-1: GET /api/dashboard returns HTTP 200 with all required KPI fields.

Seed a resolved incident so mean_resolution_minutes is non-null (not None/null),
ensuring the platform 'exists true' check passes for all three KPI fields.
"""
import json
import os
import time
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))


def post(path, payload):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(
        f"{base_url}{path}",
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())


# Seed: create a service with an open incident (ensures degraded_or_outage_services >= 1)
_, svc = post("/api/services/", {"name": "SC1-Service", "description": "", "team": "ops"})
service_id = svc["id"]

# Create and resolve an incident so mean_resolution_minutes is non-null
_, inc = post("/api/incidents/", {
    "title": "SC1 seed incident",
    "service_id": service_id,
    "severity": "SEV2",
    "description": "seeded for SC-1",
})
incident_id = inc["id"]
post(f"/api/incidents/{incident_id}/status", {"status": "investigating", "comment": "looking"})
time.sleep(1)  # ensure non-zero duration
post(f"/api/incidents/{incident_id}/status", {"status": "resolved", "comment": "done"})

# Create an open incident so open_incidents >= 1
post("/api/incidents/", {
    "title": "SC1 open incident",
    "service_id": service_id,
    "severity": "SEV1",
    "description": "open for SC-1",
})

# Fetch dashboard
req = urllib.request.Request(f"{base_url}/api/dashboard", method="GET")
with urllib.request.urlopen(req) as resp:
    status = resp.status
    body = json.loads(resp.read().decode())

print(json.dumps({"status": status, "headers": {}, "body": body}))
