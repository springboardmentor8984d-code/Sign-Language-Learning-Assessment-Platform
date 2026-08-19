import numpy as np

from backend.app.ai.sequence.sequence_buffer import SequenceBuffer


buffer = SequenceBuffer(sequence_length=20)

for i in range(20):

    frame = np.random.rand(63)

    buffer.add_frame(frame)

print("\nCurrent Buffer Size")

print(buffer.size())

print("\nBuffer Full")

print(buffer.is_full())

print("\nSequence Shape")

print(buffer.get_sequence().shape)