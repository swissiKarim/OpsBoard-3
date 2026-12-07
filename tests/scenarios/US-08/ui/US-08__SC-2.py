# scenario-id: US-08/SC-2
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/services", wait_until="domcontentloaded")
    page.wait_for_timeout(1000)

    # Block auto-reload so toast stays visible long enough to capture
    page.evaluate("() => { window.location.reload = () => {}; }")

    # Open modal
    page.locator('[data-testid="new-service-button"]').click(force=True)
    page.wait_for_timeout(800)

    # Fill in name and team
    page.fill('[data-testid="service-name-input"]', "NewSvc")
    page.fill('[data-testid="service-team-input"]', "team-a")

    # Submit
    page.locator('[data-testid="service-submit"]').click(force=True)

    # Wait for toast to appear (service was created via API)
    page.wait_for_selector('[data-testid="toast"]', state="visible", timeout=8000)
    toast_visible = page.is_visible('[data-testid="toast"]')

    # Navigate to services page to confirm NewSvc appears in list
    page.goto(base_url + "/services", wait_until="domcontentloaded")
    page.wait_for_timeout(500)

    text = page.inner_text("body")
    visible = {
        "toast": toast_visible,
    }
    screenshot(page, "US-08/SC-2")
    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": text,
        "visible": visible,
    }))
