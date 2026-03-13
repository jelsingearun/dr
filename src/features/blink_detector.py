class BlinkDetector:
    def __init__(self, threshold=0.21, min_frames=2, min_open_frames=1, cooldown_frames=0):
        self.threshold = threshold
        self.min_frames = min_frames
        self.min_open_frames = max(1, int(min_open_frames))
        self.cooldown_frames = max(0, int(cooldown_frames))
        self._closed_streak = 0
        self._open_streak = 0
        self._cooldown_streak = 0
        self.blink_count = 0
        self._prev_closed = False
        self._pending_blink = False

    def invalidate_frame(self):
        # Drop partial blink state when EAR/landmarks are unreliable.
        self._closed_streak = 0
        self._open_streak = 0
        self._cooldown_streak = 0
        self._prev_closed = False
        self._pending_blink = False

    def update(self, closed: bool, valid: bool = True):
        if not valid:
            self.invalidate_frame()
            return

        if self._cooldown_streak > 0:
            self._cooldown_streak -= 1

        if closed:
            self._closed_streak += 1
            self._open_streak = 0
            self._pending_blink = False
        else:
            if self._prev_closed and self._closed_streak >= self.min_frames:
                # Mark a possible blink and only confirm after stable eye-open frames.
                self._pending_blink = True
            self._open_streak += 1
            if self._pending_blink and self._open_streak >= self.min_open_frames and self._cooldown_streak == 0:
                self.blink_count += 1
                self._pending_blink = False
                self._cooldown_streak = self.cooldown_frames
            self._closed_streak = 0
        self._prev_closed = closed
