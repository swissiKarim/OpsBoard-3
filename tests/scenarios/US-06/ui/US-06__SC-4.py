# scenario-id: US-06/SC-4
from asb_ui import page_session, screenshot
import json

with page_session() as (page, base_url):
    page.goto(base_url + "/")
    page.wait_for_load_state("networkidle")
    title = page.title()
    text = page.inner_text("body")
    chart_visible = page.is_visible('[data-testid="incidents-per-day-chart"]')
    screenshot(page, "US-06/SC-4")
    print(json.dumps({
        "title": title,
        "url": page.url,
        "text": text,
        "visible": {
            "incidents-per-day-chart": chart_visible,
        },
    }))
