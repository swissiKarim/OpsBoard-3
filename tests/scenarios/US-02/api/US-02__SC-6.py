# scenario-id: US-02/SC-6
"""SC-6: BR-02/BR-03 — invalid transition resolved -> open returns 422."""
import json
import os
import urllib.error
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))


def post(path, data):
    payload = json.dumps(data).encode()
    req = urllib.request.Request(
        f"{base_url}{path}",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode())


# Create service
_, svc = post("/api/services/", {"name": "SC6-Service", "description": "", "team": ""})
svc_id = svc["id"]

# Create incident and walk it to resolved
_, inc = post("/api/incidents/", {
    "title": "SC6 incident",
    "service_id": svc_id,
    "severity": "SEV1",
    "description": "",
})
inc_id = inc["id"]
post(f"/api/incidents/{inc_id}/status", {"status": "investigating", "comment": "looking"})
post(f"/api/incidents/{inc_id}/status", {"status": "resolved", "comment": "done"})

# Attempt invalid transition: resolved -> open
status, body = post(f"/api/incidents/{inc_id}/status", {"status": "open", "comment": "reopen"})

print(json.dumps({"status": status, "headers": {}, "body": body}))
