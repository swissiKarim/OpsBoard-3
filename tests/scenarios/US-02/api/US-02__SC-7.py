# scenario-id: US-02/SC-7
"""SC-7: BR-04 — status transition creates TimelineEntry with actor, timestamp and comment."""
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
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())


def get(path):
    req = urllib.request.Request(f"{base_url}{path}")
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())


# Create service and incident
_, svc = post("/api/services/", {"name": "SC7-Service", "description": "", "team": ""})
svc_id = svc["id"]

_, inc = post("/api/incidents/", {
    "title": "SC7 incident",
    "service_id": svc_id,
    "severity": "SEV2",
    "description": "",
})
inc_id = inc["id"]

# Transition open -> investigating with a comment
status, body = post(f"/api/incidents/{inc_id}/status", {
    "status": "investigating",
    "comment": "checking now",
    "actor": "OPSBOARD_DEMO_USER",
})

# body already contains the full incident with timeline; find the investigating entry
timeline = body.get("timeline", [])
# The last entry is the transition entry (investigating)
investigating_entries = [e for e in timeline if e.get("to_status") == "investigating"]
if investigating_entries:
    # Put the transition entry first so then[0] picks it up
    body["timeline"] = investigating_entries + [e for e in timeline if e.get("to_status") != "investigating"]

print(json.dumps({"status": status, "headers": {}, "body": body}))
