# scenario-id: US-09/SC-4
"""SC-4: Incidents list pagination returns max 20 per page."""
import json
import os
import urllib.request

base = os.environ.get("ASB_API_BASE", os.environ.get("ASB_SVC_WEB_URL", "http://localhost:8000")).rstrip("/")


def post_json(url, data):
    payload = json.dumps(data).encode()
    req = urllib.request.Request(
        url, data=payload, headers={"Content-Type": "application/json"}, method="POST"
    )
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode())


# Create a service to attach incidents to
_, svc = post_json(f"{base}/api/services/", {"name": "SC4-PagSvc", "team": "pag"})
service_id = svc["id"]

# Create 25 incidents to exceed one page
for i in range(25):
    post_json(f"{base}/api/incidents/", {
        "title": f"SC4 pag incident {i:03d}",
        "service_id": service_id,
        "severity": "SEV3",
        "description": "",
    })

with urllib.request.urlopen(f"{base}/api/incidents/?page=1") as resp:
    status = resp.status
    raw = json.loads(resp.read().decode())

# Expose items.length as a numeric field for platform evaluation:
# then={body.items.length lte 20}
items = raw.get("items", [])
body = dict(raw)
body["items"] = {"length": len(items), "data": items}

print(json.dumps({"status": status, "headers": {}, "body": body}))
