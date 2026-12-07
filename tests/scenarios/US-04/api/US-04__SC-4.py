# scenario-id: US-04/SC-4
"""SC-4: GET /api/incidents/{id} returns full timeline array with at least one entry."""
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))


def post_json(url, data):
    payload = json.dumps(data).encode()
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())


# Create a service and incident
_, svc = post_json(f"{base_url}/api/services/", {"name": "SC4Svc", "description": "", "team": "ops"})
service_id = svc["id"]

_, inc = post_json(f"{base_url}/api/incidents/", {
    "title": "SC4 timeline test", "service_id": service_id, "severity": "SEV3", "description": ""
})
incident_id = inc["id"]

# Add a status transition to ensure at least one more timeline entry
post_json(f"{base_url}/api/incidents/{incident_id}/status", {"status": "investigating", "comment": "checking"})

# GET the incident — must include timeline with >= 1 entry
with urllib.request.urlopen(f"{base_url}/api/incidents/{incident_id}") as resp:
    status = resp.status
    body = json.loads(resp.read().decode())

# Reshape timeline as {length, items} so platform can evaluate body.timeline.length gte 1
timeline_list = body.get("timeline", [])
body["timeline"] = {"length": len(timeline_list), "items": timeline_list}

print(json.dumps({"status": status, "headers": {}, "body": body}))
