# scenario-id: US-09/SC-2
"""SC-2: GET /api/incidents?severity=SEV1 returns only SEV1 incidents."""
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


# Ensure at least one SEV1 incident exists
_, svc = post_json(f"{base}/api/services/", {"name": "SC2-Svc", "team": "ops"})
service_id = svc["id"]
post_json(f"{base}/api/incidents/", {
    "title": "SC2 SEV1 incident",
    "service_id": service_id,
    "severity": "SEV1",
    "description": "",
})

with urllib.request.urlopen(f"{base}/api/incidents/?severity=SEV1") as resp:
    status = resp.status
    body = json.loads(resp.read().decode())

print(json.dumps({"status": status, "headers": {}, "body": body}))
