# scenario-id: US-03/SC-7
"""SC-7: OpenAPI docs accessible at GET /docs listing all service endpoints."""
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))

req = urllib.request.Request(f"{base_url}/docs")
with urllib.request.urlopen(req) as resp:
    status = resp.status
    body = resp.read().decode()

print(json.dumps({"status": status, "headers": {}, "body": body}))
