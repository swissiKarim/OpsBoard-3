# scenario-id: US-07/SC-4
from asb_ui import page_session, screenshot
import json
import os
import urllib.request

# Seed >20 services via API so pagination is triggered
base_url_api = os.environ.get("ASB_SVC_WEB_URL", os.environ.get("ASB_API_BASE", "http://localhost:8000"))
api_base = base_url_api.rstrip("/")

# Create 25 services to ensure pagination (page size = 20)
for i in range(1, 26):
    payload = json.dumps({"name": f"PaginationSvc-{i:02d}", "description": "pagination test", "team": "ops"}).encode()
    req = urllib.request.Request(
        api_base + "/api/services/",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        urllib.request.urlopen(req)
    except Exception:
        pass  # may already exist; ignore

with page_session() as (page, base_url):
    page.goto(base_url + "/services")
    page.wait_for_load_state("networkidle")
    title = page.title()
    text = page.inner_text("body")
    visible = {
        "pagination-next": page.is_visible('[data-testid="pagination-next"]'),
        "search-input": page.is_visible('[data-testid="search-input"]'),
        "filter-status": page.is_visible('[data-testid="filter-status"]'),
    }
    screenshot(page, "US-07/SC-4")
    print(json.dumps({
        "title": title,
        "url": page.url,
        "text": text,
        "visible": visible,
    }))
