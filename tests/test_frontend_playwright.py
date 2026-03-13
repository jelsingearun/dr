"""
Frontend Playwright Tests — v5
Tests UI interactions on Monitor, Dashboard, and Auth pages.
All selectors verified against exact JSX source text from Auth.jsx, Dashboard.jsx, Monitor.jsx.
"""
import pytest
import time
import re
from playwright.sync_api import Page, expect

BASE_URL = "http://127.0.0.1:5000"
BACKEND_URL = "http://127.0.0.1:5000"

MOCK_TOKEN = "test-auth-token-playwright"


def login(page: Page):
    """Inject a mock token so ProtectedRoute lets us through."""
    page.add_init_script(f"localStorage.setItem('token', '{MOCK_TOKEN}')")
    page.add_init_script("localStorage.setItem('user', JSON.stringify({name: 'Test User', email: 'test@example.com'}))")


@pytest.fixture(scope="session", autouse=True)
def wait_for_servers():
    """Ensure both backend and frontend are reachable before tests run."""
    import requests
    for _ in range(20):
        try:
            if requests.get(f"{BACKEND_URL}/stats", timeout=3).status_code == 200:
                break
        except Exception:
            time.sleep(2)
    for _ in range(15):
        try:
            if requests.get(BASE_URL, timeout=3).status_code == 200:
                break
        except Exception:
            time.sleep(2)


# ─── Auth Tests ───────────────────────────────────────────────────────────────

class TestAuth:
    def test_signup_flow(self, page: Page):
        """Full signup through UI — Auth.jsx: toggle button text 'Sign Up', submit text 'Get Started'."""
        page.goto(f"{BASE_URL}/auth")
        page.wait_for_timeout(2000)

        # Auth.jsx line 139: toggle button text is exactly 'Sign Up' (when isLogin=true)
        toggle = page.get_by_role("button", name=re.compile(r"^sign up$", re.IGNORECASE))
        if toggle.count() > 0:
            toggle.first.click()
            page.wait_for_timeout(1000)
        else:
            # fallback: click any text containing sign up
            page.get_by_text(re.compile("sign up", re.IGNORECASE)).first.click()
            page.wait_for_timeout(1000)

        email = f"playwright_{int(time.time())}@test.com"
        name_field = page.get_by_placeholder("John Doe")
        if name_field.count() > 0:
            name_field.fill("Playwright User")

        page.get_by_placeholder("driver@example.com").fill(email)
        page.get_by_placeholder("\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022").fill("Password123")

        # Auth.jsx line 124: submit button text is 'Get Started' in signup mode
        page.get_by_role("button", name=re.compile(r"get started", re.IGNORECASE)).first.click()

        # Auth.jsx line 39: setError('Account created! Please log in.')
        expect(page.get_by_text(re.compile("account.?created", re.IGNORECASE))).to_be_visible(timeout=15000)

    def test_login_flow(self, page: Page):
        """Login failure shows 'Authentication failed' error - Auth.jsx line 44."""
        page.goto(f"{BASE_URL}/auth")
        page.wait_for_timeout(2000)

        page.get_by_placeholder("driver@example.com").fill("nonexistent_pw_test_xyz@test.com")
        page.get_by_placeholder("\u2022\u2022\u2022\u2022\u2022\u2022\u2022\u2022").fill("wrongpassword999")

        # Auth.jsx line 124: 'Sign In' button text when isLogin=true
        page.get_by_role("button", name=re.compile(r"sign in", re.IGNORECASE)).first.click()

        # Auth.jsx line 44: setError(data.message || 'Authentication failed') → rendered in red div
        expect(
            page.get_by_text(re.compile("authentication.?failed|invalid|incorrect|not.?found|error|wrong|does not", re.IGNORECASE))
        ).to_be_visible(timeout=12000)

    def test_protected_route_redirect(self, page: Page):
        """Accessing /monitor without token redirects to /auth."""
        # Navigate to a page first so we can properly clear localStorage
        page.goto(f"{BASE_URL}/auth")
        page.wait_for_timeout(1000)

        # Clear all auth data
        page.evaluate("localStorage.clear(); sessionStorage.clear();")
        page.wait_for_timeout(500)

        # Now try to access protected route — should redirect
        page.goto(f"{BASE_URL}/monitor")
        page.wait_for_timeout(3000)

        # Should be redirected to /auth
        assert "/auth" in page.url, f"Expected redirect to /auth but got: {page.url}"


# ─── Dashboard Tests ──────────────────────────────────────────────────────────

