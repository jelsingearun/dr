import re
import time
from playwright.sync_api import Page, expect

BASE_URL = "http://127.0.0.1:5000"
MOCK_TOKEN = "test-auth-token-full-system"


def _mock_login(page: Page):
    page.add_init_script(f"localStorage.setItem('token', '{MOCK_TOKEN}')")
    page.add_init_script("localStorage.setItem('user', JSON.stringify({name: 'Test User', email: 'test@example.com'}))")


def test_homepage_loads(page: Page):
    """F1.0: Verify homepage reachability and core hero copy."""
    page.goto(BASE_URL)
    expect(page).to_have_title("DriverGuard AI | Real-Time Drowsiness Detection")
    body = page.inner_text("body").upper()
    assert "DRIVER" in body and ("DROWSINESS" in body or "SAFETY" in body)


def test_authentication_flow(page: Page):
    """F1.1 & F1.2: Signup then login flow on current auth UI."""
    page.goto(f"{BASE_URL}/auth")

    # Switch to signup mode on current UI.
    page.get_by_role("button", name="Sign Up").click()

    test_email = f"test_{int(time.time())}@example.com"
    page.get_by_placeholder("John Doe").fill("Test User")
    page.get_by_placeholder("driver@example.com").fill(test_email)
    page.get_by_placeholder("••••••••").fill("password123")
    page.get_by_role("button", name="Get Started").click()

    expect(page.get_by_text("Account created! Please log in.")).to_be_visible(timeout=15000)

    # Login with newly created user.
    page.get_by_placeholder("driver@example.com").fill(test_email)
    page.get_by_placeholder("••••••••").fill("password123")
    page.get_by_role("button", name="Sign In").click()

    expect(page).to_have_url(f"{BASE_URL}/monitor", timeout=15000)


def test_monitor_page_rendering(page: Page):
    """F2.2: Verify monitor page renders with online/offline status and controls."""
    _mock_login(page)
    page.goto(f"{BASE_URL}/monitor")

    expect(page.get_by_text("System Control")).to_be_visible(timeout=10000)
    body = page.inner_text("body").upper()
    assert "SYSTEM ONLINE" in body or "BACKEND OFFLINE" in body or "CHECKING" in body


def test_camera_activation(page: Page):
    """F2.1: Start/Stop monitoring controls function in monitor page."""
    _mock_login(page)
    page.goto(f"{BASE_URL}/monitor")

    start_btn = page.get_by_role("button", name="Start Monitoring")
    expect(start_btn).to_be_visible(timeout=10000)
    start_btn.click()

    expect(page.get_by_role("button", name="Stop Monitoring")).to_be_visible(timeout=10000)
    expect(page.get_by_text("Live Feed")).to_be_visible(timeout=10000)
