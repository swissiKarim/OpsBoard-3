# scenario-id: US-05/SC-2
"""SC-2: incidents_per_day covers exactly 14 days."""
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))

req = urllib.request.Request(f"{base_url}/api/dashboard", method="GET")
with urllib.request.urlopen(req) as resp:
    status = resp.status
    body = json.loads(resp.read().decode())

print(json.dumps({"status": status, "headers": {}, "body": body}))
