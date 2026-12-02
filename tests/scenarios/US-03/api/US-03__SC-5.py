# scenario-id: US-03/SC-5
"""SC-5: DELETE /api/services/{id} removes the service and returns 204."""
import json
import os
import urllib.request
import urllib.error

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))


def post(path, data):
    payload = json.dumps(data).encode()
    req = urllib.request.Request(
        f"{base_url}{path}",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())


# Create a service to delete
_, svc = post("/api/services/", {"name": "ToDelete", "description": "", "team": ""})
svc_id = svc["id"]

# Delete it
req = urllib.request.Request(
    f"{base_url}/api/services/{svc_id}",
    method="DELETE",
)
try:
    with urllib.request.urlopen(req) as resp:
        status = resp.status
        body = {}
except urllib.error.HTTPError as e:
    status = e.code
    body = {}

print(json.dumps({"status": status, "headers": {}, "body": body}))
