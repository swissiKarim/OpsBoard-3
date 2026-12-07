# scenario-id: US-08/SC-3
from asb_ui import page_session, screenshot
import json
import os
import urllib.request
import urllib.error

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
        pass  # may already exist or fail — page should still have services

    page.goto(base_url + "/services")
    page.wait_for_load_state("domcontentloaded")
    # Wait for at least one edit button to appear
    page.wait_for_selector('[data-testid="service-edit-button"]', state="attached", timeout=15000)
    page.locator('[data-testid="service-edit-button"]').first.click()
    page.wait_for_selector('[data-testid="service-name-input"]', state="visible", timeout=8000)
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
