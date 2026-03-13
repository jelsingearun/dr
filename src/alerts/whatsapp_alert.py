import os
import requests
from src.utils.logger import get_logger

logger = get_logger()

class WhatsAppAlert:
    """
    Utility to send WhatsApp alerts via an open-source gateway or bridge.
    The message includes the driver's location and nearest police station info.
    """
    def __init__(self):
        self.gateway_url = os.getenv("WHATSAPP_GATEWAY_URL")
        self.target_number = os.getenv("WHATSAPP_TARGET_NUMBER")
        self.enabled = bool(self.gateway_url and self.target_number)
        
        # Callback for successful alert
        self.on_sent = None

        if not self.enabled:
            logger.warning("WhatsApp alerts are disabled: WHATSAPP_GATEWAY_URL or WHATSAPP_TARGET_NUMBER not found in environment.")

    def send_alert(self, message: str, location: dict = None, station_info: dict = None):
        if not self.enabled:
            return

        formatted_message = message
        if station_info:
            formatted_message += f"\n\n🚩 *Nearest Police Station:* {station_info.get('name', 'Unknown')}"
            
        if location:
            lat, lng = location.get("lat"), location.get("lng")
            if lat and lng:
                maps_link = f"https://www.google.com/maps?q={lat},{lng}"
                formatted_message += f"\n\n📍 *Driver Location:* {maps_link}"

        # Note: We use a generic POST request. The format depends on the specific 
        # open-source gateway being used (Twilio-compatible, Matrix bridge, etc.)
        # Here we assume a standard JSON payload.
        payload = {
            "to": self.target_number,
            "message": formatted_message
        }

        try:
            logger.info(f"📱 Dispatching WhatsApp alert to {self.target_number}...")
            response = requests.post(self.gateway_url, json=payload, timeout=10)
            
            if response.status_code in [200, 201, 202]:
                logger.info("WhatsApp alert sent successfully.")
                if self.on_sent:
                    self.on_sent(formatted_message)
            else:
                logger.error(f"Failed to send WhatsApp message: {response.text}")
        except Exception as e:
            logger.error(f"Error sending WhatsApp alert: {e}")
