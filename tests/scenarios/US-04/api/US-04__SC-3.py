# scenario-id: US-04/SC-3
"""SC-3: Invalid status transition resolved -> open returns HTTP 422."""
import json
import os
import urllib.error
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
_, svc = post_json(f"{base_url}/api/services/", {"name": "SC3Svc", "description": "", "team": "ops"})
service_id = svc["id"]

_, inc = post_json(f"{base_url}/api/incidents/", {
    "title": "SC3 incident", "service_id": service_id, "severity": "SEV2", "description": ""
})
incident_id = inc["id"]

# Resolve the incident via open -> investigating -> resolved
post_json(f"{base_url}/api/incidents/{incident_id}/status", {"status": "investigating", "comment": "a"})
post_json(f"{base_url}/api/incidents/{incident_id}/status", {"status": "resolved", "comment": "b"})

# Attempt invalid transition: resolved -> open — must return 422
try:
    post_json(f"{base_url}/api/incidents/{incident_id}/status", {"status": "open", "comment": "reopen"})
    result_status = 200  # should not reach here
except urllib.error.HTTPError as exc:
    result_status = exc.code

print(json.dumps({"status": result_status, "headers": {}, "body": {}}))
