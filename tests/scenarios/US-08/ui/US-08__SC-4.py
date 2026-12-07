# scenario-id: US-08/SC-4
from asb_ui import page_session, screenshot
import json
import os
import urllib.request
import urllib.error

with page_session() as (page, base_url):
    # Seed a service so delete button is present
    api_base = os.environ.get("ASB_SVC_WEB_URL", base_url).rstrip("/")
    try:
        req = urllib.request.Request(
            api_base + "/api/services/",
            data=b'{"name":"DeleteTestSvc","team":"ops","description":""}',
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        urllib.request.urlopen(req, timeout=10)
    except Exception:
        pass

    page.goto(base_url + "/services")
    page.wait_for_load_state("domcontentloaded")
    # Wait for at least one delete button
    page.wait_for_selector('[data-testid="service-delete-button"]', state="attached", timeout=15000)

    # Block auto-reload so we can observe toast
    page.evaluate("""
        () => { window.location.reload = () => {}; }
    """)

    # Auto-accept the confirm dialog
    page.on("dialog", lambda d: d.accept())

    page.locator('[data-testid="service-delete-button"]').first.click()

    # Wait for toast
    page.wait_for_selector('[data-testid="toast"]', state="visible", timeout=8000)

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
