# scenario-id: US-12/SC-6
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    # Create service + incident
    svc_resp = page.request.post(
        base_url + "/api/services/",
        data=json.dumps({"name": "SC6Svc", "description": "", "team": "ops"}),
        headers={"Content-Type": "application/json"},
    )
    svc = svc_resp.json()

    inc_resp = page.request.post(
        base_url + "/api/incidents/",
        data=json.dumps({"title": "SC6 Incident", "service_id": svc["id"], "severity": "SEV2", "description": ""}),
        headers={"Content-Type": "application/json"},
    )
    inc = inc_resp.json()

    page.goto(base_url + f"/incidents/{inc['id']}")
    page.wait_for_load_state("networkidle")

    # Type comment and submit transition
    page.fill('[data-testid="status-comment-input"]', "done")
    page.click('[data-testid="status-transition-button"]')
    page.wait_for_load_state("networkidle")

    # Wait for the toast to appear
    page.wait_for_selector('[data-testid="toast"]', timeout=5000, state="attached")

    title = page.title()
    text = page.inner_text("body")
    visible = {
        "toast": page.is_visible('[data-testid="toast"]'),
    }
    screenshot(page, "US-12/SC-6")
    print(json.dumps({
        "title": title,
        "url": page.url,
        "text": text,
        "visible": visible,
    }))
