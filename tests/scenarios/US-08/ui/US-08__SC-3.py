# scenario-id: US-08/SC-3
from asb_ui import page_session, screenshot
import json
import os
import urllib.request

with page_session() as (page, base_url):
    # Ensure at least one service exists via the API
    api_base = os.environ.get("ASB_SVC_WEB_URL", base_url).rstrip("/")
    req = urllib.request.Request(
        api_base + "/api/services/",
        data=b'{"name":"EditTestSvc","team":"ops","description":""}',
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        urllib.request.urlopen(req, timeout=5)
    except Exception:
        pass  # may already exist

    page.goto(base_url + "/services")
    page.wait_for_load_state("networkidle")
    # Click first edit button
    page.click('[data-testid="service-edit-button"]')
    page.wait_for_selector('[data-testid="service-name-input"]', state="visible")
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
