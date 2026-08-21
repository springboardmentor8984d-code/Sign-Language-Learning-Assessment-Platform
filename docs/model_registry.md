# Model Registry

## Active model (what the live app actually loads)

| Field | Value |
|---|---|
| File | `models/checkpoints/model_v1.joblib` |
| Version string | `v1` (auto-selected — `model_loader.py` picks the highest-numbered `model_v*.joblib` unless `MODEL_VERSION` is pinned in config) |
| Algorithm | `sklearn.ensemble.RandomForestClassifier` |
| Feature count | 63 (21 hand landmarks x 3 coordinates each, wrist-relative + hand-size normalized via `normalize_row()`) |
| Expected preprocessing | Raw MediaPipe landmarks -> `app/ai/ml/preprocessing/normalization.py::normalize_row()`. This is the **same function** used at training time and inference time (imported by both), so they cannot silently drift apart. |
| Classes (24) | A, B, C, D, E, F, G, H, I, K, L, M, N, O, P, Q, R, S, T, U, V, W, X, Y |
| Training artifact source | Trained on 2,390 successfully-extracted landmark samples from the ASL Alphabet dataset (`reports/dataset_report.json`: 2,427 images processed, 37 failed hand detection, 98.48% success rate). Split: 1,673 train / 358 validation / 359 test (`reports/training_report.json`). |

## Evaluation — is it real or synthetic?

**Real**, and measured for the first time this sprint (it had not been
run before — `training_report.json` only recorded dataset composition,
not the model's own accuracy). Evaluated against `reports/test.csv`,
the real held-out split — not training data, not synthetic data:

| Metric | Value |
|---|---|
| Test samples | 359 |
| Accuracy | 99.72% |
| Precision (macro) | 99.74% |
| Recall (macro) | 99.70% |
| F1 (macro) | 99.71% |

Full result saved to `reports/model_v1_evaluation.json`. Reproduce it
yourself with:

```bash
cd backend
../../venv/bin/python -c "
import joblib, pandas as pd
from sklearn.metrics import accuracy_score
model = joblib.load('../models/checkpoints/model_v1.joblib')
test_df = pd.read_csv('../reports/test.csv')
feature_cols = [c for c in test_df.columns if c != 'label']
preds = model.predict(test_df[feature_cols])
print(accuracy_score(test_df['label'], preds))
"
```

### Do not confuse this with `experiments/experiment_001/`

That experiment folder is a **separate, clearly self-labeled synthetic
smoke test** (its own `notes.md` says so explicitly) — 5 classes,
~280 fabricated samples with deliberately well-separated clusters,
used only to prove the experiment-tracking pipeline (`run_experiment.py`
-> `results.json`) works end-to-end. Its 100% accuracy is expected and
meaningless as a real-world number. It has nothing to do with
`model_v1.joblib` and was never presented as evidence for it anywhere
in this repo — flagging it here only so the two don't get conflated in
a report or a viva.

## Known limitations

1. **Static frame classification only.** The model sees one frame's
   hand landmarks at a time — it has no memory across frames. This is
   exactly why "J" and "Z" are absent from its 24 classes: those two
   ASL letters require motion (a traced path), which a per-frame
   classifier structurally cannot represent. A sequence model
   (LSTM/GRU/Transformer) over the `landmark_buffer` that already
   exists (but is currently unread) in `realtime_pipeline.py` would be
   the path to dynamic/word-level sign recognition — out of scope for
   this sprint.
2. **Single dataset, single domain.** Trained only on the ASL Alphabet
   dataset — no WLASL (word-level) or RWTH-PHOENIX (continuous
   sign/translation) data has been integrated, despite both being
   named in the original SRS's "Recommended Datasets" section.
3. **99.72% test accuracy is a lab-condition number.** The dataset is
   a controlled, single-hand, alphabet-only image set. It does not
   tell you how the model performs with varied lighting, skin tones,
   backgrounds, camera angles, or partial occlusion in an actual
   learner's webcam — the real-time pipeline's `frame_validators.py`
   checks (framing, single person, hand visibility) exist precisely to
   filter out the conditions the model wasn't trained to handle
   gracefully, rather than to guarantee accuracy under all conditions.
4. **`min_detection_confidence=0.5`** on the MediaPipe Hands detector
   (in both `predictor.py` and `frame_validators.py`) is an
   out-of-the-box default, not tuned for this specific use case.

## Model lifecycle (how a new version gets deployed)

1. Run preprocessing (`POST /preprocess` or the offline scripts) to regenerate `reports/normalized_landmarks.csv`, `train.csv`, `validation.csv`, `test.csv`.
2. Train and save as `models/checkpoints/model_v{N}.joblib` (next integer version).
3. Evaluate against the real `test.csv` (see the reproduce-it-yourself snippet above) and record the result — do not deploy on the strength of training-set performance alone.
4. `model_loader.py` auto-picks the highest-numbered checkpoint unless `MODEL_VERSION` is pinned in `.env` (e.g. `MODEL_VERSION=v1` to hold back a specific version while a new one is being evaluated).
5. The model is loaded once at process startup (and cached — `load_latest_model()` never reloads from disk on a normal request) and its version is logged (`"Model loaded: model_v1.joblib (version=v1)"`) and exposed on `GET /ready`.
