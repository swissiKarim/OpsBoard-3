# scenario-id: US-12/SC-1
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    # Create a service and incident via API, then visit the detail page
    svc_resp = page.request.post(
        base_url + "/api/services/",
        data=json.dumps({"name": "SC1Svc", "description": "", "team": "ops"}),
        headers={"Content-Type": "application/json"},
    )
    svc = svc_resp.json()

    inc_resp = page.request.post(
        base_url + "/api/incidents/",
        data=json.dumps({"title": "SC1 Incident", "service_id": svc["id"], "severity": "SEV2", "description": ""}),
        headers={"Content-Type": "application/json"},
    )
    inc = inc_resp.json()

    page.goto(base_url + f"/incidents/{inc['id']}")
    page.wait_for_load_state("networkidle")

    title = page.title()
    text = page.inner_text("body")
    visible = {
        "incident-timeline": page.is_visible('[data-testid="incident-timeline"]'),
    }
    screenshot(page, "US-12/SC-1")
    print(json.dumps({
        "title": title,
        "url": page.url,
        "text": text,
        "visible": visible,
    }))
