# scenario-id: US-05/SC-3
"""SC-3: open_incidents count is at least 1 after creating a new incident."""
import json
import os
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


# Create a service to attach the incident to
_, svc = post("/api/services/", {"name": "SC3-Service", "description": "", "team": "ops"})
service_id = svc["id"]

# Create an incident (status=open by default)
post("/api/incidents/", {
    "title": "SC3 test incident",
    "service_id": service_id,
    "severity": "SEV2",
    "description": "created by SC-3 scenario",
})

# Now fetch the dashboard
req = urllib.request.Request(f"{base_url}/api/dashboard", method="GET")
with urllib.request.urlopen(req) as resp:
    status = resp.status
    body = json.loads(resp.read().decode())

print(json.dumps({"status": status, "headers": {}, "body": body}))
