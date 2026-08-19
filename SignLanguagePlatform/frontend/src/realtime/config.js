/**
 * Client-side defaults for the real-time gesture pipeline.
 *
 * These are FALLBACK values only. On mount, PracticeScreen fetches the
 * authoritative numbers from `GET /api/v1/realtime/config` (see
 * services/realtime/config.py on the backend) so both sides always agree
 * -- these constants exist so the UI has something sane to render before
 * that first request resolves, and so tests/storybooks don't need a
 * running backend.
 */
export const DEFAULT_REALTIME_CONFIG = {
  temporal_buffer_size: 30,
  stable_frame_threshold: 5,
  cooldown_release_frames: 3,
  min_stable_frame_confidence: 0.55,
};

// How often (ms) the live loop calls the backend /predict endpoint. Not
// every processed frame is sent to the backend -- validation/tracking
// runs every animation frame client-side, but predictions are throttled
// to avoid flooding the API and keep the camera loop non-blocking.
export const PREDICTION_THROTTLE_MS = 180;
