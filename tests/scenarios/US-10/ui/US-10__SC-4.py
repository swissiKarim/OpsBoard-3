# scenario-id: US-10/SC-4
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/incidents")
    page.wait_for_load_state("networkidle")

    # Open the modal
    page.click('[data-testid="new-incident-button"]')
    page.wait_for_selector('[data-testid="incident-title-input"]', state="visible", timeout=5000)

    # Leave title empty and click submit — should show validation error
    page.click('[data-testid="incident-submit"]')
    page.wait_for_timeout(300)

    # Input should still be visible (modal stays open due to validation)
    title_visible = page.is_visible('[data-testid="incident-title-input"]')

    screenshot(page, "US-10/SC-4")
    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": {
            "incident-title-input": title_visible,
        },
    }))
