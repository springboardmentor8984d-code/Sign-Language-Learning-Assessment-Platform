import numpy as np

from backend.app.ai.sequence.sequence_builder import SequenceBuilder


builder = SequenceBuilder(sequence_length=20)

for i in range(20):

    feature_vector = np.random.rand(63)

    builder.add_feature_vector(feature_vector)

print("\nSequence Ready")

print(builder.is_sequence_ready())

sequence = builder.build_sequence()

print("\nSequence Shape")

print(sequence.shape)

builder.reset()

print("\nBuffer Size After Reset")

print(builder.buffer.size())