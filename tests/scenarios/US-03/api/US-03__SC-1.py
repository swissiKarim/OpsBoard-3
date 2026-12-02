# scenario-id: US-03/SC-1
"""SC-1: POST /api/services with valid body returns 201 with derived status operational."""
import json
import os
import urllib.request

base_url = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))

payload = json.dumps({"name": "PaymentSvc", "description": "Payment service", "team": "payments"}).encode()
req = urllib.request.Request(
    f"{base_url}/api/services/",
    data=payload,
    headers={"Content-Type": "application/json"},
    method="POST",
)
with urllib.request.urlopen(req) as resp:
    status = resp.status
    body = json.loads(resp.read().decode())

print(json.dumps({"status": status, "headers": {}, "body": body}))
