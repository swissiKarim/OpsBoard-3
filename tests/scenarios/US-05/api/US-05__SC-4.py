# scenario-id: US-05/SC-4
"""SC-4: mean_resolution_minutes is positive after resolved incidents.

Waits 1 second between creation and resolution to guarantee a non-zero duration.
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


# Create a service
_, svc = post("/api/services/", {"name": "SC4-Service", "description": "", "team": "ops"})
service_id = svc["id"]

# Create an incident
_, inc = post("/api/incidents/", {
    "title": "SC4 test incident",
    "service_id": service_id,
    "severity": "SEV1",
    "description": "created by SC-4 scenario",
})
incident_id = inc["id"]

# Wait to ensure a non-zero elapsed time before resolving
time.sleep(3)  # ensures resolved_at - created_at >= 1s even with second-level timestamp precision

# Transition open -> investigating -> resolved
post(f"/api/incidents/{incident_id}/status", {"status": "investigating", "comment": "looking into it"})
post(f"/api/incidents/{incident_id}/status", {"status": "resolved", "comment": "fixed"})

# Fetch dashboard
req = urllib.request.Request(f"{base_url}/api/dashboard", method="GET")
with urllib.request.urlopen(req) as resp:
    status = resp.status
    body = json.loads(resp.read().decode())

print(json.dumps({"status": status, "headers": {}, "body": body}))
