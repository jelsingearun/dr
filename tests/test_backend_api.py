"""
Backend API Tests
Tests all FastAPI endpoints to verify backend detection features are working.
"""
import pytest
import requests
import time

BASE = "http://localhost:5000"
TIMEOUT = 5


class TestBackendAPI:

    # ── Connectivity ──────────────────────────────────────────────────────────
    def test_backend_is_reachable(self):
        """Backend must be online"""
        r = requests.get(f"{BASE}/stats", timeout=TIMEOUT)
        assert r.status_code == 200, "Backend is unreachable"

    def test_swagger_docs_available(self):
        """FastAPI /docs must return HTML"""
        r = requests.get(f"{BASE}/docs", timeout=TIMEOUT)
        assert r.status_code == 200
        assert "text/html" in r.headers.get("content-type", "")

    # ── /stats endpoint ───────────────────────────────────────────────────────
    def test_stats_schema(self):
        """/stats must return all required fields"""
        r = requests.get(f"{BASE}/stats", timeout=TIMEOUT)
        assert r.status_code == 200
        data = r.json()
        required_fields = [
            "status", "eyesClosed", "eyeClosureDuration",
            "blinkCountPerMin", "yawnCount", "isYawning",
            "drowsinessProb", "faceDetected", "driverState",
            "perclosValue", "fatigueScore"
        ]
        for field in required_fields:
            assert field in data, f"Missing field in /stats: {field}"

    def test_stats_fatigue_score_range(self):
        """fatigueScore must be 0–100"""
        r = requests.get(f"{BASE}/stats", timeout=TIMEOUT)
        data = r.json()
        assert 0.0 <= data["fatigueScore"] <= 100.0

    def test_stats_drowsiness_prob_range(self):
        """drowsinessProb must be 0.0–1.0"""
        r = requests.get(f"{BASE}/stats", timeout=TIMEOUT)
        data = r.json()
        assert 0.0 <= data["drowsinessProb"] <= 1.0

    def test_stats_driver_state_values(self):
        """driverState must be one of known values"""
        r = requests.get(f"{BASE}/stats", timeout=TIMEOUT)
        data = r.json()
        assert data["driverState"] in ("normal", "drowsy", "fatigued")

    def test_stats_status_values(self):
        """status must be ALERT or DROWSY"""
        r = requests.get(f"{BASE}/stats", timeout=TIMEOUT)
        data = r.json()
        assert data["status"] in ("ALERT", "DROWSY")

    # ── Monitoring Control ────────────────────────────────────────────────────
    def test_start_monitoring(self):
        """/start-monitoring returns monitoring: true"""
        r = requests.get(f"{BASE}/start-monitoring", timeout=TIMEOUT)
        assert r.status_code == 200
        assert r.json().get("monitoring") is True

    def test_stop_monitoring(self):
        """/stop-monitoring returns monitoring: false"""
        r = requests.get(f"{BASE}/stop-monitoring", timeout=TIMEOUT)
        assert r.status_code == 200
        assert r.json().get("monitoring") is False

    def test_monitoring_cycle_affects_stats(self):
        """Starting monitoring should eventually update face detection attempt"""
        requests.get(f"{BASE}/start-monitoring", timeout=TIMEOUT)
        time.sleep(3)  # Give detection loop time to run
        r = requests.get(f"{BASE}/stats", timeout=TIMEOUT)
        data = r.json()
        # After 3s of monitoring, faceDetected can be True or False
        # but the endpoint must respond without error
        assert "faceDetected" in data
        requests.get(f"{BASE}/stop-monitoring", timeout=TIMEOUT)

    # ── Reset ─────────────────────────────────────────────────────────────────
    def test_reset_clears_stats(self):
        """/reset must clear blink_count, yawn_count etc."""
        requests.get(f"{BASE}/reset", timeout=TIMEOUT)
        r = requests.get(f"{BASE}/stats", timeout=TIMEOUT)
        data = r.json()
        assert data["blinkCountPerMin"] == 0
        assert data["yawnCount"] == 0
        assert data["fatigueScore"] == 0.0
        assert data["perclosValue"] == 0.0

    # ── History ───────────────────────────────────────────────────────────────
    def test_history_returns_list(self):
        """/api/history must return a JSON list"""
        r = requests.get(f"{BASE}/api/history", timeout=TIMEOUT)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_police_alerts_returns_list(self):
        """/api/police-alerts must return a JSON list"""
        r = requests.get(f"{BASE}/api/police-alerts", timeout=TIMEOUT)
        assert r.status_code == 200
        assert isinstance(r.json(), list)

    def test_police_alert_item_schema_when_present(self):
        """If police alerts exist, each item must include key fields."""
        r = requests.get(f"{BASE}/api/police-alerts", timeout=TIMEOUT)
        data = r.json()
        if data:
            item = data[0]
            for key in ["timestamp", "message", "station", "location_link"]:
                assert key in item, f"Missing key '{key}' in police alert item"

    def test_history_item_schema(self):
        """Each history item must have required keys"""
        requests.get(f"{BASE}/start-monitoring", timeout=TIMEOUT)
        time.sleep(12)  # Wait for at least one history snapshot (every 5s)
        requests.get(f"{BASE}/stop-monitoring", timeout=TIMEOUT)
        
        r = requests.get(f"{BASE}/api/history", timeout=TIMEOUT)
        data = r.json()
        
        if data:  # Only assert schema if data exists
            item = data[0]
            for key in ["timestamp", "status", "drowsiness_prob", "blink_count", "yawn_count", "perclos"]:
                assert key in item, f"Missing key '{key}' in history item"

    # ── Video Feed ────────────────────────────────────────────────────────────
    def test_video_feed_starts_streaming(self):
        """/video_feed must return multipart stream header (only when monitoring)"""
        requests.get(f"{BASE}/start-monitoring", timeout=TIMEOUT)
        time.sleep(2)
        r = requests.get(f"{BASE}/video_feed", stream=True, timeout=TIMEOUT)
        content_type = r.headers.get("content-type", "")
        assert "multipart/x-mixed-replace" in content_type, \
            f"Expected multipart stream, got: {content_type}"
        r.close()
        requests.get(f"{BASE}/stop-monitoring", timeout=TIMEOUT)

    # ── Auth ──────────────────────────────────────────────────────────────────
    def test_login_invalid_creds(self):
        """Login with bad credentials must return 401"""
        r = requests.post(f"{BASE}/api/login",
                          json={"email": "fake@test.com", "password": "wrongpass"},
                          timeout=TIMEOUT)
        assert r.status_code == 401
        assert r.json()["success"] is False

    def test_signup_and_login_flow(self):
        """Full signup -> login flow"""
        email = f"testuser_{int(time.time())}@example.com"
        password = "TestPass123"

        # Signup
        r = requests.post(f"{BASE}/api/signup",
                          json={"email": email, "password": password, "name": "Test User"},
                          timeout=TIMEOUT)
        # Could be 200 (success) or 400 (duplicate). Either way, json must have 'success'
        assert "success" in r.json()

        if r.json()["success"]:
            # Login with same credentials
            r2 = requests.post(f"{BASE}/api/login",
                                json={"email": email, "password": password},
                                timeout=TIMEOUT)
            assert r2.status_code == 200
            assert r2.json()["success"] is True
            assert "token" in r2.json()
