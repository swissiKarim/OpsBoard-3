# scenario-id: US-10/SC-2
from asb_ui import page_session, screenshot
import json
import urllib.request

with page_session() as (page, base_url):
    # Pre-create a service via API so we can pick it in the modal
    req_data = json.dumps({"name": "SC2-Service", "description": "", "team": "ops"}).encode()
    req = urllib.request.Request(
        f"{base_url}/api/services/",
        data=req_data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as r:
        svc_id = json.loads(r.read()).get("id", 1)

    page.goto(base_url + "/incidents")
    page.wait_for_load_state("networkidle")

    # Open modal
    page.click('[data-testid="new-incident-button"]')
    page.wait_for_selector('[data-testid="incident-title-input"]', state="visible", timeout=5000)

    # Fill in title
    page.fill('[data-testid="incident-title-input"]', "Auth Failure")

    # Select service and severity
    page.select_option("#modal-service-id", str(svc_id))
    page.select_option("#modal-severity", "SEV2")

    # Submit — JS will redirect to /incidents?created=1&created_title=Auth+Failure
    page.click('[data-testid="incident-submit"]')

    # Wait for navigation to complete (redirect after create)
    page.wait_for_load_state("networkidle", timeout=10000)

    # Toast is rendered on page load from ?created=1 param
    page.wait_for_selector('[data-testid="toast"]', state="visible", timeout=5000)

    body_text = page.inner_text("body")
    toast_visible = page.is_visible('[data-testid="toast"]')

    screenshot(page, "US-10/SC-2")
    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": body_text,
        "visible": {
            "toast": toast_visible,
        },
    }))
