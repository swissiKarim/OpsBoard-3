# scenario-id: US-08/SC-1
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/services", wait_until="domcontentloaded")
    page.wait_for_timeout(1000)
    # Click the New Service button (force bypasses interactability checks)
    page.locator('[data-testid="new-service-button"]').click(force=True)
    page.wait_for_timeout(800)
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