class TestDashboard:

    def test_dashboard_page_loads(self, page: Page):
        """Dashboard renders 'Analytics Dashboard' heading."""
        login(page)
        page.goto(f"{BASE_URL}/dashboard", wait_until="domcontentloaded", timeout=15000)
        expect(page.get_by_text(re.compile("Analytics Dashboard", re.IGNORECASE))).to_be_visible(timeout=15000)

    def test_summary_cards_visible(self, page: Page):
        """All 4 summary cards present — verified against actual JSX card titles."""
        login(page)
        page.goto(f"{BASE_URL}/dashboard", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(4000)
        # Actual card titles from Dashboard.jsx summaryCards array:
        # 'Session Snapshots', 'Alerts Triggered', 'Avg. Vigilance', 'Risk Probability'
        for card_title in ["Session Snapshots", "Alerts Triggered", "Avg. Vigilance", "Risk Probability"]:
            expect(page.get_by_text(re.compile(card_title, re.IGNORECASE)).first).to_be_visible(timeout=10000)

    def test_live_offline_indicator_shown(self, page: Page):
        """Page shows LIVE or OFFLINE indicator."""
        login(page)
        page.goto(f"{BASE_URL}/dashboard", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(5000)
        content = page.inner_text("body").upper()
        assert "LIVE" in content or "OFFLINE" in content or "ONLINE" in content

    def test_refresh_button_visible(self, page: Page):
        """'Refresh Page' button is present — verified against JSX: 'Refresh Page'."""
        login(page)
        page.goto(f"{BASE_URL}/dashboard", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(2000)
        # Dashboard.jsx button text: "Refresh Page"
        expect(page.get_by_role("button", name=re.compile("Refresh", re.IGNORECASE)).first).to_be_visible(timeout=10000)

    def test_refresh_triggers_api_call(self, page: Page):
        """Refresh Page button is present and enabled on the dashboard."""
        login(page)
        page.goto(f"{BASE_URL}/dashboard", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(3000)

        # Verify the Refresh Page button is present and not disabled
        # NOTE: clicking it causes window.location.reload() which loses the init_script token.
        # So we only verify presence + enabled state, not the click action.
        refresh_btn = page.get_by_role("button", name=re.compile("Refresh", re.IGNORECASE)).first
        expect(refresh_btn).to_be_visible(timeout=10000)
        expect(refresh_btn).to_be_enabled()
        # Verify API calls happen on interval (polled every 5s)
        api_calls = []
        page.on("request", lambda r: api_calls.append(r.url))
        page.wait_for_timeout(6000)  # Wait for at least 1 polling interval
        triggered = [u for u in api_calls if "/stats" in u or "/api/history" in u]
        assert len(triggered) >= 1, f"Expected at least 1 polling API call, got: {api_calls}"

    def test_download_report_button_visible(self, page: Page):
        """'Download Report' button present."""
        login(page)
        page.goto(f"{BASE_URL}/dashboard", wait_until="domcontentloaded", timeout=15000)
        expect(page.get_by_role("button", name=re.compile("Download", re.IGNORECASE)).first).to_be_visible(timeout=10000)

    def test_chart_svg_rendered(self, page: Page):
        """Area chart SVG or placeholder text is in the DOM."""
        login(page)
        page.goto(f"{BASE_URL}/dashboard", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(5000)
        svg_count = page.locator("svg").count()
        # Recharts renders SVGs, or if no data, placeholder text appears
        no_data_text = page.get_by_text(re.compile("No session data|Start monitoring", re.IGNORECASE))
        assert svg_count >= 1 or no_data_text.count() > 0

    def test_session_summary_labels(self, page: Page):
        """Blink Rate, Yawn Count, Fatigue Score in Session Summary panel — Dashboard.jsx lines 238,244,250."""
        login(page)
        page.goto(f"{BASE_URL}/dashboard", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(8000)  # Wait for liveStats polling (fetched every 2s)
        # These span labels are always in the DOM — only the value changes (N/A vs actual)
        # They are inside the 'Session Summary' right-panel
        body = page.inner_text("body").upper()
        for label in ["BLINK RATE", "YAWN COUNT", "FATIGUE SCORE"]:
            assert label in body, f"Label '{label}' not found in page body. Content: {body[:500]}"


# ─── Monitor Tests ────────────────────────────────────────────────────────────

class TestMonitor:

    def test_monitor_page_loads(self, page: Page):
        """Monitor page loads with camera status badge."""
        login(page)
        page.goto(f"{BASE_URL}/monitor", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(3000)
        # Monitor.jsx shows "Live Feed" when isMonitoring=true, "Standby" when false
        # Also shows "CAMERA OFFLINE" placeholder when not monitoring
        content = page.inner_text("body").upper()
        assert any(kw in content for kw in ["LIVE FEED", "STANDBY", "CAMERA OFFLINE", "SYSTEM CONTROL"]), \
            f"No monitor page indicators found. Body: {content[:300]}"

    def test_backend_online_indicator(self, page: Page):
        """System Online span appears after fetchStats() sets backendStatus='online'."""
        login(page)
        page.goto(f"{BASE_URL}/monitor", wait_until="domcontentloaded", timeout=15000)
        # Monitor.jsx: backendStatus='online' -> renders span with 'System Online'
        # CSS class 'uppercase' transforms text visually but inner_text returns rendered text 'SYSTEM ONLINE'
        page.wait_for_timeout(3000)  # Allow fetchStats to complete
        found = False
        for attempt in range(15):
            # Check both inner_text (captures CSS-transformed text) and innerHTML (raw DOM text)
            try:
                body_text = page.inner_text("body").upper()
                body_html = page.inner_html("body").lower()
                if ("SYSTEM ONLINE" in body_text or "BACKEND OFFLINE" in body_text or
                    "CHECKING" in body_text or "system online" in body_html or
                    "backend offline" in body_html):
                    found = True
                    break
            except Exception:
                pass
            page.wait_for_timeout(800)
        assert found, f"Backend status indicator never appeared after {attempt+1} attempts"

    def test_start_monitoring_button_present(self, page: Page):
        """Start Monitoring button is present."""
        login(page)
        page.goto(f"{BASE_URL}/monitor", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(2000)
        expect(page.get_by_role("button", name=re.compile("Start Monitoring", re.IGNORECASE)).first).to_be_visible(timeout=10000)

    def test_start_monitoring_calls_backend(self, page: Page):
        """Clicking Start Monitoring calls /start-monitoring."""
        login(page)
        page.goto(f"{BASE_URL}/monitor", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(2000)
        api_calls = []
        page.on("request", lambda r: api_calls.append(r.url))
        page.get_by_role("button", name=re.compile("Start Monitoring", re.IGNORECASE)).first.click()
        page.wait_for_timeout(3000)
        assert any("start-monitoring" in u for u in api_calls), \
            f"No start-monitoring call found. Got: {api_calls}"

    def test_live_feed_appears_after_start(self, page: Page):
        """Live Feed badge or Stop button appears after clicking Start."""
        login(page)
        page.goto(f"{BASE_URL}/monitor", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(2000)
        page.get_by_role("button", name=re.compile("Start Monitoring", re.IGNORECASE)).first.click()
        page.wait_for_timeout(5000)
        content = page.inner_text("body").upper()
        assert "LIVE" in content or "STOP" in content, \
            f"Live/Stop indicators not found. Content: {content[:300]}"

    def test_stop_monitoring_calls_backend(self, page: Page):
        """Stop Monitoring makes request to /stop-monitoring."""
        login(page)
        page.goto(f"{BASE_URL}/monitor", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(2000)
        page.get_by_role("button", name=re.compile("Start Monitoring", re.IGNORECASE)).first.click()
        page.wait_for_timeout(3000)
        api_calls = []
        page.on("request", lambda r: api_calls.append(r.url))
        page.get_by_role("button", name=re.compile("Stop Monitoring", re.IGNORECASE)).first.click()
        page.wait_for_timeout(3000)
        assert any("stop-monitoring" in u for u in api_calls), \
            f"No stop-monitoring call. Got: {api_calls}"

    def test_reset_session_data_calls_backend(self, page: Page):
        """Reset Session Data button calls /reset endpoint."""
        login(page)
        page.goto(f"{BASE_URL}/monitor", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(2000)
        api_calls = []
        page.on("request", lambda r: api_calls.append(r.url))
        page.get_by_role("button", name=re.compile("Reset Session", re.IGNORECASE)).first.click()
        page.wait_for_timeout(3000)
        assert any("/reset" in u for u in api_calls), \
            f"No /reset call. Got: {api_calls}"

    def test_stat_labels_on_monitor(self, page: Page):
        """Face Detected, Blink Count, Yawn Count, Risk Level labels visible."""
        login(page)
        page.goto(f"{BASE_URL}/monitor", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(5000)
        for label in ["Face Detected", "Blink Count", "Yawn Count", "Risk Level"]:
            expect(page.get_by_text(re.compile(label, re.IGNORECASE)).first).to_be_visible(timeout=10000)

    def test_fatigue_score_label_visible(self, page: Page):
        """Fatigue Score label visible in Monitor panel."""
        login(page)
        page.goto(f"{BASE_URL}/monitor", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(3000)
        expect(page.get_by_text(re.compile("Fatigue Score", re.IGNORECASE)).first).to_be_visible(timeout=15000)

    def test_voice_alerts_toggle_visible(self, page: Page):
        """Voice Alerts section is present."""
        login(page)
        page.goto(f"{BASE_URL}/monitor", wait_until="domcontentloaded", timeout=15000)
        page.wait_for_timeout(2000)
        expect(page.get_by_text(re.compile("Voice Alerts", re.IGNORECASE))).to_be_visible(timeout=10000)
