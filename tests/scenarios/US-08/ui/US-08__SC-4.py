# scenario-id: US-08/SC-4
from asb_ui import page_session, screenshot
import json
import os
import urllib.request
from urllib.parse import urlparse

with page_session() as (page, base_url):
    parsed = urlparse(base_url)
    root = f"{parsed.scheme}://{parsed.netloc}"
    services_url = root + "/services"

    # Seed a service so delete button is present
    api_base = os.environ.get("ASB_SVC_WEB_URL", root).rstrip("/")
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

    page.goto(services_url, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(1500)

    # Block auto-reload so toast stays visible
    page.evaluate("() => { window.location.reload = () => {}; }")

    # Auto-accept confirm dialogs
    page.on("dialog", lambda d: d.accept())

    # Click first delete button via JS
    page.evaluate(
        "() => { const b = document.querySelector('[data-testid=\"service-delete-button\"]'); if (b) b.click(); }"
    )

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
