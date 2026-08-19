/**
 * TemporalLandmarkBuffer (client-side mirror of
 * backend/app/services/realtime/temporal_buffer.py)
 *
 * Sliding FIFO window of recent hand-landmark vectors, kept client-side
 * during an in-progress gesture attempt so the full sequence can be sent
 * to the backend for stability scoring once the gesture is accepted.
 * Infrastructure only -- never fed into the existing single-frame
 * classifier call, which still only ever sends the current frame's 21
 * landmarks to `/api/v1/predict`.
 */
export class TemporalLandmarkBuffer {
  constructor(maxSize = 30) {
    if (maxSize <= 0) throw new Error("maxSize must be a positive integer.");
    this.maxSize = maxSize;
    this._buffer = [];
  }

  push(landmarks) {
    // landmarks: array of 21 {x,y,z}
    this._buffer.push(landmarks.map((p) => ({ x: p.x, y: p.y, z: p.z })));
    if (this._buffer.length > this.maxSize) {
      this._buffer.shift();
    }
  }

  getSequence() {
    return this._buffer.slice();
  }

  isFull() {
    return this._buffer.length === this.maxSize;
  }

  get length() {
    return this._buffer.length;
  }

  clear() {
    this._buffer = [];
  }

  latest() {
    return this._buffer.length ? this._buffer[this._buffer.length - 1] : null;
  }
}
