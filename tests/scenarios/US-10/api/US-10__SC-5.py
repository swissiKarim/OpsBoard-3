# scenario-id: US-10/SC-5
import json
import os
import requests

base_url = os.environ.get("ASB_API_BASE", os.environ.get("ASB_SVC_WEB_URL", "http://localhost:8000"))

# First create a service to have a valid service_id
svc_resp = requests.post(f"{base_url}/api/services/", json={"name": "SC5-Service", "description": "", "team": "ops"})
svc_id = svc_resp.json().get("id", 1)

# POST with invalid severity → expect 422
resp = requests.post(f"{base_url}/api/incidents/", json={
    "title": "Test invalid severity",
    "service_id": svc_id,
    "severity": "INVALID_SEV",
    "description": "",
})

print(json.dumps({
    "status": resp.status_code,
    "body": resp.json() if resp.headers.get("content-type", "").startswith("application/json") else resp.text,
}))
