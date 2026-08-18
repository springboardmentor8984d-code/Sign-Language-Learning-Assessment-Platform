import pytest
import numpy as np
from app.ai.feedback import calculate_angle, calculate_finger_angles, evaluate_hand_frame

def test_calculate_angle_basic():
    # Right angle (90 degrees) at origin (0, 0, 0)
    a = np.array([1.0, 0.0, 0.0])
    b = np.array([0.0, 0.0, 0.0])
    c = np.array([0.0, 1.0, 0.0])
    
    angle = calculate_angle(a, b, c)
    assert abs(angle - 90.0) < 1e-5

def test_calculate_angle_straight():
    # Straight line (180 degrees)
    a = np.array([-1.0, 0.0, 0.0])
    b = np.array([0.0, 0.0, 0.0])
    c = np.array([1.0, 0.0, 0.0])
    
    angle = calculate_angle(a, b, c)
    assert abs(angle - 180.0) < 1e-5

def test_calculate_angle_zero_division():
    # Zero length vector should return 0.0 without NaN or crash
    a = np.array([0.0, 0.0, 0.0])
    b = np.array([0.0, 0.0, 0.0])
    c = np.array([1.0, 0.0, 0.0])
    
    angle = calculate_angle(a, b, c)
    assert angle == 0.0
    assert not np.isnan(angle)

def test_calculate_finger_angles():
    # Dummy 21 hand landmarks
    landmarks = np.zeros((21, 3))
    # Index finger straight line: landmark 5 -> 6 -> 7
    landmarks[5] = np.array([0.0, 0.0, 0.0])
    landmarks[6] = np.array([0.0, 1.0, 0.0])
    landmarks[7] = np.array([0.0, 2.0, 0.0])
    
    # Thumb and index tips
    landmarks[2] = np.array([0.0, 0.0, 0.0])
    landmarks[4] = np.array([1.0, 0.0, 0.0])
    landmarks[8] = np.array([0.0, 3.0, 0.0])

    angles = calculate_finger_angles(landmarks)
    assert "index_pip" in angles
    assert not np.isnan(angles["index_pip"])

def test_evaluate_hand_frame():
    hand_landmarks = [{'x': 0.1 * i, 'y': 0.1 * i, 'z': 0.0} for i in range(21)]
    is_correct, feedback = evaluate_hand_frame(hand_landmarks)
    assert isinstance(is_correct, bool)
    assert isinstance(feedback, list)
