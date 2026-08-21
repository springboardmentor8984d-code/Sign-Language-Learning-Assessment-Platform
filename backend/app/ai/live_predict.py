"""
live_predict.py
------------------
Live webcam gesture recognition demo.

Wires together the two pieces that already existed separately:
  - camera.py       (opens the webcam, reads frames)
  - predictor.py     (predict(image) -> PredictionResult, the trained model)

Opens the webcam, runs the trained model on frames continuously, and
overlays the live gesture + confidence on screen - this is the actual
"show it to the camera and it tells you live" experience.

Controls:
    Q -> quit

Run from the project root:
    python backend/app/ai/live_predict.py
"""

import sys
import time
from pathlib import Path

import cv2

sys.path.append(str(Path(__file__).resolve().parent.parent))  # adds backend/app to sys.path

from ai.hand_tracking.camera import Camera
from ai.ml.inference.predictor import predict

# Don't run the (relatively slow) model on every single frame - that
# would tank the FPS for no real benefit, since a hand shape doesn't
# change meaningfully every 33ms. Predicting every few frames keeps
# the display smooth while still feeling "live".
PREDICT_EVERY_N_FRAMES = 5


def draw_result(frame, result, no_model_warned: list[bool]):
    if result is None:
        cv2.putText(frame, "Show a hand to the camera...", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 255), 2)
        return

    if result.status == "model_unavailable":
        if not no_model_warned[0]:
            print("No trained model found at models/checkpoints/model_v*.joblib - "
                  "train one first (see backend/app/ai/ml/training/).")
            no_model_warned[0] = True
        cv2.putText(frame, "No trained model found", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        return

    if result.status == "no_hand":
        cv2.putText(frame, "No hand detected", (10, 30),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 255), 2)
        return

    color = (0, 255, 0) if result.status == "ok" else (0, 165, 255)  # green if confident, orange if not
    label = f"{result.gesture}  ({result.confidence * 100:.0f}%)"
    cv2.putText(frame, label, (10, 40), cv2.FONT_HERSHEY_SIMPLEX, 1.2, color, 3)
    if result.status == "low_confidence":
        cv2.putText(frame, "Low confidence - try adjusting hand position", (10, 75),
                    cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 165, 255), 2)


def main():
    camera = Camera()
    if not camera.is_opened():
        print("Exiting: webcam could not be initialized.")
        return

    print("Live prediction running. Press 'Q' to quit.")
    print(f"Running the model every {PREDICT_EVERY_N_FRAMES} frames for smoother FPS.")

    frame_count = 0
    latest_result = None
    no_model_warned = [False]

    while True:
        frame = camera.get_frame()
        if frame is None:
            print("Warning: failed to read a frame. Stopping.")
            break

        frame = cv2.flip(frame, 1)  # mirror view

        if frame_count % PREDICT_EVERY_N_FRAMES == 0:
            latest_result = predict(frame)

        draw_result(frame, latest_result, no_model_warned)
        cv2.imshow("Live Sign Recognition - Q:quit", frame)

        frame_count += 1
        if cv2.waitKey(1) & 0xFF == ord("q"):
            print("Q pressed. Closing.")
            break

    camera.release()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
