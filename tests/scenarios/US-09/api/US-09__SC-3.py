# scenario-id: US-09/SC-3
"""SC-3: GET /api/incidents?service_id={id} returns incidents for that service."""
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


# Create a service and an incident for it
_, svc = post_json(f"{base}/api/services/", {"name": "SC3-Svc", "team": "platform"})
service_id = svc["id"]
post_json(f"{base}/api/incidents/", {
    "title": "SC3 incident for service filter",
    "service_id": service_id,
    "severity": "SEV2",
    "description": "",
})

with urllib.request.urlopen(f"{base}/api/incidents/?service_id={service_id}") as resp:
    status = resp.status
    raw = json.loads(resp.read().decode())

# Expose items as array with length as a sibling field so platform can evaluate
# body.items.length gte 1
items = raw.get("items", [])
body = dict(raw)
body["items"] = {"length": len(items), "data": items}

print(json.dumps({"status": status, "headers": {}, "body": body}))
