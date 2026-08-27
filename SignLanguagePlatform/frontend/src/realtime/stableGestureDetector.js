/**
 * StableGestureDetector (client-side mirror of
 * backend/app/services/realtime/stable_gesture_detector.py)
 *
 * Same state machine, same semantics:
 *   IDLE -> COLLECTING -> STABLE -> ACCEPTED -> COOLDOWN -> (IDLE/COLLECTING)
 *
 * Runs client-side against the stream of per-throttled-frame predictions
 * from `/api/v1/predict` so the UI can show live COLLECTING/STABLE state
 * without a round trip per frame. When a gesture is ACCEPTED, the caller
 * (PracticeScreen) submits the result to
 * `POST /api/v1/realtime/attempt`, where the backend independently
 * persists + scores it (this class's job ends at "an event happened").
 */

export const GestureState = Object.freeze({
  IDLE: "IDLE",
  COLLECTING: "COLLECTING",
  STABLE: "STABLE",
  ACCEPTED: "ACCEPTED",
  COOLDOWN: "COOLDOWN",
});

export class StableGestureDetector {
  constructor({
    stableFrameThreshold = 5,
    cooldownReleaseFrames = 3,
    minConfidence = 0.55,
    clock = () => performance.now() / 1000,
  } = {}) {
    if (stableFrameThreshold < 1) throw new Error("stableFrameThreshold must be >= 1");
    this.stableFrameThreshold = stableFrameThreshold;
    this.cooldownReleaseFrames = cooldownReleaseFrames;
    this.minConfidence = minConfidence;
    this._clock = clock;
    this.reset();
  }

  reset() {
    this.state = GestureState.IDLE;
    this._currentLabel = null;
    this._agreementCount = 0;
    this._confidenceSamples = [];
    this._unstableFrameCount = 0;
    this._invalidFrameCount = 0;
    this._collectionStartedAt = null;
    this._cooldownReleaseCount = 0;
    this._lastAcceptedLabel = null;
  }

  /** Push one (throttled) frame's prediction. Returns an event object. */
  push(label, confidence = 0, frameValid = true) {
    const now = this._clock();

    if (!frameValid || label === null || label === undefined) {
      this._invalidFrameCount += 1;
      if (this.state === GestureState.COOLDOWN) {
        this._cooldownReleaseCount += 1;
        if (this._cooldownReleaseCount >= this.cooldownReleaseFrames) this._enterIdle();
      } else if (this.state === GestureState.COLLECTING && this._currentLabel === null) {
        this.state = GestureState.IDLE;
      }
      return this._event(false);
    }

    if (this.state === GestureState.COOLDOWN) {
      if (label === this._lastAcceptedLabel) {
        this._cooldownReleaseCount = 0;
        return this._event(false);
      }
      this._cooldownReleaseCount += 1;
      if (this._cooldownReleaseCount < this.cooldownReleaseFrames) {
        return this._event(false);
      }
      this._enterIdle();
    }

    if (confidence < this.minConfidence) {
      this._unstableFrameCount += 1;
      if (this.state === GestureState.COLLECTING && this._currentLabel === null) {
        this.state = GestureState.IDLE;
      }
      return this._event(false);
    }

    if (label !== this._currentLabel) {
      if (this._currentLabel !== null) this._unstableFrameCount += 1;
      this._currentLabel = label;
      this._agreementCount = 1;
      this._confidenceSamples = [confidence];
      this._collectionStartedAt = now;
      this.state = GestureState.COLLECTING;
      return this._event(false);
    }

    this._agreementCount += 1;
    this._confidenceSamples.push(confidence);
    if (this._collectionStartedAt === null) this._collectionStartedAt = now;

    if (this._agreementCount >= this.stableFrameThreshold) {
      this.state = GestureState.STABLE;
      return this._accept(now);
    }

    this.state = GestureState.COLLECTING;
    return this._event(false);
  }

  _accept(now) {
    const stableConfidence =
      this._confidenceSamples.length > 0
        ? this._confidenceSamples.reduce((a, b) => a + b, 0) / this._confidenceSamples.length
        : 0;
    const completionTimeSeconds = this._collectionStartedAt !== null ? now - this._collectionStartedAt : null;

    const event = {
      state: GestureState.ACCEPTED,
      accepted: true,
      label: this._currentLabel,
      stableConfidence,
      consecutiveAgreement: this._agreementCount,
      unstableFrameCount: this._unstableFrameCount,
      invalidFrameCount: this._invalidFrameCount,
      completionTimeSeconds,
      confidenceSamples: [...this._confidenceSamples],
    };

    this._lastAcceptedLabel = this._currentLabel;
    this.state = GestureState.COOLDOWN;
    this._cooldownReleaseCount = 0;
    this._currentLabel = null;
    this._agreementCount = 0;
    this._confidenceSamples = [];
    this._unstableFrameCount = 0;
    this._invalidFrameCount = 0;
    this._collectionStartedAt = null;
    return event;
  }

  _enterIdle() {
    this.state = GestureState.IDLE;
    this._currentLabel = null;
    this._agreementCount = 0;
    this._confidenceSamples = [];
    this._collectionStartedAt = null;
    this._cooldownReleaseCount = 0;
  }

  _event(accepted) {
    return {
      state: this.state,
      accepted,
      label: this._currentLabel,
      stableConfidence: null,
      consecutiveAgreement: this._agreementCount,
      unstableFrameCount: this._unstableFrameCount,
      invalidFrameCount: this._invalidFrameCount,
      completionTimeSeconds: null,
      confidenceSamples: [...this._confidenceSamples],
    };
  }
}
