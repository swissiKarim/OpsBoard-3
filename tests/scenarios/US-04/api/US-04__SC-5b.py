# scenario-id: US-04/SC-5b
"""SC-5b: GET /api/incidents/{id} with unknown id returns 404."""
import json
import os
import urllib.error
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))

# Use a very large id that cannot exist
unknown_id = 999999999

try:
    with urllib.request.urlopen(f"{base_url}/api/incidents/{unknown_id}") as resp:
        result_status = resp.status
        body = json.loads(resp.read().decode())
except urllib.error.HTTPError as exc:
    result_status = exc.code
    body = {}

print(json.dumps({"status": result_status, "headers": {}, "body": body}))
