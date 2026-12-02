# scenario-id: US-06/SC-3
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/")
    page.wait_for_load_state("networkidle")
    title = page.title()
    text = page.inner_text("body")
    open_incidents_visible = page.is_visible('[data-testid="dashboard-open-incidents"]')
    degraded_services_visible = page.is_visible('[data-testid="dashboard-degraded-services"]')
    screenshot(page, "US-06/SC-3")
    print(json.dumps({
        "title": title,
        "url": page.url,
        "text": text,
        "visible": {
            "dashboard-open-incidents": open_incidents_visible,
            "dashboard-degraded-services": degraded_services_visible,
        },
    }))
