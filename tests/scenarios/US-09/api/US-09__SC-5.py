# scenario-id: US-09/SC-5
"""SC-5: GET /api/incidents?search=Auth returns filtered results."""
import json
import os
import urllib.request

base = os.environ.get("ASB_API_BASE", os.environ.get("ASB_SVC_WEB_URL", "http://localhost:8000")).rstrip("/")


def post_json(url, data):
    payload = json.dumps(data).encode()
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())


# Create a service and an incident with "Auth" in the title
_, svc = post_json(f"{base}/api/services/", {"name": "SC5-AuthSvc", "team": "security"})
service_id = svc["id"]
post_json(f"{base}/api/incidents/", {
    "title": "Auth service degraded",
    "service_id": service_id,
    "severity": "SEV2",
    "description": "Authentication failures detected",
})

with urllib.request.urlopen(f"{base}/api/incidents/?search=Auth") as resp:
    status = resp.status
    body = json.loads(resp.read().decode())

print(json.dumps({"status": status, "headers": {}, "body": body}))
