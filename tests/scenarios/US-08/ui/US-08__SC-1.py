# scenario-id: US-08/SC-1
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/services", wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(1500)

    # Click via JS to bypass Playwright actionability checks
    page.evaluate(
        "() => { const b = document.querySelector('[data-testid=\"new-service-button\"]'); if (b) b.click(); }"
    )
    page.wait_for_timeout(1000)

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
