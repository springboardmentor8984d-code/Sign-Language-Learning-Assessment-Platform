"""
sequence_buffer.py
---------------------
Thursday Sprint Task 2, Phase 2: Prototype the data-preparation stage
a future sequence model (LSTM/GRU/Transformer) will need, WITHOUT
implementing that model yet.

FrameBuffer stores the last N landmark vectors (rolling window).
SequenceBuilder turns that buffer into a (N, 63) numpy array, the
shape a temporal model would expect as input.

This lets the surrounding infrastructure (buffering, windowing) exist
and be testable today, so swapping in a real sequence model later is
a drop-in replacement rather than a rewrite.
"""

from collections import deque

import numpy as np

DEFAULT_WINDOW_SIZE = 20
NUM_FEATURES = 63


class FrameBuffer:
    """Rolling window of the last `window_size` landmark vectors."""

    def __init__(self, window_size: int = DEFAULT_WINDOW_SIZE):
        self.window_size = window_size
        self._frames = deque(maxlen=window_size)

    def add_frame(self, landmark_vector: list[float]):
        if len(landmark_vector) != NUM_FEATURES:
            raise ValueError(f"Expected {NUM_FEATURES} features, got {len(landmark_vector)}")
        self._frames.append(landmark_vector)

    def is_full(self) -> bool:
        return len(self._frames) == self.window_size

    def __len__(self):
        return len(self._frames)

    def frames(self) -> list[list[float]]:
        return list(self._frames)

    def clear(self):
        self._frames.clear()


class SequenceBuilder:
    """Converts a FrameBuffer's contents into a (N, 63) sequence tensor."""

    @staticmethod
    def build(buffer: FrameBuffer) -> np.ndarray:
        """
        Returns a (window_size, 63) array. If the buffer isn't full yet,
        earlier rows are zero-padded so the shape is always consistent -
        a real sequence model needs a fixed input shape.
        """
        frames = buffer.frames()
        pad_count = buffer.window_size - len(frames)

        if pad_count > 0:
            padding = [[0.0] * NUM_FEATURES for _ in range(pad_count)]
            frames = padding + frames

        return np.array(frames, dtype=np.float64)
