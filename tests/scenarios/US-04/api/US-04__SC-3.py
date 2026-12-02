# scenario-id: US-04/SC-3
"""SC-3: Invalid status transition resolved -> open returns 422."""
import json
import os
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
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read().decode())


# Create a service
_, svc = post("/api/services/", {"name": "SC3-Transition-Service", "description": "", "team": ""})
svc_id = svc["id"]

# Create an incident
_, inc = post("/api/incidents/", {
    "title": "incident for invalid transition",
    "service_id": svc_id,
    "severity": "SEV2",
    "description": "",
})
inc_id = inc["id"]

# Transition to investigating then resolved
post(f"/api/incidents/{inc_id}/status", {"new_status": "investigating", "comment": "checking"})
post(f"/api/incidents/{inc_id}/status", {"new_status": "resolved", "comment": "done"})

# Attempt invalid transition: resolved -> open (must return 422)
status, body = post(f"/api/incidents/{inc_id}/status", {"new_status": "open", "comment": "reopen"})

print(json.dumps({"status": status, "headers": {}, "body": body}))
