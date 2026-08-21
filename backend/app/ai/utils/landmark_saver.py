import json
from datetime import datetime
from pathlib import Path


def _next_capture_path(captures_dir: Path) -> Path:
    captures_dir.mkdir(parents=True, exist_ok=True)
    existing = sorted(captures_dir.glob("capture_*.json"))
    next_index = 1
    if existing:
        try:
            next_index = int(existing[-1].stem.split("_")[-1]) + 1
        except ValueError:
            next_index = len(existing) + 1
    return captures_dir / f"capture_{next_index:03d}.json"


def save_landmarks(hands_data, captures_dir: str = "captures") -> Path:
    save_path = _next_capture_path(Path(captures_dir))
    payload = {"timestamp": datetime.now().isoformat(timespec="seconds"), "hands": hands_data}
    with open(save_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2)
    print(f"Saved landmark capture -> {save_path}")
    return save_path
