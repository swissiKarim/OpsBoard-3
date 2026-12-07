# scenario-id: US-13/SC-4
"""
SC-4: HTML response for incidents page returns HTTP 200 (skeleton CSS present).
then: status equals 200
"""
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL") or os.environ.get("ASB_API_BASE", "http://localhost:8000")
base_url = base_url.rstrip("/")

req = urllib.request.Request(base_url + "/incidents", headers={"Accept": "text/html"})
with urllib.request.urlopen(req) as resp:
    status = resp.status
    headers = dict(resp.headers)
    body_bytes = resp.read()

body_text = body_bytes.decode("utf-8", errors="replace")

print(json.dumps({
    "status": status,
    "headers": headers,
    "body": {
        "has_skeleton": "skeleton" in body_text,
        "has_empty_state_attr": 'data-testid="empty-state"' in body_text,
        "content_length": len(body_text),
    },
}))
