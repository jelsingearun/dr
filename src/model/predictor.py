import numpy as np

class Predictor:
    def __init__(self, model, cfg):
        self.model = model
        self.cfg = cfg
        self._drowsy_streak = 0
        self._model_drowsy_streak = 0
        import os
        # Check if fallback is enabled via .env
        self._use_model = os.getenv("ENABLE_CNN_LSTM_FALLBACK", "true").lower() == "true"

    def _max_consecutive_low_ear(self, seq):
        """Return longest run of frames where EAR is below threshold."""
        ear_threshold = self.cfg.get("ear_threshold", 0.21)
        best = 0
        current = 0
        for sample in seq:
            ear = sample[0]
            if ear < ear_threshold:
                current += 1
                if current > best:
                    best = current
            else:
                current = 0
        return best

    def _confirm_drowsy(self, status, prob):
        """Debounce drowsy classification to avoid one-blink false positives."""
        confirm_frames = max(1, int(self.cfg.get("drowsy_confirm_frames", 1)))
        if status == "DROWSY":
            self._drowsy_streak += 1
            if self._drowsy_streak >= confirm_frames:
                return "DROWSY", prob
            return "ALERT", 0.0

        self._drowsy_streak = 0
        return status, prob

    def reset_transient_state(self):
        """Clear short-term streak state while preserving model/config references."""
        self._drowsy_streak = 0
        self._model_drowsy_streak = 0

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
                model_threshold = float(self.cfg.get("model_drowsy_threshold", 0.65))
                model_confirm = max(1, int(self.cfg.get("model_confirm_frames", 3)))

                if prob_drowsy >= model_threshold:
                    self._model_drowsy_streak += 1
                else:
                    self._model_drowsy_streak = 0

                status_model = "DROWSY" if self._model_drowsy_streak >= model_confirm else "ALERT"
                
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

        raw_status = "ALERT"
        raw_prob = 0.0
        reason = "Normal"

        # 1. PERCLOS Threshold (Primary Heuristic)
        if perclos > self.cfg.get("perclos_threshold", 0.4):
            raw_status, raw_prob, reason = "DROWSY", 0.6, "PERCLOS"

        # 2. Yawning (Behavioral Heuristic)
        elif is_yawning:
            raw_status, raw_prob, reason = "DROWSY", 0.5, "Yawn"

        # 3. Head Pose / Nodding (Physical Heuristic)
        elif abs(head_pitch_deg) > self.cfg.get("head_pitch_threshold_deg", 15):
            raw_status, raw_prob, reason = "DROWSY", 0.5, "Head Nod"

        # 4. Excessive Blinking or Prolonged Closure
        elif self._max_consecutive_low_ear(seq) >= self.cfg.get("heuristic_drowsy_frames", 15):
            # Require sustained consecutive closure plus elevated closure context.
            closed_ratio = sum(1 for s in seq if len(s) > 2 and float(s[2]) > 0.5) / float(len(seq))
            min_perclos = float(self.cfg.get("low_ear_min_perclos", 0.15))
            min_closed_ratio = float(self.cfg.get("low_ear_min_closed_ratio", 0.45))
            if perclos >= min_perclos and closed_ratio >= min_closed_ratio:
                raw_status, raw_prob, reason = "DROWSY", 0.4, "Low EAR Streak"

        # 5. Abnormal Blink Rate (e.g. > 30 BPM might indicate fatigue fighting)
        # Note: Threshold 30 BPM is just an example, can be adjusted in config
        elif blink_bpm > self.cfg.get("max_blink_bpm", 40):
            raw_status, raw_prob, reason = "DROWSY", 0.4, "High Blink Rate"

        status, prob = self._confirm_drowsy(raw_status, raw_prob)
        return status, prob, reason
