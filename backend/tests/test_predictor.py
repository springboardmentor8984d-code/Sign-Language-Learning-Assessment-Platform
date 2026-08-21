from unittest.mock import MagicMock

import numpy as np

from app.ai.ml.inference import predictor


def _fake_landmarks():
    return [0.1] * 63


def test_no_hand_detected_returns_no_hand_status(monkeypatch):
    monkeypatch.setattr(predictor, "_extract_raw_landmarks", lambda image: None)
    result = predictor.predict(np.zeros((10, 10, 3), dtype=np.uint8))
    assert result.status == "no_hand"
    assert result.gesture is None


def test_high_confidence_prediction_is_ok(monkeypatch):
    monkeypatch.setattr(predictor, "_extract_raw_landmarks", lambda image: _fake_landmarks())

    fake_model = MagicMock()
    fake_model.predict_proba.return_value = np.array([[0.05, 0.95]])
    fake_model.classes_ = np.array(["A", "B"])
    monkeypatch.setattr(predictor, "load_latest_model", lambda: (fake_model, "v-test"))

    result = predictor.predict(np.zeros((10, 10, 3), dtype=np.uint8))
    assert result.status == "ok"
    assert result.gesture == "B"
    assert result.confidence == 0.95


def test_low_confidence_prediction_is_flagged(monkeypatch):
    monkeypatch.setattr(predictor, "_extract_raw_landmarks", lambda image: _fake_landmarks())
    monkeypatch.setattr(predictor.settings, "CONFIDENCE_THRESHOLD", 0.6)

    fake_model = MagicMock()
    fake_model.predict_proba.return_value = np.array([[0.45, 0.55]])  # below 0.6 threshold
    fake_model.classes_ = np.array(["A", "B"])
    monkeypatch.setattr(predictor, "load_latest_model", lambda: (fake_model, "v-test"))

    result = predictor.predict(np.zeros((10, 10, 3), dtype=np.uint8))
    assert result.status == "low_confidence"
    assert result.gesture == "B"


def test_no_model_available_returns_model_unavailable_status(monkeypatch):
    monkeypatch.setattr(predictor, "_extract_raw_landmarks", lambda image: _fake_landmarks())
    monkeypatch.setattr(predictor, "load_latest_model", lambda: (None, None))

    result = predictor.predict(np.zeros((10, 10, 3), dtype=np.uint8))
    assert result.status == "model_unavailable"
