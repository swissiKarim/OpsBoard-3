# scenario-id: US-03/SC-2
"""SC-2: GET /api/services/{id} with unknown id returns 404."""
import json
import os
import urllib.request
import urllib.error

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))

try:
    req = urllib.request.Request(f"{base_url}/api/services/999999999")
    with urllib.request.urlopen(req) as resp:
        status = resp.status
        body = json.loads(resp.read().decode())
except urllib.error.HTTPError as e:
    status = e.code
    body = {}

print(json.dumps({"status": status, "headers": {}, "body": body}))
