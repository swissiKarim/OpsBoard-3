# scenario-id: US-13/SC-2
"""
SC-2: Error toast appears after a failed action (clicking incident-submit with empty form).
interactions: click@incident-submit
then: visible.toast equals true
"""
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/incidents")
    page.wait_for_load_state("domcontentloaded")

    # Open the new-incident modal first (incident-submit lives inside it)
    page.click('[data-testid="new-incident-button"]')
    page.wait_for_selector('[data-testid="incident-submit"]', timeout=5000)

    # Click submit without filling in required fields — triggers error toast
    page.click('[data-testid="incident-submit"]')

    # Wait for error toast
    page.wait_for_selector('[data-testid="toast"]', timeout=6000)

    visible = {
        "toast": page.is_visible('[data-testid="toast"]'),
    }

    screenshot(page, "US-13/SC-2")

    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
