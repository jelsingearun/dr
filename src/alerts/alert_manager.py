import time
from src.alerts.telegram_alert import TelegramAlert
from src.alerts.whatsapp_alert import WhatsAppAlert
from src.utils.police_finder import PoliceFinder

class AlertManager:
    def __init__(self):
        # Kept for compatibility with existing config/tests.
        # Backend still does not play audio; frontend handles voice alerts.
        self.enable_audio = True
        self.enable_visual = True
        self.cooldown_sec = 3
        self._last = 0.0
        self._active = False
        self._telegram = TelegramAlert()
        self._whatsapp = WhatsAppAlert()
        self._police_finder = PoliceFinder()

    def configure(self, cfg):
        # Keep config compatibility, but backend playback remains disabled by design.
        self.enable_audio = bool(cfg.get("enable_audio", True))
        self.enable_visual = bool(cfg.get("enable_visual", True))
        self.cooldown_sec = int(cfg.get("cooldown_sec", 3))

    def update(self, status: str, fatigue_score: float = 0.0, location: dict = None):
        now = time.time()
        
        # --- FEATURE 2: Multi-Level Intelligent Alerts ---
        # Level 1 (Score > 50): Visual Warning Only (Handled by frontend/overlay)
        # Level 2 (Score > 75): Warning notification
        # Level 3 (Score > 90): Critical emergency notification
        
        # Only emit backend alerts for explicit drowsy status to avoid false positives.
        is_drowsy = (status == "DROWSY")
        
        if is_drowsy:
            self._active = True
            
            # Determine Alert Level
            if fatigue_score > 90:
                alert_type = "CRITICAL" 
                interval = 1.0  # Frequent alerts
            elif fatigue_score > 75:
                alert_type = "WARNING"
                interval = 3.0
            else:
                alert_type = "CAUTION"
                interval = 5.0
                

            # Backend audio is disabled; frontend handles voice alerts.
            # Keep backend messaging channels active outside cooldown.
            if (now - self._last) > interval:
                
                if alert_type == "CRITICAL":
                    self._telegram.send_message(
                        f"<b>🚨 CRITICAL ALERT!</b>\nFatigue Score: {int(fatigue_score)}/100.\nDriver is in danger.",
                        location=location
                    )
                    
                    # NEW: Police WhatsApp Alert
                    if location:
                        station = self._police_finder.find_nearest(location["lat"], location["lng"])
                        self._whatsapp.send_alert(
                            f"🚨 *CRITICAL ALERT: Driver Drowsiness Detected*\n*Fatigue Score:* {int(fatigue_score)}/100",
                            location=location,
                            station_info=station
                        )
                elif alert_type == "WARNING":
                    self._telegram.send_message(
                        f"<b>⚠️ Warning</b>\nFatigue Score: {int(fatigue_score)}/100.\nPlease take a break.",
                        location=location
                    )
                else:  # CAUTION
                    self._telegram.send_message(
                        f"<b>💤 Drowsiness Detected</b>\nFatigue Score: {int(fatigue_score)}/100.\nStay alert while driving.",
                        location=location
                    )
                
                # Update last trigger time
                self._last = now
        else:
            self._active = False

    def is_active(self):
        return self.enable_visual and self._active
