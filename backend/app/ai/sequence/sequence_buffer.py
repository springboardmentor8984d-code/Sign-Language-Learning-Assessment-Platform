from collections import deque

import numpy as np


class SequenceBuffer:

    def __init__(self, sequence_length=20):

        self.sequence_length = sequence_length

        self.buffer = deque(maxlen=sequence_length)

    # --------------------------------------------------

    def add_frame(self, feature_vector):

        feature_vector = np.array(
            feature_vector,
            dtype=np.float32
        ).flatten()

        if feature_vector.shape[0] != 63:

            raise ValueError(
                "Each feature vector must contain exactly 63 values."
            )

        self.buffer.append(feature_vector)

    # --------------------------------------------------

    def is_full(self):

        return len(self.buffer) == self.sequence_length

    # --------------------------------------------------

    def get_sequence(self):

        return np.array(
            self.buffer,
            dtype=np.float32
        )

    # --------------------------------------------------

    def clear(self):

        self.buffer.clear()

    # --------------------------------------------------

    def size(self):

        return len(self.buffer)