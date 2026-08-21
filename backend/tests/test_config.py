import numpy as np
import pytest

from app.ai.utils.frame_ops import downscale_for_ai
from app.core.config import Settings, get_secret_key
import app.core.config as config_module


def test_downscale_shrinks_larger_frame():
    frame = np.zeros((720, 1280, 3), dtype=np.uint8)
    resized = downscale_for_ai(frame)
    assert resized.shape[1] <= config_module.settings.AI_PROCESSING_WIDTH
    assert resized.shape[0] <= config_module.settings.AI_PROCESSING_HEIGHT


def test_downscale_does_not_upscale_smaller_frame():
    frame = np.zeros((240, 320, 3), dtype=np.uint8)
    resized = downscale_for_ai(frame)
    assert resized.shape == frame.shape


def test_production_refuses_dev_default_secret_key(monkeypatch):
    monkeypatch.setattr(config_module.settings, "APP_ENV", "production")
    monkeypatch.setattr(config_module.settings, "SECRET_KEY", "dev-secret-change-me")
    with pytest.raises(RuntimeError):
        get_secret_key()


def test_production_accepts_a_real_secret_key(monkeypatch):
    monkeypatch.setattr(config_module.settings, "APP_ENV", "production")
    monkeypatch.setattr(config_module.settings, "SECRET_KEY", "a-real-generated-secret")
    assert get_secret_key() == "a-real-generated-secret"


def test_development_allows_dev_default_secret_key(monkeypatch):
    monkeypatch.setattr(config_module.settings, "APP_ENV", "development")
    monkeypatch.setattr(config_module.settings, "SECRET_KEY", "dev-secret-change-me")
    assert get_secret_key() == "dev-secret-change-me"
