import numpy as np
from collections import deque

class TemporalBuffer:
    def __init__(self, max_frames=20, feature_size=63):
        """
        Initializes the sliding window buffer.
        Using collections.deque with a maxlen automatically discards the oldest 
        frame when the buffer is full, creating a perfect continuous data stream.
        """
        self.max_frames = max_frames
        self.feature_size = feature_size
        self.buffer = deque(maxlen=max_frames)

    def add_frame(self, features):
        """Ingests a normalized landmark vector from the webcam."""
        if len(features) != self.feature_size:
            raise ValueError(f"Expected {self.feature_size} features, got {len(features)}.")
        self.buffer.append(features)

    def is_full(self):
        """Checks if the buffer has collected enough frames for sequence analysis."""
        return len(self.buffer) == self.max_frames

    def get_sequence(self):
        """
        Exposes the complete sequence to any future temporal model.
        Returns a 2D numpy matrix of shape (max_frames, feature_size).
        """
        if not self.is_full():
            return None
        return np.vstack(self.buffer)

    def clear(self):
        """Flushes the memory queue."""
        self.buffer.clear()