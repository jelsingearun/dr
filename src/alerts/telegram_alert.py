import os
import requests
from src.utils.logger import get_logger

logger = get_logger()

class TelegramAlert:
    def __init__(self):
        self.bot_token = os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat_id = os.getenv("TELEGRAM_CHAT_ID")
        self.enabled = bool(self.bot_token and self.chat_id)
        # Callback invoked when a message is sent successfully — used to signal the frontend
        self.on_sent = None  # Callable[str] — receives the message text

        if not self.enabled:
            logger.warning("Telegram alerts are disabled: TELEGRAM_BOT_TOKEN or TELEGRAM_CHAT_ID not found in environment.")

    def send_message(self, message: str, location: dict = None):
        if not self.enabled:
            return

        formatted_message = message
        if location and "lat" in location and "lng" in location:
            lat, lng = location["lat"], location["lng"]
            maps_link = f"https://www.google.com/maps?q={lat},{lng}"
            formatted_message += f"\n\n📍 <b>Current Location:</b>\n<a href='{maps_link}'>Open in Google Maps</a>"

        url = f"https://api.telegram.org/bot{self.bot_token}/sendMessage"
        payload = {
            "chat_id": self.chat_id,
            "text": formatted_message,
            "parse_mode": "HTML"
        }

        try:
            response = requests.post(url, json=payload, timeout=10)
            if response.status_code != 200:
                logger.error(f"Failed to send Telegram message: {response.text}")
            else:
                logger.info("Telegram alert sent successfully.")
                # Fire the callback so fastapi_app can set the flag for the frontend
                if self.on_sent:
                    self.on_sent(formatted_message)
        except Exception as e:
            logger.error(f"Error sending Telegram alert: {e}")
