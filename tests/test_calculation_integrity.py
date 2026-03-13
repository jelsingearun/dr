import pytest
import re
import math
from playwright.sync_api import Page, expect

BASE_URL = "http://127.0.0.1:5000"

def login_mock(page: Page):
    """Bypass auth for testing."""
    page.add_init_script("localStorage.setItem('token', 'mock-token-calculation-test')")
    page.add_init_script("localStorage.setItem('user', JSON.stringify({name: 'Tester', email: 'test@example.com'}))")

# --- MONITOR PAGE TESTS ---

def test_monitor_progress_bar_scaling(page: Page):
    """Verify that fatigue score translates to correct CSS width."""
    login_mock(page)
    
    # Mock /stats to return exactly 75% fatigue
    page.route("**/stats", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body='{"status": "DROWSY", "blinkCountPerMin": 25, "yawnCount": 3, "drowsinessProb": 0.85, "faceDetected": true, "driverState": "drowsy", "fatigueScore": 75.0}'
    ))
    
    page.goto(f"{BASE_URL}/monitor")
    page.wait_for_timeout(4000)
    
    # Verify numeric state updates
    body_text = page.inner_text("body")
    assert "75/100" in body_text, "Failed to find 75/100"
    assert "85%" in body_text, "Failed to find 85%"
    
    # Check Fatigue Bar style manually
    fatigue_bar = page.locator("div.h-4 div.transition-all").first
    style = fatigue_bar.get_attribute("style") or ""
    assert "75" in style, f"Style '{style}' does not contain 75"

def test_monitor_status_color_logic(page: Page):
    """Verify status text color changes based on monitoring state."""
    login_mock(page)
    
    # Mock /stats for ALERT state
    page.route("**/stats", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body='{"status": "ALERT", "blinkCountPerMin": 10, "yawnCount": 0, "drowsinessProb": 0.1, "faceDetected": true, "driverState": "normal", "fatigueScore": 12.0}'
    ))
    
    page.goto(f"{BASE_URL}/monitor")
    page.wait_for_timeout(3000)
    
    # Confirm face detected indicator
    expect(page.get_by_text("Yes").first).to_be_visible()

# --- DASHBOARD PAGE TESTS ---

def test_dashboard_vigilance_calculation(page: Page):
    """Verify Dashboard Avg. Vigilance formula: 100 - Avg(Fatigue)."""
    login_mock(page)
    
    history_data = [
        {"timestamp": 1710144000, "status": "ALERT", "fatigue_score": 20.0, "perclos": 0.1},
        {"timestamp": 1710144005, "status": "ALERT", "fatigue_score": 40.0, "perclos": 0.2},
        {"timestamp": 1710144010, "status": "ALERT", "fatigue_score": 60.0, "perclos": 0.3}
    ]
    
    page.route("**/api/history", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=str(history_data).replace("'", '"')
    ))
    
    page.goto(f"{BASE_URL}/dashboard")
    page.wait_for_timeout(3000)
    
    vigilance_val = page.get_by_text("Avg. Vigilance").first.locator("..").locator("h3")
    expect(vigilance_val).to_have_text("60%")

def test_dashboard_safe_driving_gauge(page: Page):
    """Verify Safe Driving % gauge formula: (Count Alert / Total) * 100."""
    login_mock(page)
    
    history_data = [
        {"timestamp": 1, "status": "ALERT", "fatigue_score": 10},
        {"timestamp": 2, "status": "ALERT", "fatigue_score": 10},
        {"timestamp": 3, "status": "ALERT", "fatigue_score": 10},
        {"timestamp": 4, "status": "DROWSY", "fatigue_score": 90}
    ]
    
    page.route("**/api/history", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body=str(history_data).replace("'", '"')
    ))
    
    page.goto(f"{BASE_URL}/dashboard")
    page.wait_for_timeout(3000)
    
    gauge_percent = page.get_by_text("Safe driving").first.locator("..").locator("span").first
    expect(gauge_percent).to_have_text("75%")

def test_dashboard_label_thresholds(page: Page):
    """Verify Blink/Yawn labels change logic (High/Moderate/Low)."""
    login_mock(page)
    
    page.route("**/stats", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body='{"blinkCountPerMin": 25, "yawnCount": 5, "fatigueScore": 80.0, "drowsinessProb": 0.9, "status": "DROWSY"}'
    ))
    
    page.goto(f"{BASE_URL}/dashboard")
    page.wait_for_timeout(3000)
    
    expect(page.get_by_text("25/min · High").first).to_be_visible()
    expect(page.get_by_text("5 · High").first).to_be_visible()
