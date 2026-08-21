"""
reference_profiles.py
------------------------
Sprint 5 / Phase 7 & 30: loads the versioned reference-profile JSON
artifact (built offline by scripts/build_reference_profiles.py) ONCE
and caches it in memory - never re-read from disk per frame or per
request (Phase 30's explicit performance requirement).
"""

import json
import logging
from pathlib import Path

logger = logging.getLogger(__name__)

_PROFILES_DIR = Path(__file__).resolve().parents[4] / "models" / "reference_profiles"

_cached_data: dict | None = None


def _default_version() -> str:
    """Highest-numbered reference_profiles_v*.json in the directory, mirroring
    model_loader.py's "auto-pick highest version" convention for the model itself."""
    if not _PROFILES_DIR.is_dir():
        return "v1"
    candidates = sorted(_PROFILES_DIR.glob("reference_profiles_v*.json"))
    if not candidates:
        return "v1"
    return candidates[-1].stem.replace("reference_profiles_", "")


def load_reference_profiles(version: str | None = None, force_reload: bool = False) -> dict:
    """
    Returns the full loaded profile document:
    {profile_version, generated_at, dataset_source, state_thresholds,
     supported_labels, profiles: {label: {...}}}
    or an empty safe fallback (no profiles, default thresholds) if the
    file is missing - the assessment engine degrades to
    confidence/stability-only scoring rather than crashing (see
    assessment_engine.py).
    """
    global _cached_data
    if _cached_data is not None and not force_reload:
        return _cached_data

    version = version or _default_version()
    path = _PROFILES_DIR / f"reference_profiles_{version}.json"
    if not path.exists():
        logger.warning("Reference profiles file not found at %s - gesture quality scoring will be degraded "
                        "(confidence/stability only). Run scripts/build_reference_profiles.py.", path)
        _cached_data = {
            "profile_version": None, "state_thresholds": None, "supported_labels": [], "profiles": {},
        }
        return _cached_data

    with open(path, "r", encoding="utf-8") as f:
        _cached_data = json.load(f)
    logger.info("Reference profiles loaded: version=%s, %d classes, dataset=%s",
                _cached_data.get("profile_version"), len(_cached_data.get("profiles", {})),
                _cached_data.get("dataset_source"))
    return _cached_data


def get_profile(sign: str) -> dict | None:
    data = load_reference_profiles()
    return data.get("profiles", {}).get(sign)


def get_state_thresholds() -> dict | None:
    return load_reference_profiles().get("state_thresholds")


def get_profile_version() -> str | None:
    return load_reference_profiles().get("profile_version")


def reset_cache() -> None:
    """Test/dev hook - forces the next call to re-read from disk."""
    global _cached_data
    _cached_data = None
