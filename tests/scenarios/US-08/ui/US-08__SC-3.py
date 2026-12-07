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

    page.goto(base_url + "/services", wait_until="domcontentloaded")
    page.wait_for_timeout(1000)

    # Click first edit button (force bypasses interactability checks)
    page.locator('[data-testid="service-edit-button"]').first.click(force=True)
    page.wait_for_timeout(800)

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
