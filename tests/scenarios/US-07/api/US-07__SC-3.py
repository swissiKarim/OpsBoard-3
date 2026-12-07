# scenario-id: US-07/SC-3
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))
url = base_url.rstrip("/") + "/api/services?status=operational"

req = urllib.request.Request(url, headers={"Accept": "application/json"})
with urllib.request.urlopen(req) as resp:
    status = resp.status
    body = json.loads(resp.read().decode())

print(json.dumps({"status": status, "headers": {}, "body": body}))
