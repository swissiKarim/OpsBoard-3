# scenario-id: US-07/SC-2
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/services")
    page.wait_for_load_state("networkidle")
    # Type into search input — JS input handler calls history.replaceState
    # updating the URL to include search=Pay without a page reload
    inp = page.locator('[data-testid="search-input"]')
    inp.click()
    inp.type("Pay", delay=50)
    # Give the input event handler time to run replaceState
    page.wait_for_timeout(300)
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
