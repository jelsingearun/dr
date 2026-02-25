import numpy as np

class Predictor:
    def __init__(self, model, cfg):
        self.model = model
        self.cfg = cfg
        self._drowsy_streak = 0
        import os
        # Check if fallback is enabled via .env
        self._use_model = os.getenv("ENABLE_CNN_LSTM_FALLBACK", "true").lower() == "true"

    def predict(self, buffer, perclos, is_yawning=False, blink_bpm=0, head_pitch_deg=0):
        """
        Two-Stage Detection Pipeline:
        Stage 1: Heuristics-First (Authoritative)
        Stage 2: CNN-LSTM Fallback (Strictly Gated)
        """
        # --- STAGE 1: HEURISTICS (AUTHORITATIVE) ---
        status_heuristic, prob_heuristic, reason = self._predict_heuristic(buffer, perclos, is_yawning, blink_bpm, head_pitch_deg)
        
        if status_heuristic == "DROWSY":
            # Heuristics are authoritative. Terminate pipeline.
            # No ML invocation allowed.
            from src.utils.logger import get_logger
            get_logger().debug(f"Stage 1 Heuristic Triggered ({reason}) -> DROWSY. Stage 2 (ML) Bypassed.")
            return status_heuristic, prob_heuristic

        # --- STAGE 2: CNN-LSTM FALLBACK (GATED) ---
        # Gated by ENABLE_CNN_LSTM_FALLBACK environment variable
        import os
        enable_ml = os.getenv("ENABLE_CNN_LSTM_FALLBACK", "false").lower() == "true"
        
        if not enable_ml:
            return status_heuristic, prob_heuristic

        if self.model.model is not None and buffer.full():
            seq = buffer.as_sequence()
            y = self.model.predict(seq)
            if y is not None:
                prob_drowsy = float(y[0][0]) if hasattr(y, "__getitem__") else float(y)
                # Model threshold 0.40
                status_model = "DROWSY" if prob_drowsy >= 0.40 else "ALERT"
                
                if status_model == "DROWSY":
                    from src.utils.logger import get_logger
                    get_logger().debug(f"Stage 1 ALERT -> Stage 2 ML Triggered -> DROWSY (Prob: {prob_drowsy:.3f})")
                
                return status_model, prob_drowsy

        return status_heuristic, prob_heuristic

    def _predict_heuristic(self, buffer, perclos, is_yawning, blink_bpm, head_pitch_deg):
        """
        Authoritative Heuristic Rules
        Returns: (status, prob, reason)
        """
        seq = buffer.as_sequence()
        if not seq:
            return "ALERT", 0.0, "Wait for buffer"
            
        # 1. PERCLOS Threshold (Primary Heuristic)
        if perclos > self.cfg.get("perclos_threshold", 0.4):
            return "DROWSY", 0.6, "PERCLOS"

        # 2. Yawning (Behavioral Heuristic)
        if is_yawning:
            return "DROWSY", 0.5, "Yawn"

        # 3. Head Pose / Nodding (Physical Heuristic)
        if abs(head_pitch_deg) > self.cfg.get("head_pitch_threshold_deg", 15):
            return "DROWSY", 0.5, "Head Nod"

        # 4. Excessive Blinking or Prolonged Closure
        ear_vals = [s[0] for s in seq]
        low_ear_frames = sum(1 for e in ear_vals if e < self.cfg.get("ear_threshold", 0.21))
        
        # Prolonged eye closure (streak in buffer)
        if low_ear_frames > self.cfg.get("heuristic_drowsy_frames", 15):
             return "DROWSY", 0.4, "Low EAR Streak"

        # 5. Abnormal Blink Rate (e.g. > 30 BPM might indicate fatigue fighting)
        # Note: Threshold 30 BPM is just an example, can be adjusted in config
        if blink_bpm > self.cfg.get("max_blink_bpm", 30):
            return "DROWSY", 0.4, "High Blink Rate"

        return "ALERT", 0.0, "Normal"
