# scenario-id: US-13/SC-1
"""
SC-1: Toast with data-testid=toast appears after successfully creating a service.
interactions: type@service-name-input="ToastSvc"; click@service-submit
then: visible.toast equals true
"""
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/services")
    page.wait_for_load_state("domcontentloaded")

    # Type service name
    page.fill('[data-testid="service-name-input"]', "ToastSvc")

    # Click submit — triggers fetch POST to /api/services/, on success shows toast
    page.click('[data-testid="service-submit"]')

    # Wait for toast to appear (data-testid="toast")
    page.wait_for_selector('[data-testid="toast"]', timeout=6000)

    visible = {
        "toast": page.is_visible('[data-testid="toast"]'),
    }

    screenshot(page, "US-13/SC-1")

    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
