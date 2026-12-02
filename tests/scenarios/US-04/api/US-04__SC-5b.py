# scenario-id: US-04/SC-5b
"""SC-5b: GET /api/incidents/{id} with unknown id returns 404."""
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))


def get(path):
    req = urllib.request.Request(f"{base_url}{path}")
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


# Request an incident ID that cannot exist
status, body = get("/api/incidents/999999999")

print(json.dumps({"status": status, "headers": {}, "body": body}))
