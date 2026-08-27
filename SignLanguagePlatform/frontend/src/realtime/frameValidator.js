/**
 * FrameValidator (client-side mirror of
 * backend/app/services/realtime/frame_validator.py)
 *
 * Runs locally, every animation frame, with zero network round-trip so
 * the live camera loop can give instant feedback ("No hand detected")
 * without waiting on the backend. Returns the same structured FACTS
 * shape the backend returns from `POST /api/v1/realtime/validate-frame`,
 * so the same feedback-rendering code path works either way.
 *
 * This does NOT replace the backend validator -- the backend independently
 * re-derives/records validation facts when an attempt is submitted
 * (`validation_facts` sent alongside `POST /api/v1/realtime/attempt`), so
 * a client that lies about validation still can't corrupt the record of
 * what was actually detected... it just means feedback would be less
 * accurate for that one attempt. Nothing here is treated as a security
 * boundary.
 */

const HAND_CENTER_MARGIN = 0.08;

export function validateFrameLocal({
  handLandmarks, // array of 21 {x,y,z} or null
  numHandsDetected = 0,
  numPeopleDetected = 0,
  poseVisibilityScores = null, // array of 33 visibility floats, or null if pose isn't running
  upperBodyIndices = [11, 12, 23, 24],
  upperBodyVisibilityThreshold = 0.5,
}) {
  const multiplePeople = numPeopleDetected > 1;
  const personDetected = numPeopleDetected >= 1 || !!handLandmarks;

  const handDetected = !!handLandmarks && numHandsDetected >= 1;
  const handComplete = handDetected && isHandComplete(handLandmarks);
  const handCentered = handDetected && handComplete && isHandCentered(handLandmarks);

  const bodyVisible = isBodyVisible(poseVisibilityScores, upperBodyIndices, upperBodyVisibilityThreshold);

  const reason = firstFailureReason({
    multiplePeople,
    personDetected,
    handDetected,
    handComplete,
    handCentered,
    bodyVisible,
  });

  return {
    valid: reason === null,
    person_detected: personDetected,
    hand_detected: handDetected,
    hand_complete: handComplete,
    body_visible: bodyVisible,
    multiple_people: multiplePeople,
    hand_centered: handCentered,
    reason,
  };
}

function firstFailureReason({ multiplePeople, personDetected, handDetected, handComplete, handCentered, bodyVisible }) {
  if (multiplePeople) return "MULTIPLE_PEOPLE";
  if (!personDetected) return "NO_PERSON";
  if (!handDetected) return "NO_HAND";
  if (!handComplete) return "PARTIAL_HAND";
  if (!bodyVisible) return "BODY_NOT_VISIBLE";
  if (!handCentered) return "HAND_OFF_CENTER";
  return null;
}

function isHandComplete(landmarks) {
  if (!landmarks || landmarks.length !== 21) return false;
  let validPoints = 0;
  for (const p of landmarks) {
    if (Number.isFinite(p.x) && Number.isFinite(p.y) && p.x >= 0 && p.x <= 1 && p.y >= 0 && p.y <= 1) {
      validPoints += 1;
    }
  }
  return validPoints / 21 >= 1.0;
}

function isHandCentered(landmarks) {
  const xs = landmarks.map((p) => p.x);
  const ys = landmarks.map((p) => p.y);
  const cx = xs.reduce((a, b) => a + b, 0) / xs.length;
  const cy = ys.reduce((a, b) => a + b, 0) / ys.length;
  const m = HAND_CENTER_MARGIN;
  return cx >= m && cx <= 1 - m && cy >= m && cy <= 1 - m;
}

function isBodyVisible(poseVisibilityScores, indices, threshold) {
  // Pose is optional infrastructure -- if it isn't running, don't fail
  // validation on this check.
  if (!poseVisibilityScores || poseVisibilityScores.length === 0) return true;
  const scores = indices.map((i) => poseVisibilityScores[i]).filter((v) => v !== undefined);
  if (scores.length === 0) return true;
  const visibleCount = scores.filter((s) => s >= threshold).length;
  return visibleCount >= Math.max(1, Math.floor(scores.length / 2));
}

export const VALIDATION_MESSAGES = {
  MULTIPLE_PEOPLE: "Only one person should be present in the camera view.",
  NO_PERSON: "No person detected. Please step into view of the camera.",
  NO_HAND: "Please show your hand clearly inside the camera frame.",
  PARTIAL_HAND: "Please keep your full hand visible.",
  BODY_NOT_VISIBLE: "Please keep your upper body fully visible inside the camera frame.",
  HAND_OFF_CENTER: "Move your hand closer to the center of the frame.",
};
