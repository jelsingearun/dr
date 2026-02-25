import cv2
from src.alerts.alert_manager import AlertManager

class FrameHandler:
    def __init__(self):
        self._latest = None
        self.alert_manager = AlertManager()

    def set_latest_frame(self, frame):
        self._latest = frame

    def latest_frame(self):
        return self._latest

    def init_alerts(self, alert_cfg):
        self.alert_manager.configure(alert_cfg)

    def overlay(self, frame, stats, eye_centers=None):
        annotated = frame.copy()
        h, w = annotated.shape[:2]
        # Text overlays
        cv2.putText(annotated, f"Status: {stats['status']}", (10, 25),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0,255,0) if stats['status']=='ALERT' else (0,0,255), 2)
        cv2.putText(annotated, f"Blink Count: {stats['blink_count']}", (10, 50),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 1)
        cv2.putText(annotated, f"Yawn Count: {stats.get('yawn_count', 0)}", (10, 75),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,0) if stats.get('is_yawning', False) else (255,255,255), 1)
        cv2.putText(annotated, f"PERCLOS: {stats['perclos']:.2f}", (10, 100),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 1)
        cv2.putText(annotated, f"Prob: {stats['drowsiness_prob']:.2f}", (10, 125),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255,255,255), 1)
        
        # Yawning indicator
        if stats.get('is_yawning', False):
            cv2.putText(annotated, "YAWNING!", (w - 150, 30),
                       cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0,255,255), 2)
        
        if eye_centers:
            for c in eye_centers:
                cv2.circle(annotated, (int(c[0]), int(c[1])), 3, (0,255,255), -1)
        # Visual alert banner
        if self.alert_manager.is_active():
            cv2.rectangle(annotated, (0, 0), (w, 40), (0,0,255), -1)
            cv2.putText(annotated, "DROWSY! STAY ALERT", (10, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.9, (255,255,255), 2)
        return annotated
