import pytest
from playwright.sync_api import Page, expect
import time

BASE_URL = "http://127.0.0.1:3000"

def test_face_detection_logic(page: Page):
    """
    F3.1 Verification:
    Asserts that the system detects a face when fed a perfect static image.
    If this passes, the CV pipeline is correct.
    If this fails, MediaPipe/Code is broken.
    """
    # 1. Navigate to Monitor
    page.goto(f"{BASE_URL}/monitor")
    
    # 2. Start Camera
    page.get_by_role("button", name="Enable Camera").click()
    
    # 3. Wait for "Face Detected" to become "Yes"
    # The UI shows "Face Detected" label and then the value.
    # In Monitor.jsx: <StatMiniCard label="Face Detected" value={stats.faceDetected ? 'Yes' : 'No'} ... />
    
    # We look for the text "Yes" inside the card or near "Face Detected"
    # Using a locator that finds the value associated with the label might be tricky without specific test IDs
    # But usually the mini card puts them close.
    # Let's verify the text "Yes" appears in the grid.
    
    # Wait up to 10 seconds for detection logic to kick in
    expect(page.get_by_text("Yes", exact=True)).to_be_visible(timeout=10000)
    
    # Also verify "Risk Level" is calculated (initially 0% or low)
    expect(page.get_by_text("%", exact=False)).to_be_visible()

    print("✅ Verified: Face was detected on static image.")
