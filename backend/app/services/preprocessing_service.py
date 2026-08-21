"""
preprocessing_service.py
--------------------------
Task 4: Reusable Preprocessing Service.

Orchestrates the scripts/ pipeline (extract_landmarks -> dataset_builder
-> validator) from the backend. Responsibilities: start preprocessing,
generate the CSV, generate the validation report.

Design note: this service imports from the top-level scripts/ folder,
which is where the mentor asked extract_landmarks.py / dataset_builder.py
/ validator.py to live. Those modules use MediaPipe directly, so this
service transitively depends on MediaPipe too - unlike gesture_service.py,
which must NEVER touch cv2/mediapipe because it sits on the live
/predict request path. Preprocessing is a separate, offline/batch
concern (building training data from the dataset), not a live-prediction
path, so this dependency is intentional and scoped to this one service.

Efficiency: dataset_builder.build_dataset() runs the MediaPipe pass
exactly ONCE and returns the raw per-image records. Those same records
are reused for validator.build_report() instead of re-scanning the
whole dataset a second time.
"""

import sys
from pathlib import Path

# scripts/ lives at the project root, three levels up from this file
# (backend/app/services/ -> backend/app/ -> backend/ -> project root).
_SCRIPTS_DIR = Path(__file__).resolve().parents[3] / "scripts"
if str(_SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPTS_DIR))

from dataset_utils import find_datasets_dir  # noqa: E402
from dataset_builder import build_dataset  # noqa: E402
from validator import build_report  # noqa: E402

_PROJECT_ROOT = Path(__file__).resolve().parents[3]


class PreprocessingService:
    def __init__(self, datasets_dir: Path | None = None, reports_dir: Path | None = None):
        self.datasets_dir = datasets_dir or find_datasets_dir(_PROJECT_ROOT)
        self.reports_dir = reports_dir or (_PROJECT_ROOT / "reports")
        self.reports_dir.mkdir(parents=True, exist_ok=True)

    def run(self, limit: int | None = None) -> dict:
        csv_path = self.reports_dir / "landmarks.csv"
        report_path = self.reports_dir / "dataset_report.json"

        records, written = build_dataset(self.datasets_dir, csv_path, limit=limit)
        report = build_report(records)

        import json
        with open(report_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2)

        return {
            "images_processed": report["total_images_processed"],
            "successful": report["successful_detections"],
            "failed": report["no_hand_detected"] + report["corrupted_or_unreadable"],
            "csv_file": str(csv_path),
        }
