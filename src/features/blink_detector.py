class BlinkDetector:
    def __init__(self, threshold=0.21, min_frames=2):
        self.threshold = threshold
        self.min_frames = min_frames
        self._closed_streak = 0
        self.blink_count = 0
        self._prev_closed = False

    def update(self, closed: bool):
        if closed:
            self._closed_streak += 1
        else:
            if self._prev_closed and self._closed_streak >= self.min_frames:
                self.blink_count += 1
            self._closed_streak = 0
        self._prev_closed = closed
