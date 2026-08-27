"""
TemporalLandmarkBuffer -- a sliding/FIFO window of recent hand-landmark
vectors.

This is pure infrastructure requested for future extensibility (a future
LSTM/Transformer/WLASL sequence model). It does NOT feed into, or change
the input contract of, the existing hand-only Random Forest ASL
classifier -- that model still only ever consumes a single frame's 26
engineered features (see app/services/prediction/feature_engineering.py).

Each buffered vector is the raw representation currently available:

    [x0, y0, z0, x1, y1, z1, ..., x20, y20, z20]   (63 numbers, 21 landmarks x xyz)

Usage:
    buffer = TemporalLandmarkBuffer(max_size=30)
    buffer.push(landmarks_21x3)          # oldest is dropped automatically once full
    seq = buffer.get_sequence()          # list of vectors, oldest -> newest
    buffer.clear()
"""

from __future__ import annotations

from collections import deque
from typing import Deque, List, Optional, Sequence

from app.services.realtime.config import TEMPORAL_BUFFER_SIZE

LandmarkVector = List[float]
LandmarkFrame = Sequence[Sequence[float]]  # 21 x (x, y, z)


def flatten_landmarks(landmarks: LandmarkFrame) -> LandmarkVector:
    """Flatten 21x(x,y,z) landmarks into a flat 63-length vector."""
    flat: LandmarkVector = []
    for point in landmarks:
        flat.extend([float(point[0]), float(point[1]), float(point[2])])
    return flat


class TemporalLandmarkBuffer:
    """Fixed-size FIFO buffer of recent hand-landmark vectors for one
    in-progress gesture attempt. Reusable as-is by a future sequence
    model: `get_sequence()` returns the raw ordered vectors it would need.
    """

    def __init__(self, max_size: int = TEMPORAL_BUFFER_SIZE):
        if max_size <= 0:
            raise ValueError("max_size must be a positive integer.")
        self.max_size = max_size
        self._buffer: Deque[LandmarkVector] = deque(maxlen=max_size)

    def push(self, landmarks: LandmarkFrame) -> None:
        """Append a new frame's landmarks. Oldest entry is dropped
        automatically once the buffer is at capacity (deque maxlen)."""
        self._buffer.append(flatten_landmarks(landmarks))

    def push_vector(self, vector: LandmarkVector) -> None:
        """Append an already-flattened 63-length vector."""
        self._buffer.append(list(vector))

    def get_sequence(self) -> List[LandmarkVector]:
        """Return the buffered vectors, oldest first."""
        return list(self._buffer)

    def get_landmark_frames(self) -> List[List[List[float]]]:
        """Return the buffer reshaped back to a list of 21x3 frames."""
        frames: List[List[List[float]]] = []
        for vector in self._buffer:
            frame = [list(vector[i : i + 3]) for i in range(0, len(vector), 3)]
            frames.append(frame)
        return frames

    def is_full(self) -> bool:
        return len(self._buffer) == self.max_size

    def __len__(self) -> int:
        return len(self._buffer)

    def clear(self) -> None:
        self._buffer.clear()

    def latest(self) -> Optional[LandmarkVector]:
        return self._buffer[-1] if self._buffer else None
