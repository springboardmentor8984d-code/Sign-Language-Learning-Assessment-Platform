"""
backend/app/ml/wlasl_inference.py

Takes an uploaded video (webcam recording of a word sign), runs the
SAME pipeline used to build the training data:
  MediaPipe pose + two-hand landmarks per sampled frame
  -> body-relative normalization (shoulder center/width)
  -> resample to fixed sequence length
  -> real trained LSTM
and returns a real prediction. No shortcuts, no mocked output.

The MediaPipe landmarker models are loaded ONCE (singleton) and reused
across requests, same principle as the ASL model singleton.
"""

import tempfile
import urllib.request
from pathlib import Path

import cv2
import numpy as np
import torch
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

from app.ml.wlasl_model import get_wlasl_model

MODELS_CACHE_DIR = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2\models\mediapipe")
HAND_MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
POSE_MODEL_URL = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task"

MAX_SAMPLED_FRAMES = 60

_hand_landmarker = None
_pose_landmarker = None
_global_ts = 0  # monotonically increasing across the whole server process


def _ensure_model(url: str, dest: Path):
    if dest.exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    urllib.request.urlretrieve(url, str(dest))


def _get_landmarkers():
    global _hand_landmarker, _pose_landmarker
    if _hand_landmarker is None or _pose_landmarker is None:
        hand_path = MODELS_CACHE_DIR / "hand_landmarker.task"
        pose_path = MODELS_CACHE_DIR / "pose_landmarker_lite.task"
        _ensure_model(HAND_MODEL_URL, hand_path)
        _ensure_model(POSE_MODEL_URL, pose_path)

        _hand_landmarker = mp_vision.HandLandmarker.create_from_options(
            mp_vision.HandLandmarkerOptions(
                base_options=mp_python.BaseOptions(model_asset_path=str(hand_path)),
                running_mode=mp_vision.RunningMode.VIDEO,
                num_hands=2,
            )
        )
        _pose_landmarker = mp_vision.PoseLandmarker.create_from_options(
            mp_vision.PoseLandmarkerOptions(
                base_options=mp_python.BaseOptions(model_asset_path=str(pose_path)),
                running_mode=mp_vision.RunningMode.VIDEO,
            )
        )
        print("[WLASL] MediaPipe pose + hand landmarkers loaded.")
    return _hand_landmarker, _pose_landmarker


def _extract_frame_features(frame_rgb, timestamp_ms, hand_landmarker, pose_landmarker):
    mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=frame_rgb)
    pose_result = pose_landmarker.detect_for_video(mp_image, timestamp_ms)
    hand_result = hand_landmarker.detect_for_video(mp_image, timestamp_ms)

    pose_vec = np.zeros(33 * 3, dtype=np.float32)
    if pose_result.pose_landmarks:
        lm = pose_result.pose_landmarks[0]
        pose_vec = np.array([[p.x, p.y, p.z] for p in lm], dtype=np.float32).flatten()

    left_vec = np.zeros(21 * 3, dtype=np.float32)
    right_vec = np.zeros(21 * 3, dtype=np.float32)
    if hand_result.hand_landmarks:
        for lm, handedness in zip(hand_result.hand_landmarks, hand_result.handedness):
            label = handedness[0].category_name
            vec = np.array([[p.x, p.y, p.z] for p in lm], dtype=np.float32).flatten()
            if label == "Left":
                left_vec = vec
            elif label == "Right":
                right_vec = vec

    return np.concatenate([pose_vec, left_vec, right_vec])


def _normalize_body_relative(seq: np.ndarray):
    n = seq.shape[0]
    pose = seq[:, :99].reshape(n, 33, 3).copy()
    left = seq[:, 99:162].reshape(n, 21, 3).copy()
    right = seq[:, 162:225].reshape(n, 21, 3).copy()

    pose_valid = np.any(pose != 0, axis=(1, 2))
    if not pose_valid.any():
        return seq, False

    left_shoulder = pose[:, 11, :2]
    right_shoulder = pose[:, 12, :2]
    centers = (left_shoulder + right_shoulder) / 2
    widths = np.linalg.norm(left_shoulder - right_shoulder, axis=1)

    avg_center = centers[pose_valid].mean(axis=0)
    avg_width = float(widths[pose_valid].mean())
    if avg_width < 1e-4:
        return seq, False

    left_valid = np.any(left != 0, axis=(1, 2))
    right_valid = np.any(right != 0, axis=(1, 2))

    for points, valid_mask in [(pose, pose_valid), (left, left_valid), (right, right_valid)]:
        if valid_mask.any():
            points[valid_mask, :, :2] = (points[valid_mask, :, :2] - avg_center) / avg_width
            points[valid_mask, :, 2] = points[valid_mask, :, 2] / avg_width

    normalized = np.concatenate(
        [pose.reshape(n, 99), left.reshape(n, 63), right.reshape(n, 63)], axis=1
    ).astype(np.float32)
    return normalized, True


def _resample(seq: np.ndarray, target_len: int) -> np.ndarray:
    n = seq.shape[0]
    if n == 0:
        return np.zeros((target_len, 225), dtype=np.float32)
    if n == target_len:
        return seq
    indices = np.linspace(0, n - 1, target_len).round().astype(int)
    return seq[indices]


def predict_wlasl_video(video_bytes: bytes, top_k: int = 3) -> dict:
    global _global_ts

    wlasl = get_wlasl_model()
    hand_landmarker, pose_landmarker = _get_landmarkers()

    with tempfile.NamedTemporaryFile(suffix=".webm", delete=False) as tmp:
        tmp.write(video_bytes)
        tmp_path = tmp.name

    try:
        cap = cv2.VideoCapture(tmp_path)
        if not cap.isOpened():
            raise ValueError("Could not open uploaded video - unsupported format or corrupt upload.")

        total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if total_frames <= 0:
            raise ValueError("Uploaded video has no readable frames.")

        n_sample = min(MAX_SAMPLED_FRAMES, total_frames)
        frame_indices = sorted(set(int(i) for i in np.linspace(0, total_frames - 1, n_sample)))

        features = []
        for idx in frame_indices:
            cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
            ok, frame = cap.read()
            if not ok:
                continue
            frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            _global_ts += 33
            feat = _extract_frame_features(frame_rgb, _global_ts, hand_landmarker, pose_landmarker)
            features.append(feat)
        cap.release()

        if not features:
            raise ValueError("No frames could be read from the uploaded video.")

        seq = np.stack(features)
        seq, was_normalized = _normalize_body_relative(seq)
        seq = _resample(seq, wlasl.sequence_length)

        tensor = torch.from_numpy(seq).unsqueeze(0).to(wlasl.device)
        with torch.no_grad():
            outputs = wlasl.model(tensor)
            probs = torch.softmax(outputs, dim=1)[0]

        top_idx = torch.topk(probs, k=min(top_k, len(wlasl.class_names))).indices.tolist()
        top_predictions = [
            {
                "gloss": wlasl.class_names[i],
                "confidence": round(probs[i].item(), 4),
                "deployable": wlasl.class_names[i] in wlasl.deployable_classes,
            }
            for i in top_idx
        ]
        best = top_predictions[0]

        return {
            "prediction": best["gloss"],
            "confidence": best["confidence"],
            "is_deployable_class": best["deployable"],
            "top_predictions": top_predictions,
            "pose_detected": was_normalized,
            "frames_used": len(features),
        }
    finally:
        Path(tmp_path).unlink(missing_ok=True)
