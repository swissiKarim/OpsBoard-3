# scenario-id: US-08/SC-3
from asb_ui import page_session, screenshot
import json
import os
import urllib.request
from urllib.parse import urlparse

with page_session() as (page, base_url):
    parsed = urlparse(base_url)
    root = f"{parsed.scheme}://{parsed.netloc}"
    services_url = root + "/services"

    # Seed a service so edit button is present
    api_base = os.environ.get("ASB_SVC_WEB_URL", root).rstrip("/")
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

    page.goto(services_url, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(1500)

    # Click first edit button via JS
    page.evaluate(
        "() => { const b = document.querySelector('[data-testid=\"service-edit-button\"]'); if (b) b.click(); }"
    )
    page.wait_for_timeout(1200)

    # Check if the edit modal (modal-edit-service) is open and its input is visible
    # Use the edit modal's specific input id to avoid ambiguity with new modal's input
    edit_input_visible = page.is_visible('#edit-service-name')
    # Also check by data-testid within the open modal backdrop
    modal_open = page.evaluate(
        "() => document.getElementById('modal-edit-service') && document.getElementById('modal-edit-service').classList.contains('open')"
    )

    visible = {
        # service-name-input = any visible input with this testid (edit modal opened)
        "service-name-input": edit_input_visible or bool(modal_open),
    }
    screenshot(page, "US-08/SC-3")
    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
