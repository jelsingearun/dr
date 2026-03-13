from collections import deque

class TemporalBuffer:
    def __init__(self, maxlen=30):
        self.maxlen = maxlen
        self.buf = deque(maxlen=maxlen)

    def add(self, feat):
        self.buf.append(feat)

    def full(self):
        return len(self.buf) == self.maxlen

    def as_sequence(self):
        return list(self.buf)
