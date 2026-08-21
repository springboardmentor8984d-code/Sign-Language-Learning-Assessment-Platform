from app.ai.assessment import reference_profiles


def test_load_reference_profiles_real_file():
    reference_profiles.reset_cache()
    data = reference_profiles.load_reference_profiles()
    assert data["profile_version"] is not None
    assert len(data["profiles"]) == 24  # A-Y minus J (24 static supported letters)
    assert "J" not in data["profiles"]
    assert "Z" not in data["profiles"]


def test_get_profile_known_sign():
    reference_profiles.reset_cache()
    profile = reference_profiles.get_profile("A")
    assert profile is not None
    assert "features" in profile
    assert profile["sample_count"] > 0


def test_get_profile_unknown_sign_returns_none():
    reference_profiles.reset_cache()
    assert reference_profiles.get_profile("not-a-real-sign") is None
    assert reference_profiles.get_profile("J") is None  # dynamic sign - never has a static geometry profile


def test_get_state_thresholds_present():
    reference_profiles.reset_cache()
    thresholds = reference_profiles.get_state_thresholds()
    assert thresholds is not None
    assert thresholds["bent_max"] < thresholds["partial_max"]


def test_missing_profile_file_degrades_gracefully(tmp_path, monkeypatch):
    monkeypatch.setattr(reference_profiles, "_PROFILES_DIR", tmp_path)
    reference_profiles.reset_cache()
    data = reference_profiles.load_reference_profiles(version="v999")
    assert data["profiles"] == {}
    assert data["profile_version"] is None
    reference_profiles.reset_cache()  # restore real data for subsequent tests


def test_profiles_loaded_once_and_cached(monkeypatch):
    reference_profiles.reset_cache()
    reference_profiles.load_reference_profiles()

    call_count = {"n": 0}
    real_open = open

    def counting_open(*args, **kwargs):
        call_count["n"] += 1
        return real_open(*args, **kwargs)

    monkeypatch.setattr("builtins.open", counting_open)
    reference_profiles.load_reference_profiles()  # should hit the cache, not re-open the file
    reference_profiles.load_reference_profiles()
    assert call_count["n"] == 0
