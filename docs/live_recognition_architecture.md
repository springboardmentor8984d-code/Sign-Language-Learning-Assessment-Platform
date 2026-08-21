# Live Recognition Architecture (Design)

## Current System (Static, Frame-by-Frame)

```
Frame -> MediaPipe -> Random Forest -> Prediction
```

This works for isolated alphabet gestures (a single static hand shape = a single prediction),
which is exactly what `predictor.py` implements today. It does not work for gestures or words
whose meaning depends on **movement across multiple frames** (most real ASL words/phrases).

## Target System (Continuous, Sequence-Aware)

```
Webcam Stream
      |
      v
Frame Capture
      |
      v
MediaPipe
      |
      v
Landmark Extraction
      |
      v
Temporal Buffer
      |
      v
Sequence Generator
      |
      v
Sequence Model (Future: LSTM / GRU / Transformer)
      |
      v
Gesture / Word Prediction
      |
      v
Sentence Formation
```

## Component Breakdown

### Frame Capture
- **Responsibility**: Pull one frame at a time from the webcam at a steady rate.
- **Input**: Camera device handle (already implemented: `ai/hand_tracking/camera.py`).
- **Output**: A single BGR image (numpy array).
- **Why needed**: Every downstream stage operates on individual frames; this is the source.

### MediaPipe (Landmark Extraction)
- **Responsibility**: Detect the hand in a frame and produce 21 landmarks.
- **Input**: One BGR frame.
- **Output**: 21 (x, y, z) landmarks, or "no hand detected."
- **Why needed**: Converts pixels into structured numeric data the rest of the pipeline can use.
  Already implemented in `ai/hand_tracking/hand_tracker.py` and reused inside `predictor.py`.

### Temporal Buffer
- **Responsibility**: Stores the last **N** frames' worth of landmark vectors (e.g. N=20-30),
  so motion over time can be analyzed instead of only a single instant.
- **Input**: One 63-value landmark vector per frame, arriving continuously.
- **Output**: A rolling window of the last N vectors.
- **Why needed**: A single frame cannot capture motion (e.g. the difference between the letter
  "J" - which involves a swooping motion - and a static letter). The buffer is what makes
  "temporal" recognition possible at all.

### Sequence Generator
- **Responsibility**: Converts the buffer's individual landmark vectors into one sequence
  object shaped correctly for a temporal model.
- **Input**: N individual 63-value vectors from the Temporal Buffer.
- **Output**: A single `(N, 63)` sequence tensor (conceptually: N frames stacked as rows, 63
  features as columns).
- **Why needed**: Sequence models (LSTM/GRU/Transformer) expect one structured sequence input,
  not N separate calls - this stage does that reshaping/bookkeeping.

### Sequence Model (Future: LSTM / GRU / Transformer)
- **Responsibility**: Learn how a gesture's landmarks evolve over the N-frame window, instead
  of treating every frame as independent (which is what Random Forest does today).
- **Input**: The `(N, 63)` sequence tensor.
- **Output**: A predicted gesture/word label (+ confidence), same shape of output as today's
  classifier, so downstream code does not need to change.
- **Why needed**: This is what actually adds motion-awareness. Today's Random Forest has no
  concept of "before" and "after" - it only ever sees one frame at a time.

### Gesture / Word Prediction
- **Responsibility**: Same role `predictor.py` plays today (confidence thresholding, structured
  `PredictionResult` output) - just fed by a sequence model instead of a single-frame classifier.
- **Input**: Sequence model's raw output.
- **Output**: `PredictionResult` (status, gesture, confidence, model_version, inference_time_ms).

### Sentence Formation
- **Responsibility**: Accumulates a sequence of predicted words/gestures into a sentence,
  handling repeated/duplicate predictions from consecutive overlapping windows (e.g. debouncing
  so "HELLO HELLO HELLO" from 3 overlapping windows becomes one "HELLO").
- **Input**: A stream of individual word/gesture predictions over time.
- **Output**: A running sentence string, updated as new words are recognized.
- **Why needed**: The end goal is not "recognize one gesture" but "read a sentence being
  signed" - this stage is what turns isolated predictions into that.

## What Changes vs. What Stays the Same

| Stays the same | Changes |
|---|---|
| Camera capture (`camera.py`) | A classifier -> a sequence model |
| MediaPipe hand detection (`hand_tracker.py`) | Single-frame features -> `(N, 63)` sequence features |
| `PredictionResult` structure | New: Temporal Buffer + Sequence Generator + Sentence Formation stages |
| The idea of a confidence threshold | Model file format (`.joblib` classifier -> a saved neural net) |

The classifier changes; the surrounding infrastructure (capture, detection, result structure,
API layer) is designed to stay reusable, which is the entire point of doing this design pass
before writing any LSTM code.
