import pytest
import unittest.mock as mock
from src.utils.police_finder import PoliceFinder
from src.alerts.whatsapp_alert import WhatsAppAlert

class TestPoliceAlert:
    def test_police_finder_logic(self):
        """Test the logic for finding the nearest station from API response"""
        finder = PoliceFinder()
        
        # Mock API response
        mock_response = mock.Mock()
        mock_response.json.return_value = {
            "elements": [
                {"lat": 10.1, "lon": 10.1, "tags": {"name": "Far Station"}},
                {"lat": 10.01, "lon": 10.01, "tags": {"name": "Near Station"}}
            ]
        }
        mock_response.status_code = 200
        
        with mock.patch("requests.post", return_value=mock_response):
            result = finder.find_nearest(10.0, 10.0)
            assert result is not None
            assert result["name"] == "Near Station"

    def test_whatsapp_alert_payload(self):
        """Test that the WhatsApp alert sends the correct payload"""
        with mock.patch.dict("os.environ", {
            "WHATSAPP_GATEWAY_URL": "http://mock-gw",
            "WHATSAPP_TARGET_NUMBER": "+12345"
        }):
            wa = WhatsAppAlert()
            mock_response = mock.Mock()
            mock_response.status_code = 201
            
            with mock.patch("requests.post", return_value=mock_response) as mock_post:
                wa.send_alert("Test Alert", location={"lat": 12.34, "lng": 56.78}, station_info={"name": "Police"})
                
                # Check if post was called
                assert mock_post.called
                args, kwargs = mock_post.call_args
                assert kwargs["json"]["to"] == "+12345"
                assert "Test Alert" in kwargs["json"]["message"]
                assert "Police" in kwargs["json"]["message"]
                assert "google.com/maps" in kwargs["json"]["message"]

if __name__ == "__main__":
    pytest.main([__file__])
