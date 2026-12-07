# scenario-id: US-04/SC-5
"""SC-5: GET /api/incidents supports all filters; response has items key."""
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


# Create a service and incident so there is data
_, svc = post_json(f"{base_url}/api/services/", {"name": "SC5Svc", "description": "", "team": "ops"})
service_id = svc["id"]

post_json(f"{base_url}/api/incidents/", {
    "title": "SC5 filter test", "service_id": service_id, "severity": "SEV2", "description": "filterme"
})

# GET with all supported filters — must return 200 with items key
url = (
    f"{base_url}/api/incidents/"
    f"?status=open&severity=SEV2&service_id={service_id}&search=filter&page=1"
)
with urllib.request.urlopen(url) as resp:
    status = resp.status
    body = json.loads(resp.read().decode())

print(json.dumps({"status": status, "headers": {}, "body": body}))
