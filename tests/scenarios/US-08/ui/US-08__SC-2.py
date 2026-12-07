# scenario-id: US-08/SC-2
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/services")
    page.wait_for_load_state("networkidle")
    # Open new service modal
    page.click('[data-testid="new-service-button"]')
    page.wait_for_selector('[data-testid="service-name-input"]', state="visible")
    # Fill in fields
    page.fill('[data-testid="service-name-input"]', "NewSvc")
    page.fill('[data-testid="service-team-input"]', "team-a")
    # Submit
    page.click('[data-testid="service-submit"]')
    # Wait for toast and page reload
    page.wait_for_selector('[data-testid="toast"]', state="visible", timeout=5000)
    screenshot(page, "US-08/SC-2")
    text = page.inner_text("body")
    visible = {
        "toast": page.is_visible('[data-testid="toast"]'),
    }
    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": text,
        "visible": visible,
    }))
