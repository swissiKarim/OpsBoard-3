# scenario-id: US-12/SC-3
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    # Create service + incident, then resolve it via API
    svc_resp = page.request.post(
        base_url + "/api/services/",
        data=json.dumps({"name": "SC3Svc", "description": "", "team": "ops"}),
        headers={"Content-Type": "application/json"},
    )
    svc = svc_resp.json()

    inc_resp = page.request.post(
        base_url + "/api/incidents/",
        data=json.dumps({"title": "SC3 Incident", "service_id": svc["id"], "severity": "SEV3", "description": ""}),
        headers={"Content-Type": "application/json"},
    )
    inc = inc_resp.json()

    # Advance to investigating
    page.request.post(
        base_url + f"/api/incidents/{inc['id']}/status",
        data=json.dumps({"status": "investigating", "comment": "looking into it"}),
        headers={"Content-Type": "application/json"},
    )
    # Advance to resolved
    page.request.post(
        base_url + f"/api/incidents/{inc['id']}/status",
        data=json.dumps({"status": "resolved", "comment": "fixed"}),
        headers={"Content-Type": "application/json"},
    )

    page.goto(base_url + f"/incidents/{inc['id']}")
    page.wait_for_load_state("networkidle")

    title = page.title()
    text = page.inner_text("body")
    visible = {
        "status-transition-button": page.is_visible('[data-testid="status-transition-button"]'),
    }
    screenshot(page, "US-12/SC-3")
    print(json.dumps({
        "title": title,
        "url": page.url,
        "text": text,
        "visible": visible,
    }))
