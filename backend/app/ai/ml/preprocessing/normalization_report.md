# Landmark Normalization Report

## Objective

The original landmark coordinates extracted using MediaPipe vary depending on the hand's position within the camera frame. To make the gesture representation consistent across different samples, landmark normalization was applied.

## Normalization Strategy

This project uses **wrist-relative normalization**.

- The wrist landmark (Landmark 0) is selected as the reference point.
- The wrist coordinates (x0, y0, z0) are subtracted from every landmark coordinate.
- After normalization, the wrist is located at (0, 0, 0) for every sample.

For each landmark i:

```
x'i = xi - x0
y'i = yi - y0
z'i = zi - z0
```

where:
- (x0, y0, z0) are the wrist coordinates.
- (xi, yi, zi) are the coordinates of landmark i.
- (x'i, y'i, z'i) are the normalized coordinates.

## Output

The normalized dataset is saved as:

```
backend/app/ai/data/normalized_landmarks.csv
```

## Advantages

- Removes the effect of hand position in the camera frame.
- Preserves the relative geometry of the hand.
- Produces consistent landmark representations for machine learning.
- Improves the robustness of gesture classification.

## Result

The normalized dataset contains:
- 74,417 samples
- 63 landmark features
- 29 gesture classes

The dataset is ready for train, validation, and test splitting.