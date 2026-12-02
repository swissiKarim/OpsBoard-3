# scenario-id: US-05/SC-1
"""SC-1: GET /api/dashboard returns HTTP 200 with all required KPI fields."""
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))

req = urllib.request.Request(f"{base_url}/api/dashboard", method="GET")
with urllib.request.urlopen(req) as resp:
    status = resp.status
    body = json.loads(resp.read().decode())

print(json.dumps({"status": status, "headers": {}, "body": body}))
