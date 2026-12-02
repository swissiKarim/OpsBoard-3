# scenario-id: US-06/SC-6
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/")
    page.wait_for_load_state("networkidle")
    title = page.title()
    text = page.inner_text("body")
    mean_resolution_visible = page.is_visible('[data-testid="dashboard-mean-resolution"]')
    screenshot(page, "US-06/SC-6")
    print(json.dumps({
        "title": title,
        "url": page.url,
        "text": text,
        "visible": {
            "dashboard-mean-resolution": mean_resolution_visible,
        },
    }))
