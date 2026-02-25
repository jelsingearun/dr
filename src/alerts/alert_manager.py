import time
from src.alerts.sound_alert import SoundAlert
from src.alerts.telegram_alert import TelegramAlert
from src.alerts.whatsapp_alert import WhatsAppAlert
from src.utils.police_finder import PoliceFinder

class AlertManager:
    def __init__(self):
        self.enable_audio = True
        self.enable_visual = True
        self.cooldown_sec = 3
        self._last = 0.0
        self._active = False
        self._sound = SoundAlert()
        self._telegram = TelegramAlert()
        self._whatsapp = WhatsAppAlert()
        self._police_finder = PoliceFinder()

    def configure(self, cfg):
        self.enable_audio = bool(cfg.get("enable_audio", True))
        self.enable_visual = bool(cfg.get("enable_visual", True))
        self.cooldown_sec = int(cfg.get("cooldown_sec", 3))

    def update(self, status: str, fatigue_score: float = 0.0, location: dict = None):
        now = time.time()
        
        # --- FEATURE 2: Multi-Level Intelligent Alerts ---
        # Level 1 (Score > 50): Visual Warning Only (Handled by frontend/overlay)
        # Level 2 (Score > 75): Soft Audio Alert
        # Level 3 (Score > 90): Loud Emergency Alarm
        
        is_drowsy = (status == "DROWSY") or (fatigue_score > 50)
        
        if is_drowsy:
            self._active = True
            
            # Determine Alert Level
            if fatigue_score > 90:
                alert_type = "CRITICAL" 
                interval = 1.0  # Frequent alerts
                msg = "CRITICAL: PULL OVER NOW!"
            elif fatigue_score > 75:
                alert_type = "WARNING"
                interval = 3.0
                msg = "Warning: High Fatigue Detected."
            else:
                alert_type = "CAUTION"
                interval = 5.0
                msg = "Caution: Drowsiness signs detected."

            # Trigger Audio/Telegram if outside cooldown
            if self.enable_audio and (now - self._last) > interval:
                
                if alert_type == "CRITICAL":
                    # Play sound 3 times for critical
                    self._sound.play("CRITICAL ALERT! PULL OVER IMMEDIATELY!")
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
                    self._sound.play(msg)
                    self._telegram.send_message(
                        f"<b>⚠️ Warning</b>\nFatigue Score: {int(fatigue_score)}/100.\nPlease take a break.",
                        location=location
                    )
                
                # Update last trigger time
                self._last = now
        else:
            self._active = False

    def is_active(self):
        return self.enable_visual and self._active
