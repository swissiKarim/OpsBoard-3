# scenario-id: US-03/SC-3
"""SC-3: POST /api/services with missing required field returns 422 with field errors."""
import json
import os
import urllib.request
import urllib.error

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))

# Send empty body — missing required "name" field
payload = json.dumps({}).encode()
req = urllib.request.Request(
    f"{base_url}/api/services/",
    data=payload,
    headers={"Content-Type": "application/json"},
    method="POST",
)
try:
    with urllib.request.urlopen(req) as resp:
        status = resp.status
        body = json.loads(resp.read().decode())
except urllib.error.HTTPError as e:
    status = e.code
    try:
        raw = e.read()
        body = json.loads(raw.decode()) if raw else {}
    except Exception:
        body = {}

print(json.dumps({"status": status, "headers": {}, "body": body}))
