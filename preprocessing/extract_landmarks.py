"""
extract_landmarks.py

For every REAL video in the WLASL manifests (train/val/test), crops to
the signer's bounding box (from WLASL_v0.3.json metadata), samples
frames, runs MediaPipe Tasks (PoseLandmarker + HandLandmarker) on each
sampled frame, and saves a fixed-length landmark sequence as .npy.

This is the lightweight "landmark sequence" approach (vs. raw CNN frame
features) chosen specifically because this machine is CPU-only.

Per-frame feature vector = pose(33*3) + left_hand(21*3) + right_hand(21*3)
                          = 99 + 63 + 63 = 225 dims
Sequences are resampled to a fixed length so they can be batched for an
LSTM later.

Usage:
    python preprocessing\\extract_landmarks.py
"""

import csv
import json
import urllib.request
from pathlib import Path

import cv2
import numpy as np
import mediapipe as mp
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

# ---- PATHS ---------------------------------------------------------------
PROJECT_ROOT = Path(r"C:\Users\Hi\Desktop\SignLanguagePlatform2")
PROCESSED_DIR = PROJECT_ROOT / "processed" / "wlasl"
LANDMARKS_DIR = PROCESSED_DIR / "landmarks"
MODELS_CACHE_DIR = PROJECT_ROOT / "models" / "mediapipe"
# ---------------------------------------------------------------------------

SEQUENCE_LENGTH = 30      # every video's landmark sequence is resampled to this many frames
MAX_SAMPLED_FRAMES = 60   # cap how many raw frames we actually run MediaPipe on per video
BBOX_PADDING_RATIO = 0.15

HAND_MODEL_URL = "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task"
POSE_MODEL_URL = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_lite/float16/1/pose_landmarker_lite.task"


def ensure_model(url: str, dest: Path):
    if dest.exists():
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    print(f"Downloading {dest.name} ...")
    urllib.request.urlretrieve(url, str(dest))
    print(f"  saved to {dest}")


def build_landmarkers():
    hand_model_path = MODELS_CACHE_DIR / "hand_landmarker.task"
    pose_model_path = MODELS_CACHE_DIR / "pose_landmarker_lite.task"
    ensure_model(HAND_MODEL_URL, hand_model_path)
    ensure_model(POSE_MODEL_URL, pose_model_path)

    hand_landmarker = mp_vision.HandLandmarker.create_from_options(
        mp_vision.HandLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(hand_model_path)),
            running_mode=mp_vision.RunningMode.VIDEO,
            num_hands=2,
        )
    )
    pose_landmarker = mp_vision.PoseLandmarker.create_from_options(
        mp_vision.PoseLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(pose_model_path)),
            running_mode=mp_vision.RunningMode.VIDEO,
        )
    )
    return hand_landmarker, pose_landmarker


def crop_to_bbox(frame, bbox, pad_ratio=BBOX_PADDING_RATIO):
    if not bbox:
        return frame
    h, w = frame.shape[:2]
    x1, y1, x2, y2 = bbox
    bw, bh = x2 - x1, y2 - y1
    padx, pady = bw * pad_ratio, bh * pad_ratio
    x1 = max(0, int(x1 - padx))
    y1 = max(0, int(y1 - pady))
    x2 = min(w, int(x2 + padx))
    y2 = min(h, int(y2 + pady))
    if x2 <= x1 or y2 <= y1:
        return frame
    return frame[y1:y2, x1:x2]


def extract_frame_features(frame_rgb, timestamp_ms, hand_landmarker, pose_landmarker):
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
            label = handedness[0].category_name  # "Left" or "Right"
            vec = np.array([[p.x, p.y, p.z] for p in lm], dtype=np.float32).flatten()
            if label == "Left":
                left_vec = vec
            elif label == "Right":
                right_vec = vec

    return np.concatenate([pose_vec, left_vec, right_vec])  # shape (225,)


def resample_sequence(seq: np.ndarray, target_len: int) -> np.ndarray:
    n = seq.shape[0]
    if n == 0:
        return np.zeros((target_len, 225), dtype=np.float32)
    if n == target_len:
        return seq
    indices = np.linspace(0, n - 1, target_len).round().astype(int)
    return seq[indices]


def normalize_sequence_body_relative(seq: np.ndarray):
    """
    Re-centers every landmark on the signer's shoulder midpoint and scales
    by shoulder width, using a SINGLE reference computed from the frames
    where pose was actually detected in this video. This makes the
    sequence invariant to camera distance/framing/position - two videos
    of the same real sign shot at different distances/positions should
    now look numerically similar, instead of the model having to waste
    its (very limited) capacity learning to ignore camera framing.

    Frames/points that were never detected (exact zero vectors) are left
    as zero - they still mean "not detected", not "at the origin".

    Returns (normalized_seq, status) where status is "ok" or a reason
    string if normalization couldn't be applied (falls back to raw seq).
    """
    n = seq.shape[0]
    pose = seq[:, :99].reshape(n, 33, 3).copy()
    left = seq[:, 99:162].reshape(n, 21, 3).copy()
    right = seq[:, 162:225].reshape(n, 21, 3).copy()

    pose_valid = np.any(pose != 0, axis=(1, 2))
    if not pose_valid.any():
        return seq, "no_pose_detected_in_any_frame"

    left_shoulder = pose[:, 11, :2]
    right_shoulder = pose[:, 12, :2]
    centers = (left_shoulder + right_shoulder) / 2
    widths = np.linalg.norm(left_shoulder - right_shoulder, axis=1)

    avg_center = centers[pose_valid].mean(axis=0)
    avg_width = float(widths[pose_valid].mean())

    if avg_width < 1e-4:
        return seq, "degenerate_shoulder_width"

    left_valid = np.any(left != 0, axis=(1, 2))
    right_valid = np.any(right != 0, axis=(1, 2))

    for points, valid_mask in [(pose, pose_valid), (left, left_valid), (right, right_valid)]:
        if valid_mask.any():
            points[valid_mask, :, :2] = (points[valid_mask, :, :2] - avg_center) / avg_width
            points[valid_mask, :, 2] = points[valid_mask, :, 2] / avg_width

    normalized = np.concatenate(
        [pose.reshape(n, 99), left.reshape(n, 63), right.reshape(n, 63)], axis=1
    ).astype(np.float32)
    return normalized, "ok"


