# scenario-id: US-10/SC-1
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/incidents")
    page.wait_for_load_state("networkidle")

    # Click the new-incident-button to open the modal
    page.click('[data-testid="new-incident-button"]')
    page.wait_for_selector('[data-testid="incident-title-input"]', state="visible", timeout=5000)

    title_visible = page.is_visible('[data-testid="incident-title-input"]')
    submit_visible = page.is_visible('[data-testid="incident-submit"]')

    screenshot(page, "US-10/SC-1")
    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": {
            "incident-title-input": title_visible,
            "incident-submit": submit_visible,
        },
    }))
