import numpy as np
from collections import deque

class TemporalSequenceBuilder:
    def __init__(self, sequence_length=20, feature_size=63):
        """
        Initializes the sliding window buffer.
        maxlen ensures that when the 21st frame arrives, the 1st frame is dropped.
        """
        self.sequence_length = sequence_length
        self.feature_size = feature_size
        self.buffer = deque(maxlen=sequence_length)

    def add_frame_features(self, features):
        """Adds a single frame's 63-feature vector to the memory buffer."""
        if len(features) != self.feature_size:
            raise ValueError(f"Expected {self.feature_size} features, got {len(features)}")
        self.buffer.append(features)

    def is_ready(self):
        """Checks if we have collected enough frames to make a temporal guess."""
        return len(self.buffer) == self.sequence_length

    def get_sequence_tensor(self):
        """
        Converts the memory queue into a 2D matrix for an LSTM/GRU.
        Returns: A numpy array of shape (20, 63)
        """
        if not self.is_ready():
            return None # Not enough data yet to form a sequence
            
        # vstack stacks the 1D arrays vertically into a 2D matrix
        sequence_tensor = np.vstack(self.buffer)
        return sequence_tensor
        
    def clear(self):
        """Flushes the buffer (useful after a gesture is successfully completed)."""
        self.buffer.clear()

# --- Quick Test to prove it works for the Prototype ---
if __name__ == "__main__":
    print("Initializing Temporal Sequence Builder (Length: 20, Features: 63)")
    builder = TemporalSequenceBuilder()
    
    print("\nSimulating webcam streaming...")
    for frame_number in range(1, 21):
        # Simulating dummy normalized MediaPipe data
        dummy_features = np.random.rand(63).tolist() 
        builder.add_frame_features(dummy_features)
        print(f"Frame {frame_number} added. Buffer ready? {builder.is_ready()}")
        
    tensor = builder.get_sequence_tensor()
    print("\nSuccess! Sequence Tensor Generated.")
    print(f"Mathematical Shape: {tensor.shape} -> (Frames, Features)")