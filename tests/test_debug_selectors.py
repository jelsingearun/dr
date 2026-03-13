"""
Diagnostic test — dumps rendered HTML of Dashboard and Monitor pages
so we can identify correct selectors.
"""
import pytest
from playwright.sync_api import Page

BASE_URL = "http://127.0.0.1:5000"

def login_mock(page: Page):
    page.add_init_script("localStorage.setItem('token', 'mock-token')")
    page.add_init_script("localStorage.setItem('user', JSON.stringify({name: 'Tester'}))")


def test_dump_monitor_html(page: Page):
    login_mock(page)
    page.goto(f"{BASE_URL}/monitor", wait_until="networkidle", timeout=15000)
    page.wait_for_timeout(3000)
    content = page.inner_text("body")
    print("\n\n=== MONITOR PAGE TEXT ===")
    print(content[:3000])
    buttons = page.locator("button").all()
    print("\n=== BUTTONS ===")
    for b in buttons:
        print(repr(b.inner_text()))


def test_dump_dashboard_html(page: Page):
    login_mock(page)
    page.goto(f"{BASE_URL}/dashboard", wait_until="networkidle", timeout=15000)
    page.wait_for_timeout(3000)
    content = page.inner_text("body")
    print("\n\n=== DASHBOARD PAGE TEXT ===")
    print(content[:3000])
    buttons = page.locator("button").all()
    print("\n=== BUTTONS ===")
    for b in buttons:
        print(repr(b.inner_text()))
