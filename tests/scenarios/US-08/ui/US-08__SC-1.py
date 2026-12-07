# scenario-id: US-08/SC-1
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/services")
    page.wait_for_load_state("domcontentloaded")
    # Wait for button to be attached and visible
    page.wait_for_selector('[data-testid="new-service-button"]', state="attached", timeout=15000)
    page.locator('[data-testid="new-service-button"]').click()
    page.wait_for_selector('[data-testid="service-name-input"]', state="visible", timeout=8000)
    visible = {
        "service-name-input": page.is_visible('[data-testid="service-name-input"]'),
        "service-team-input": page.is_visible('[data-testid="service-team-input"]'),
    }
    screenshot(page, "US-08/SC-1")
    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
