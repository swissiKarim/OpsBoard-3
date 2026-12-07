# scenario-id: US-13/SC-3
"""
SC-3: Empty state element visible when incident list returns 0 results.
interactions: type@search-input="zzz-no-match-xyz"
then: visible.empty-state equals true
"""
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/incidents")
    page.wait_for_load_state("domcontentloaded")

    # Type a search term that will never match
    page.fill('[data-testid="search-input"]', "zzz-no-match-xyz")

    # Wait for navigation / URL update and page reload (the JS debounces then navigates)
    page.wait_for_url("**/incidents?**q=zzz-no-match-xyz**", timeout=6000)
    page.wait_for_load_state("domcontentloaded")

    # Empty state should now be visible
    page.wait_for_selector('[data-testid="empty-state"]', timeout=5000)

    visible = {
        "empty-state": page.is_visible('[data-testid="empty-state"]'),
    }

    screenshot(page, "US-13/SC-3")

    print(json.dumps({
        "title": page.title(),
        "url": page.url,
        "text": page.inner_text("body"),
        "visible": visible,
    }))
