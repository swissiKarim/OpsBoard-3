# scenario-id: US-03/SC-6
"""SC-6: GET /api/services supports page, search and status query parameters with max 20 results."""
import json
import os
import urllib.request
import urllib.parse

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


def get(path):
    req = urllib.request.Request(f"{base_url}{path}")
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())


# Create a few services to ensure there's data
for i in range(3):
    post("/api/services/", {"name": f"SC6-Service-{i}", "description": "sc6 test", "team": "ops"})

# Query with page, search and status parameters
params = urllib.parse.urlencode({"page": 1, "search": "SC6", "status": "operational"})
status, body = get(f"/api/services/?{params}")

print(json.dumps({"status": status, "headers": {}, "body": body}))
