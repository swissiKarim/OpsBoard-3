# scenario-id: US-07/SC-2
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/services")
    page.wait_for_load_state("networkidle")
    # Fill the search input and submit the form (GET form → URL reflects search param)
    page.fill('[data-testid="search-input"]', "Pay")
    page.press('[data-testid="search-input"]', "Enter")
    page.wait_for_load_state("networkidle")
    title = page.title()
    text = page.inner_text("body")
    visible = {
        "search-input": page.is_visible('[data-testid="search-input"]'),
        "filter-status": page.is_visible('[data-testid="filter-status"]'),
    }
    screenshot(page, "US-07/SC-2")
    print(json.dumps({
        "title": title,
        "url": page.url,
        "text": text,
        "visible": visible,
    }))
