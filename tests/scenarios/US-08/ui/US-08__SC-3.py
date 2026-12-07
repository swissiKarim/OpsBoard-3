# scenario-id: US-08/SC-3
from asb_ui import page_session, screenshot
import json
import os
import urllib.request

with page_session() as (page, base_url):
    # Seed a service so edit button is present
    api_base = os.environ.get("ASB_SVC_WEB_URL", base_url).rstrip("/")
    try:
        req = urllib.request.Request(
            api_base + "/api/services/",
            data=b'{"name":"EditTestSvc","team":"ops","description":""}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=10)
    except Exception:
        pass

    page.goto(base_url + "/services", wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(1500)

    # Click first edit button via JS
    page.evaluate(
        "() => { const b = document.querySelector('[data-testid=\"service-edit-button\"]'); if (b) b.click(); }"
    )
    page.wait_for_timeout(1000)

    visible = {
        "service-name-input": page.is_visible('[data-testid="service-name-input"]'),
    }
    screenshot(page, "US-08/SC-3")
    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
