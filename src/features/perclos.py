import time
from collections import deque

class PERCLOS:
    def __init__(self, window_sec=60, threshold=0.4):
        self.window_sec = window_sec
        self.threshold = threshold
        self.events = deque()  # (timestamp, closed_flag)

    def update(self, closed: bool):
        now = time.time()
        self.events.append((now, 1 if closed else 0))
        # purge old
        while self.events and now - self.events[0][0] > self.window_sec:
            self.events.popleft()

    def value(self):
        if not self.events:
            return 0.0
        total = len(self.events)
        closed = sum(v for _, v in self.events)
        return closed / float(total)

    def reset(self):
        """Clear all recorded events, zeroing the PERCLOS value."""
        self.events.clear()
