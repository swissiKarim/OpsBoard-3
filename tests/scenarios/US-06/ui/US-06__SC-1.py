# scenario-id: US-06/SC-1
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/")
    page.wait_for_load_state("networkidle")
    title = page.title()
    text = page.inner_text("body")
    screenshot(page, "US-06/SC-1")
    print(json.dumps({
        "title": title,
        "url": page.url,
        "text": text,
        "visible": {},
    }))
