from playwright.sync_api import sync_playwright
import time
import sys

# Base URL for the local server
BASE_URL = "http://127.0.0.1:5000"

def test_page_navigation():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()
        
        # Capture console messages
        page.on("console", lambda msg: print(f"[Browser Console] {msg.text}"))
        page.on("pageerror", lambda err: print(f"[Browser Error] {err}"))
        
        try:
            # Test Home Page
            print("[TEST] Navigating to Home...")
            page.goto(BASE_URL)
            page.wait_for_load_state("networkidle", timeout=30000)
            print(f"[TEST] Page title: {page.title()}")
            
            # Test Live Detection Page
            print("[TEST] Navigating to Live Detection...")
            # Use a more explicit locator for the link
            live_detection_link = page.locator("a:has-text('Live Detection')").first
            live_detection_link.click()
            
            print("[TEST] Waiting for /monitor content...")
            # Wait for content to appear explicitly
            page.wait_for_selector("h3:has-text('System Control')", timeout=20000)
            print("[TEST] Found System Control header")
            
            # Test Dashboard Page
            print("[TEST] Navigating to Dashboard...")
            page.locator("a:has-text('Dashboard')").first.click()
            page.wait_for_selector("text=Analytics Dashboard", timeout=20000)
            print("[TEST] Found Analytics Dashboard text")
            
            # Test Auth Page
            print("[TEST] Navigating to Auth...")
            page.locator("a:has-text('Login')").first.click()
            page.wait_for_selector("text=Welcome Back", timeout=20000)
            
            # Test About Page
            print("[TEST] Navigating to About...")
            page.locator("a:has-text('About')").first.click()
            page.wait_for_selector("text=Mission", timeout=20000)
            
            print("[PASSED] Navigation tests passed!")
        except Exception as e:
            print(f"[FAILED] Navigation test failed: {e}")
            raise e
        finally:
            browser.close()

def test_monitoring_controls():
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page()
        page.on("console", lambda msg: print(f"[Browser Console] {msg.text}"))
        
        try:
            print("[TEST] Testing Monitoring Controls...")
            page.goto(f"{BASE_URL}/monitor")
            page.wait_for_load_state("networkidle", timeout=30000)
            
            # Wait for any control button
            page.wait_for_selector("button", timeout=20000)
            
            start_btn = page.locator("button:has-text('Start Monitoring')").first
            if not start_btn.is_visible():
                start_btn = page.locator("button:has-text('Enable Camera')").first
            
            if start_btn.is_visible():
                print("[TEST] Clicking Start...")
                start_btn.click()
                
                # Check for Stop button
                page.wait_for_selector("button:has-text('Stop Monitoring')", timeout=20000)
                print("[TEST] Found Stop Monitoring button")
                
                # Test Reset button
                reset_btn = page.locator("button:has-text('Reset Session Data')").first
                reset_btn.click()
                print("[TEST] Clicked Reset")
            else:
                print("[FAILED] Monitoring start button NOT found")
                assert False
            
            print("[PASSED] Monitoring control tests passed!")
        except Exception as e:
            print(f"[FAILED] Monitoring control test failed: {e}")
            raise e
        finally:
            browser.close()

if __name__ == "__main__":
    test_page_navigation()
    test_monitoring_controls()
    print("[DONE] All Playwright E2E tests finished!")
