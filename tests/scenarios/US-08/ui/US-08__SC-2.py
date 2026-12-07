# scenario-id: US-08/SC-2
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/services")
    page.wait_for_load_state("domcontentloaded")
    page.wait_for_selector('[data-testid="new-service-button"]', state="attached", timeout=15000)

    # Block auto-reload so we can observe toast while page still contains "NewSvc"
    page.evaluate("""
        () => {
            const orig = window.location.reload.bind(window.location);
            window._origReload = orig;
            window.location.reload = () => {};
        }
    """)

    # Open modal
    page.locator('[data-testid="new-service-button"]').click()
    page.wait_for_selector('[data-testid="service-name-input"]', state="visible", timeout=8000)

    # Fill in fields
    page.fill('[data-testid="service-name-input"]', "NewSvc")
    page.fill('[data-testid="service-team-input"]', "team-a")

    # Submit
    page.locator('[data-testid="service-submit"]').click()

    # Wait for toast
    page.wait_for_selector('[data-testid="toast"]', state="visible", timeout=8000)

    text = page.inner_text("body")
    visible = {
        "toast": page.is_visible('[data-testid="toast"]'),
    }
    screenshot(page, "US-08/SC-2")
    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": text,
        "visible": visible,
    }))
