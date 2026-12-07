# scenario-id: US-10/SC-2
from asb_ui import page_session, screenshot
import json
import requests

with page_session() as (page, base_url):
    # Pre-create a service via API so we can pick it in the modal
    api_base = base_url
    svc_resp = requests.post(f"{api_base}/api/services/", json={"name": "SC2-Service", "description": "", "team": "ops"})
    svc_id = svc_resp.json().get("id", 1)

    page.goto(base_url + "/incidents")
    page.wait_for_load_state("networkidle")

    # Open modal
    page.click('[data-testid="new-incident-button"]')
    page.wait_for_selector('[data-testid="incident-title-input"]', state="visible", timeout=5000)

    # Fill in title
    page.fill('[data-testid="incident-title-input"]', "Auth Failure")

    # Select service and severity via JS (selects may not be testid-targeted)
    page.select_option("#modal-service-id", str(svc_id))
    page.select_option("#modal-severity", "SEV2")

    # Submit
    page.click('[data-testid="incident-submit"]')

    # Wait for page reload (incident created → reload)
    page.wait_for_load_state("networkidle", timeout=10000)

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
