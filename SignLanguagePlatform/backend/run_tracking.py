"""
run_tracking.py
================

Standalone webcam hand-tracking engine for the Sign Language Learning
Platform. This is NOT part of the FastAPI server -- it's a local
desktop tool you run directly to:

  * Open your webcam and track up to 2 hands in real time (MediaPipe Hands)
  * Overlay a live FPS counter and hand count ("No Hand Detected" when idle)
  * Print X, Y, Z of all 21 landmarks per hand to the console every frame
  * Draw a live Euclidean distance line between Thumb Tip (4) and Index Tip (8)
  * Press 'S' to serialize the current frame's landmarks (+ timestamp +
    hand count) into a timestamped JSON file inside ../captures/
  * Press 'Q' to gracefully close the camera and exit

Usage:
    cd backend
    python run_tracking.py
"""

from __future__ import annotations

import os
import sys

import cv2

# Allow running this script directly (python run_tracking.py) by adding
# the backend/ directory to sys.path so `import app...` resolves.
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.ai.hand_tracking.processor import HandTrackingProcessor  # noqa: E402

CAPTURES_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "captures")
CAPTURES_DIR = os.path.normpath(CAPTURES_DIR)


def main() -> None:
    os.makedirs(CAPTURES_DIR, exist_ok=True)

    print("=" * 60)
    print("Sign Language Platform :: Hand Tracking Engine")
    print("=" * 60)
    print("Controls:")
    print("  [S]  Save current landmarks to captures/ as JSON")
    print("  [Q]  Quit and release the camera")
    print("=" * 60)

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("ERROR: Could not open webcam (index 0). "
              "Check that no other application is using the camera "
              "and that you have granted camera permissions.")
        sys.exit(1)

    processor = HandTrackingProcessor(
        static_image_mode=False,
        max_num_hands=2,
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6,
    )

    window_name = "Sign Language Platform - Hand Tracking (Q=Quit, S=Save)"

    try:
        while True:
            success, frame = cap.read()
            if not success:
                print("WARNING: Failed to read frame from webcam. Retrying...")
                continue

            frame = cv2.flip(frame, 1)  # mirror for a natural "selfie" view
            annotated_frame, result = processor.process_frame(frame)

            cv2.putText(
                annotated_frame,
                "Press 'S' to Save | 'Q' to Quit",
                (10, annotated_frame.shape[0] - 15),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.55,
                (200, 200, 200),
                1,
            )

            cv2.imshow(window_name, annotated_frame)

            key = cv2.waitKey(1) & 0xFF
            if key == ord("q") or key == ord("Q"):
                print("\n[Q] pressed - closing camera gracefully...")
                break
            elif key == ord("s") or key == ord("S"):
                if result.hand_count == 0:
                    print("[S] pressed but no hand detected - nothing saved.")
                else:
                    filepath = processor.save_capture(result, CAPTURES_DIR)
                    print(f"[S] Saved capture -> {filepath}")

    finally:
        cap.release()
        cv2.destroyAllWindows()
        processor.close()
        print("Camera released. Goodbye!")


if __name__ == "__main__":
    main()
