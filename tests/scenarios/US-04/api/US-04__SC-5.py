# scenario-id: US-04/SC-5
"""SC-5: GET /api/incidents supports all filters; response has items array."""
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))


def post(path, data):
    payload = json.dumps(data).encode()
    req = urllib.request.Request(
        f"{base_url}{path}",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


def get(path):
    req = urllib.request.Request(f"{base_url}{path}")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


# Create a service
_, svc = post("/api/services/", {"name": "SC5-Filter-Service", "description": "", "team": ""})
svc_id = svc["id"]

# Create an incident
_, inc = post("/api/incidents/", {
    "title": "filterable incident",
    "service_id": svc_id,
    "severity": "SEV3",
    "description": "filter test",
})

# GET with all supported filters — must return items array
status, body = get(
    f"/api/incidents/?status=open&severity=SEV3&service_id={svc_id}&search=filterable&page=1"
)

print(json.dumps({"status": status, "headers": {}, "body": body}))
