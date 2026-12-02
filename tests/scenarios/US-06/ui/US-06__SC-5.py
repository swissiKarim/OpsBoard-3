# scenario-id: US-06/SC-5
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/")
    page.wait_for_load_state("networkidle")
    title = page.title()
    text = page.inner_text("body")
    recent_list_visible = page.is_visible('[data-testid="recent-incidents-list"]')
    screenshot(page, "US-06/SC-5")
    print(json.dumps({
        "title": title,
        "url": page.url,
        "text": text,
        "visible": {
            "recent-incidents-list": recent_list_visible,
        },
    }))
