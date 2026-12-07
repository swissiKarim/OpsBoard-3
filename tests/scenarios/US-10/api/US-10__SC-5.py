# scenario-id: US-10/SC-5
import json
import os
import urllib.request
import urllib.error

base_url = os.environ.get("ASB_API_BASE", os.environ.get("ASB_SVC_WEB_URL", "http://localhost:8000"))

# First create a service to have a valid service_id
req_data = json.dumps({"name": "SC5-Service", "description": "", "team": "ops"}).encode()
req = urllib.request.Request(
    f"{base_url}/api/services/",
    data=req_data,
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req) as r:
    svc_id = json.loads(r.read()).get("id", 1)

# POST with invalid severity → expect 422
payload = json.dumps({
    "title": "Test invalid severity",
    "service_id": svc_id,
    "severity": "INVALID_SEV",
    "description": "",
}).encode()

req2 = urllib.request.Request(
    f"{base_url}/api/incidents/",
    data=payload,
    headers={"Content-Type": "application/json"},
    method="POST",
)

try:
    with urllib.request.urlopen(req2) as r:
        status = r.status
        body = json.loads(r.read())
except urllib.error.HTTPError as e:
    status = e.code
    try:
        body = json.loads(e.read())
    except Exception:
        body = {}

print(json.dumps({
    "status": status,
    "body": body,
}))
