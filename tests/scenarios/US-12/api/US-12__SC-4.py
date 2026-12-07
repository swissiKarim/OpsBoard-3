# scenario-id: US-12/SC-4
import json
import os
import urllib.request

base_url = os.environ.get("ASB_API_BASE", "").rstrip("/")


def api(method, path, body=None):
    url = base_url + path
    data = json.dumps(body).encode() if body is not None else None
    headers = {"Content-Type": "application/json"} if data else {}
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    with urllib.request.urlopen(req) as r:
        return r.status, json.loads(r.read())


# Create a service with exactly one open SEV1 incident
_, svc = api("POST", "/api/services/", {"name": "SC4Svc", "description": "", "team": "ops"})
_, inc = api("POST", "/api/incidents/", {"title": "SC4 Incident", "service_id": svc["id"], "severity": "SEV1", "description": ""})

# Transition: open → investigating → resolved
api("POST", f"/api/incidents/{inc['id']}/status", {"status": "investigating", "comment": "looking"})
api("POST", f"/api/incidents/{inc['id']}/status", {"status": "resolved", "comment": "done"})

# Now check service status — should be operational
status_code, body = api("GET", f"/api/services/{svc['id']}")

print(json.dumps({"status": status_code, "body": body}))
