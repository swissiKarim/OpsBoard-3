# scenario-id: US-04/SC-2
"""SC-2: Resolving the last open incident sets the service back to operational."""
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))


def post_json(url, data):
    payload = json.dumps(data).encode()
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())


# Create a service
_, svc = post_json(f"{base_url}/api/services/", {"name": "SC2Svc", "description": "", "team": "ops"})
service_id = svc["id"]

# Create a SEV1 incident
_, inc = post_json(f"{base_url}/api/incidents/", {
    "title": "SC2 outage", "service_id": service_id, "severity": "SEV1", "description": ""
})
incident_id = inc["id"]

# Transition open -> investigating -> resolved
post_json(f"{base_url}/api/incidents/{incident_id}/status", {"status": "investigating", "comment": "looking"})
post_json(f"{base_url}/api/incidents/{incident_id}/status", {"status": "resolved", "comment": "fixed"})

# Check service status — must be operational now
with urllib.request.urlopen(f"{base_url}/api/services/{service_id}") as resp:
    svc_status = resp.status
    svc_body = json.loads(resp.read().decode())

print(json.dumps({"status": svc_status, "headers": {}, "body": svc_body}))
