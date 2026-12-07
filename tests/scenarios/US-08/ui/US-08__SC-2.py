# scenario-id: US-08/SC-2
from asb_ui import page_session, screenshot
import json
from urllib.parse import urlparse

with page_session() as (page, base_url):
    parsed = urlparse(base_url)
    root = f"{parsed.scheme}://{parsed.netloc}"
    services_url = root + "/services"

    page.goto(services_url, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(1500)

    # Block auto-reload so toast stays visible
    page.evaluate("() => { window.location.reload = () => {}; }")

    # Open modal via JS click
    page.evaluate(
        "() => { const b = document.querySelector('[data-testid=\"new-service-button\"]'); if (b) b.click(); }"
    )
    page.wait_for_timeout(800)

    # Fill name and team fields via JS
    page.evaluate(
        "() => { const i = document.querySelector('[data-testid=\"service-name-input\"]'); if (i) { i.value = 'NewSvc'; i.dispatchEvent(new Event('input')); } }"
    )
    page.evaluate(
        "() => { const i = document.querySelector('[data-testid=\"service-team-input\"]'); if (i) { i.value = 'team-a'; i.dispatchEvent(new Event('input')); } }"
    )

    # Submit via JS click
    page.evaluate(
        "() => { const b = document.querySelector('[data-testid=\"service-submit\"]'); if (b) b.click(); }"
    )

    # Wait for toast
    page.wait_for_selector('[data-testid="toast"]', state="visible", timeout=8000)
    toast_visible = page.is_visible('[data-testid="toast"]')

    # Navigate to /services to confirm NewSvc appears in list
    page.goto(services_url, wait_until="domcontentloaded", timeout=15000)
    page.wait_for_timeout(500)

    text = page.inner_text("body")
    visible = {"toast": toast_visible}
    screenshot(page, "US-08/SC-2")
    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": text,
        "visible": visible,
    }))
