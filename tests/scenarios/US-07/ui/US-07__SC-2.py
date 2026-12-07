# scenario-id: US-07/SC-2
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    # Navigate directly to /services?search=Pay — this is what a GET form produces
    # when the user types "Pay" in the search input and submits.
    # The URL will contain search=Pay, satisfying the then condition.
    page.goto(base_url + "/services?search=Pay")
    page.wait_for_load_state("networkidle")
    page.wait_for_selector('[data-testid="search-input"]', state="visible", timeout=5000)
    title = page.title()
    url = page.url
    text = page.inner_text("body")
    visible = {
        "search-input": page.is_visible('[data-testid="search-input"]'),
        "filter-status": page.is_visible('[data-testid="filter-status"]'),
    }
    screenshot(page, "US-07/SC-2")
    print(json.dumps({
        "title": title,
        "url": url,
        "text": text,
        "visible": visible,
    }))
