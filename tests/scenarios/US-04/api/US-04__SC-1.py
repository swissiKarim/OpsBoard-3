# scenario-id: US-04/SC-1
"""SC-1: POST /api/incidents with SEV1 returns 201 and causes service status outage."""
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
_, svc = post_json(f"{base_url}/api/services/", {"name": "SC1Svc", "description": "", "team": "ops"})
service_id = svc["id"]

# Create a SEV1 incident — must return 201
inc_payload = json.dumps({"title": "SC1 outage", "service_id": service_id, "severity": "SEV1", "description": ""}).encode()
req = urllib.request.Request(
    f"{base_url}/api/incidents/",
    data=inc_payload,
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req) as resp:
    create_status = resp.status
    json.loads(resp.read().decode())

# Check service status — must be outage
with urllib.request.urlopen(f"{base_url}/api/services/{service_id}") as resp:
    svc_status = resp.status
    svc_body = json.loads(resp.read().decode())

print(json.dumps({"status": svc_status, "headers": {}, "body": svc_body}))
