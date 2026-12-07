# scenario-id: US-08/SC-5
import json
import os
import urllib.request
import urllib.error

base = os.environ.get("ASB_API_BASE", os.environ.get("ASB_SVC_WEB_URL", "http://localhost:8000")).rstrip("/")

req = urllib.request.Request(
    base + "/api/services/",
    data=b'{"name": ""}',
    headers={"Content-Type": "application/json"},
    method="POST",
)

try:
    with urllib.request.urlopen(req, timeout=10) as resp:
        status = resp.status
        body = json.loads(resp.read().decode())
except urllib.error.HTTPError as e:
    status = e.code
    try:
        body = json.loads(e.read().decode())
    except Exception:
        body = {}

print(json.dumps({"status": status, "headers": {}, "body": body}))
