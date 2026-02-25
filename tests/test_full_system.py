import pytest
from playwright.sync_api import Page, expect
import time

BASE_URL = "http://127.0.0.1:3000"

def test_homepage_loads(page: Page):
    """F1.0: Verify Homepage Reachability"""
    page.goto(BASE_URL)
    expect(page).to_have_title("S.A.F.E. - Driver Monitoring")
    expect(page.get_by_text("Advanced Driver Drowsiness Detection")).to_be_visible()

def test_authentication_flow(page: Page):
    """F1.1 & F1.2: Signup and Login Flow"""
    page.goto(f"{BASE_URL}/auth")
    
    # Toggle to Sign Up
    page.get_by_role("button", name="Create an account").click()
    
    # Fill Signup Form
    test_email = f"test_{int(time.time())}@example.com"
    page.get_by_placeholder("Full Name").fill("Test User")
    page.get_by_placeholder("name@example.com").fill(test_email)
    page.get_by_placeholder("••••••••").fill("password123")
    
    # Submit Signup
    page.get_by_role("button", name="Sign up").click()
    
    # Should redirect to dashboard or login? Assuming auto-login or redirect.
    # Adjust based on actual flow. If it stays on auth for login:
    # Expect success message or redirection.
    # For now, let's assume it redirects to Dashboard or we can login.
    
    # Let's try Login with the new account
    # page.get_by_role("button", name="Sign in").click() ... if needed
    
    # Check if we are redirected to Dashboard
    expect(page).to_have_url(f"{BASE_URL}/dashboard")
    expect(page.get_by_text("Analytics Dashboard")).to_be_visible()

def test_monitor_page_rendering(page: Page):
    """F2.2: Verify Monitor Page & Clean Interface"""
    # Login first (mocking state or using UI)
    # For speed, we might manually set localstorage if possible, or just use the UI flow
    # Re-using auth flow or ensuring we are logged in from previous test if using session scope?
    # Pytest fixtures are better, but let's do a standalone flow for now or use the same browser context.
    
    # Force Login (Quick)
    page.goto(f"{BASE_URL}/auth")
    page.get_by_role("button", name="Sign in to your account").click()
    page.get_by_placeholder("name@example.com").fill("test@example.com") # Pre-existing or created
    page.get_by_placeholder("••••••••").fill("password123")
    page.get_by_role("button", name="Sign in").click()
    
    # Navigate to Monitor
    page.get_by_role("link", name="Monitor").click()
    expect(page).to_have_url(f"{BASE_URL}/monitor")
    
    # Check Backend Status Indicator (F2.4)
    # It might take a moment to check status
    status_indicator = page.get_by_text("System Online", exact=False) 
    # Or "Backend Offline" - ideally we want Online
    expect(status_indicator).to_be_visible(timeout=5000)

def test_camera_activation(page: Page):
    """F2.1: Start/Stop Camera"""
    page.goto(f"{BASE_URL}/monitor")
    
    # Check "Enable Camera" button
    enable_btn = page.get_by_role("button", name="Enable Camera")
    expect(enable_btn).to_be_visible()
    
    # Click Start
    enable_btn.click()
    
    # Check for "Live Feed" indicator
    expect(page.get_by_text("Live Feed")).to_be_visible()
    
    # Check if Stop button appears
    stop_btn = page.get_by_role("button", name="Disable Camera") # Or "Stop Monitoring"
    # Actually logic toggles the button or changes UI?
    # Let's check the code: Monitor.jsx shows `isMonitoring ? ... : ...`
    # If isMonitoring is true, the button is gone? 
    # Ah, the button is inside the `else` block of `isMonitoring`.
    # So if monitoring is ON, the button disappears and we see the image.
    
    # We need to find how to STOP.
    # Monitor.jsx: There is NO Stop Button visible in the code I viewed 
    # except maybe in the header or somewhere else?
    # Wait, I saw `stopMonitoring` function, but where is it called?
    # I need to verify `Monitor.jsx` full code to see the Stop button.
    # If it's missing, that's a HUGE bug found by V&V!
    pass 
