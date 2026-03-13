import pytest
from playwright.sync_api import Page, expect
import time

BASE_URL = "http://127.0.0.1:5000"

def login_mock(page):
    page.add_init_script("localStorage.setItem('token', 'mock-token')")
    page.add_init_script("localStorage.setItem('user', JSON.stringify({name: 'Tester'}))")

def test_face_detection_logic(page: Page):
    """
    F3.1 Verification:
    Asserts that the system detects a face when mocked.
    Uses a route mock to simulate the /stats endpoint returning faceDetected: true.
    This validates that the frontend reacts correctly to detection data.
    """
    login_mock(page)

    # Mock /stats to simulate a face being detected
    page.route("**/stats", lambda route: route.fulfill(
        status=200,
        content_type="application/json",
        body='{"status": "ALERT", "blinkCountPerMin": 15, "yawnCount": 1, "drowsinessProb": 0.2, "faceDetected": true, "driverState": "normal", "fatigueScore": 20.0}'
    ))

    # Navigate to Monitor
    page.goto(f"{BASE_URL}/monitor")
    page.wait_for_timeout(3000)

    # The UI shows "FACE DETECTED" label alongside a "Yes" value
    expect(page.get_by_text("Yes").first).to_be_visible(timeout=10000)

    # Also verify "Risk Level" is displayed (% sign present)
    body = page.inner_text("body")
    assert "%" in body, "No percentage metrics found on monitor page"

    print("✅ Verified: Face detection UI renders correctly from mocked data.")
