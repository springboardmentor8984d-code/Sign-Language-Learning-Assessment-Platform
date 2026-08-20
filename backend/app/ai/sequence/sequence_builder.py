import numpy as np

from backend.app.ai.sequence.sequence_buffer import SequenceBuffer


class SequenceBuilder:

    def __init__(self, sequence_length=20):

        self.buffer = SequenceBuffer(sequence_length)

    # --------------------------------------------------

    def add_feature_vector(self, feature_vector):

        self.buffer.add_frame(feature_vector)

    # --------------------------------------------------

    def is_sequence_ready(self):

        return self.buffer.is_full()

    # --------------------------------------------------

    def build_sequence(self):

        if not self.buffer.is_full():

            raise ValueError(
                "Sequence is not complete."
            )

        sequence = self.buffer.get_sequence()

        return np.array(
            sequence,
            dtype=np.float32
        )

    # --------------------------------------------------

    def reset(self):

        self.buffer.clear()