# Experiment 001 - Notes

## Setup
- Model: RandomForestClassifier (n_estimators=100)
- Dataset: **synthetic smoke-test data** (5 classes, ~280 samples) - used only to verify the
  experiment-tracking pipeline itself works end to end. Not a real result.
- Feature version: raw 63-value landmark vectors (unnormalized)

## Result
See `results.json` for the recorded metrics (accuracy/precision/recall/F1/training time).

## Observations
- The full pipeline (config -> train -> evaluate -> results.json) runs correctly and reproducibly.
- Accuracy came out at 100% on this run, which is expected and NOT meaningful - the synthetic
  data used here was generated with clearly separated per-class clusters specifically to make
  training trivially easy, purely to validate the code path.

## Next Steps
- [ ] Replace `reports/train.csv` / `reports/test.csv` with the real, normalized ASL landmark
      data (run `POST /preprocess` -> `normalize_landmarks.py` -> `split_dataset.py` on the
      real dataset first).
- [ ] Re-run `run_experiment.py` and record the real metrics here.
- [ ] Create `experiment_002/` (and beyond) to compare other models/hyperparameters using the
      same tracked-experiment pattern, per `compare_classifiers.py` and `hyperparameter_study.py`.
