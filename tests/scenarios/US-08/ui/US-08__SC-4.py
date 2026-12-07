# scenario-id: US-08/SC-4
from asb_ui import page_session, screenshot
import json
import os
import urllib.request

with page_session() as (page, base_url):
    # Ensure at least one service exists via the API
    api_base = os.environ.get("ASB_SVC_WEB_URL", base_url).rstrip("/")
    req = urllib.request.Request(
        api_base + "/api/services/",
        data=b'{"name":"DeleteTestSvc","team":"ops","description":""}',
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        urllib.request.urlopen(req, timeout=5)
    except Exception:
        pass

    page.goto(base_url + "/services")
    page.wait_for_load_state("networkidle")

    # Handle the confirm dialog — auto-accept it
    page.on("dialog", lambda d: d.accept())

    # Click first delete button
    page.click('[data-testid="service-delete-button"]')

    # Wait for toast
    page.wait_for_selector('[data-testid="toast"]', state="visible", timeout=5000)

    visible = {
        "toast": page.is_visible('[data-testid="toast"]'),
    }
    screenshot(page, "US-08/SC-4")
    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
