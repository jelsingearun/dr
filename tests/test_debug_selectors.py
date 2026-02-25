"""
Diagnostic test — dumps rendered HTML of Dashboard and Monitor pages
so we can identify correct selectors.
"""
import pytest
from playwright.sync_api import Page


def test_dump_monitor_html(page: Page):
    page.goto("http://localhost:3000/monitor", wait_until="networkidle", timeout=15000)
    page.wait_for_timeout(3000)
    content = page.inner_text("body")
    print("\n\n=== MONITOR PAGE TEXT ===")
    print(content[:3000])
    # Also get all button texts
    buttons = page.locator("button").all()
    print("\n=== BUTTONS ===")
    for b in buttons:
        print(repr(b.inner_text()))


def test_dump_dashboard_html(page: Page):
    page.goto("http://localhost:3000/dashboard", wait_until="networkidle", timeout=15000)
    page.wait_for_timeout(3000)
    content = page.inner_text("body")
    print("\n\n=== DASHBOARD PAGE TEXT ===")
    print(content[:3000])
    buttons = page.locator("button").all()
    print("\n=== BUTTONS ===")
    for b in buttons:
        print(repr(b.inner_text()))