def process_video(video_path: Path, bbox, frame_start, frame_end, global_ts,
                   hand_landmarker, pose_landmarker):
    cap = cv2.VideoCapture(str(video_path))
    if not cap.isOpened():
        return None, global_ts, "could_not_open"

    total_frames = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    start = max(0, (frame_start or 1) - 1)
    end = total_frames if (frame_end is None or frame_end == -1) else min(frame_end, total_frames)
    if end <= start:
        end = total_frames

    frame_indices = np.linspace(start, max(start, end - 1), min(MAX_SAMPLED_FRAMES, max(1, end - start)))
    frame_indices = sorted(set(int(i) for i in frame_indices))

    features = []
    for idx in frame_indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, idx)
        ok, frame = cap.read()
        if not ok:
            continue
        frame = crop_to_bbox(frame, bbox)
        frame_rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

        global_ts += 33  # simulate ~30fps monotonically increasing timestamp
        feat = extract_frame_features(frame_rgb, global_ts, hand_landmarker, pose_landmarker)
        features.append(feat)

    cap.release()

    if not features:
        return None, global_ts, "no_frames_read", "n/a"

    seq = np.stack(features)
    seq, norm_status = normalize_sequence_body_relative(seq)
    seq = resample_sequence(seq, SEQUENCE_LENGTH)
    return seq, global_ts, "ok", norm_status


def main():
    hand_landmarker, pose_landmarker = build_landmarkers()
    global_ts = 0

    manifests = {
        "train": PROCESSED_DIR / "train_manifest.csv",
        "val": PROCESSED_DIR / "val_manifest.csv",
        "test": PROCESSED_DIR / "test_manifest.csv",
    }

    final_rows = []
    failures = []
    norm_fallbacks = []

    for split, manifest_path in manifests.items():
        if not manifest_path.exists():
            print(f"!! {manifest_path} not found, skipping split '{split}'")
            continue

        out_dir = LANDMARKS_DIR / split
        out_dir.mkdir(parents=True, exist_ok=True)

        with open(manifest_path, "r", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))

        print(f"\n=== {split}: {len(rows)} videos ===")
        for i, row in enumerate(rows, 1):
            video_path = Path(row["video_path"])
            bbox = json.loads(row["bbox"]) if row.get("bbox") else None
            frame_start = int(row["frame_start"]) if row.get("frame_start") not in (None, "") else 1
            frame_end_raw = row.get("frame_end")
            frame_end = int(frame_end_raw) if frame_end_raw not in (None, "") else -1

            seq, global_ts, status, norm_status = process_video(
                video_path, bbox, frame_start, frame_end, global_ts,
                hand_landmarker, pose_landmarker
            )

            if status != "ok":
                failures.append({"video_id": row["video_id"], "gloss": row["gloss"],
                                  "split": split, "reason": status})
                print(f"  [{i}/{len(rows)}] {row['video_id']} ({row['gloss']}) FAILED: {status}")
                continue

            if norm_status != "ok":
                norm_fallbacks.append({"video_id": row["video_id"], "gloss": row["gloss"],
                                        "split": split, "reason": norm_status})

            out_path = out_dir / f"{row['video_id']}.npy"
            np.save(out_path, seq)
            final_rows.append({
                "video_id": row["video_id"],
                "gloss": row["gloss"],
                "split": split,
                "landmark_path": str(out_path),
            })

            if i % 10 == 0 or i == len(rows):
                print(f"  [{i}/{len(rows)}] processed")

    hand_landmarker.close()
    pose_landmarker.close()

    manifest_out = PROCESSED_DIR / "landmarks_manifest.csv"
    with open(manifest_out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["video_id", "gloss", "split", "landmark_path"])
        w.writeheader()
        w.writerows(final_rows)

    failures_out = PROCESSED_DIR / "extraction_failures.json"
    with open(failures_out, "w", encoding="utf-8") as f:
        json.dump(failures, f, indent=2)

    print("\n" + "=" * 60)
    print("DONE")
    print("=" * 60)
    print(f"Successfully extracted: {len(final_rows)}")
    print(f"Failed: {len(failures)}")
    if failures:
        print("Failure reasons breakdown:")
        reasons = {}
        for f_ in failures:
            reasons[f_["reason"]] = reasons.get(f_["reason"], 0) + 1
        for reason, count in reasons.items():
            print(f"  {reason}: {count}")
    print(f"\nBody-relative normalization applied: {len(final_rows) - len(norm_fallbacks)}/{len(final_rows)}")
    if norm_fallbacks:
        print(f"Fell back to raw (unnormalized) coordinates for {len(norm_fallbacks)} videos "
              f"(pose not detected well enough):")
        for nf in norm_fallbacks:
            print(f"  {nf['video_id']} ({nf['gloss']}, {nf['split']}): {nf['reason']}")
    print(f"\nWritten: {manifest_out}")
    print(f"Written: {failures_out}")


if __name__ == "__main__":
    main()
