# scenario-id: US-09/SC-1
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    from urllib.parse import urlparse
    parsed = urlparse(base_url)
    root = f"{parsed.scheme}://{parsed.netloc}"
    services_url = root + "/services"

    page.goto(services_url, wait_until="domcontentloaded", timeout=30000)
    page.wait_for_timeout(1500)

    visible = {
        "search-input": page.is_visible('[data-testid="search-input"]'),
        "filter-status": page.is_visible('[data-testid="filter-status"]'),
    }

    screenshot(page, "US-09/SC-1")
    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
