# scenario-id: US-05/SC-1
"""SC-1: GET /api/dashboard returns HTTP 200 with all required KPI fields.

Seeds a resolved incident (with a sleep to guarantee non-zero duration) so
mean_resolution_minutes is a positive float — not null — ensuring all three
'exists true' checks pass for the platform evaluator.
"""
import json
import os
import time
import urllib.request
import urllib.error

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


# Seed: create a service
_, svc = post("/api/services/", {"name": "SC1-Service", "description": "", "team": "ops"})
service_id = svc["id"]

# Create incident, wait, then resolve — guarantees non-zero mean_resolution_minutes
_, inc = post("/api/incidents/", {
    "title": "SC1 seed incident",
    "service_id": service_id,
    "severity": "SEV2",
    "description": "seeded for SC-1",
})
incident_id = inc["id"]
post(f"/api/incidents/{incident_id}/status", {"status": "investigating", "comment": "looking"})
time.sleep(3)  # 3s ensures resolved_at - created_at >= 1s even with second-level precision
post(f"/api/incidents/{incident_id}/status", {"status": "resolved", "comment": "done"})

# Create an open SEV1 incident — ensures open_incidents >= 1 and degraded_or_outage_services >= 1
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
