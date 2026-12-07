# scenario-id: US-04/SC-6
"""SC-6: PUT /api/incidents/{id} updates title, severity and description."""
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


# Create a service and incident
_, svc = post_json(f"{base_url}/api/services/", {"name": "SC6Svc", "description": "", "team": "ops"})
service_id = svc["id"]

_, inc = post_json(f"{base_url}/api/incidents/", {
    "title": "Original title", "service_id": service_id, "severity": "SEV1", "description": "original desc"
})
incident_id = inc["id"]

# PUT to update title, severity, description
put_payload = json.dumps({
    "title": "Updated title",
    "severity": "SEV2",
    "description": "updated desc",
}).encode()
req = urllib.request.Request(
    f"{base_url}/api/incidents/{incident_id}",
    data=put_payload,
    headers={"Content-Type": "application/json"},
    method="PUT",
)
with urllib.request.urlopen(req) as resp:
    status = resp.status
    body = json.loads(resp.read().decode())

print(json.dumps({"status": status, "headers": {}, "body": body}))
