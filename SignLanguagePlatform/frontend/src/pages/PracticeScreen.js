import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router-dom";
import { assessmentApi, courseApi, predictApi, realtimeApi } from "../api/client";
import { useHandTracking } from "../hooks/useHandTracking";
import { DEFAULT_REALTIME_CONFIG, PREDICTION_THROTTLE_MS } from "../realtime/config";
import { validateFrameLocal, VALIDATION_MESSAGES } from "../realtime/frameValidator";
import { TemporalLandmarkBuffer } from "../realtime/temporalBuffer";
import { GestureState, StableGestureDetector } from "../realtime/stableGestureDetector";

const ALPHABET = Array.from({ length: 26 }, (_, i) => String.fromCharCode(65 + i));

const STATE_LABELS = {
  [GestureState.IDLE]: "Waiting for a hand shape...",
  [GestureState.COLLECTING]: "Reading your sign...",
  [GestureState.STABLE]: "Almost stable...",
  [GestureState.ACCEPTED]: "Captured!",
  [GestureState.COOLDOWN]: "Change your hand shape to continue",
};

export default function PracticeScreen() {
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();
  const initialLetter = searchParams.get("letter");
  const initialIndex = Math.max(0, ALPHABET.indexOf((initialLetter || "A").toUpperCase()));

  const [index, setIndex] = useState(initialIndex);
  const [autoNext, setAutoNext] = useState(true);
  const [sessionId, setSessionId] = useState(null);
  const [sessionAccuracy, setSessionAccuracy] = useState(0);
  const [attemptCount, setAttemptCount] = useState(0);
  const [checking, setChecking] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");
  const [description, setDescription] = useState("");

  // --- Real-time pipeline state (additive; manual "Check" flow below is untouched) ---
  const [liveMode, setLiveMode] = useState(false);
  const [realtimeConfig, setRealtimeConfig] = useState(DEFAULT_REALTIME_CONFIG);
  const [pipelineState, setPipelineState] = useState(GestureState.IDLE);
  const [validationMessage, setValidationMessage] = useState("");
  const [inferenceLatencyMs, setInferenceLatencyMs] = useState(null);
  const [livePreviewConfidence, setLivePreviewConfidence] = useState(null);
  const [loopFps, setLoopFps] = useState(0);

  const {
    videoRef,
    canvasRef,
    isRunning,
    loadError,
    fps,
    handCount,
    personDetected,
    bodyVisible,
    overlayEnabled,
    setOverlayEnabled,
    captureLandmarks,
    captureValidationFacts,
  } = useHandTracking({ maxNumHands: 1, withPose: true });

  const autoNextTimeout = useRef(null);
  const currentLetter = ALPHABET[index];

  const detectorRef = useRef(null);
  const bufferRef = useRef(null);
  const loopIntervalRef = useRef(null);
  const submittingRef = useRef(false);
  const loopFrameCountRef = useRef(0);
  const loopFpsWindowStartRef = useRef(performance.now());

  // --- Fetch shared real-time tuning constants once (fallback to local defaults on failure) ---
  useEffect(() => {
    realtimeApi
      .getConfig()
      .then(({ data }) => setRealtimeConfig(data))
      .catch(() => setRealtimeConfig(DEFAULT_REALTIME_CONFIG));
  }, []);

  const buildDetector = useCallback(
    () =>
      new StableGestureDetector({
        stableFrameThreshold: realtimeConfig.stable_frame_threshold,
        cooldownReleaseFrames: realtimeConfig.cooldown_release_frames,
        minConfidence: realtimeConfig.min_stable_frame_confidence,
      }),
    [realtimeConfig]
  );

  useEffect(() => {
    detectorRef.current = buildDetector();
    bufferRef.current = new TemporalLandmarkBuffer(realtimeConfig.temporal_buffer_size);
  }, [buildDetector, realtimeConfig]);

  // Start a practice session once, end it on unmount (best-effort).
  useEffect(() => {
    assessmentApi
      .startSession("alphabet")
      .then(({ data }) => setSessionId(data.id))
      .catch(() => setError("Could not start a practice session (are you logged in?)."));

    return () => {
      if (autoNextTimeout.current) clearTimeout(autoNextTimeout.current);
      if (loopIntervalRef.current) clearInterval(loopIntervalRef.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    setResult(null);
    setValidationMessage("");
    setPipelineState(GestureState.IDLE);
    detectorRef.current?.reset();
    bufferRef.current?.clear();
    courseApi
      .alphabetItem(currentLetter)
      .then(({ data }) => setDescription(data.description))
      .catch(() => setDescription(""));
  }, [currentLetter]);

  const goToIndex = (newIndex) => {
    if (autoNextTimeout.current) clearTimeout(autoNextTimeout.current);
    setIndex(((newIndex % ALPHABET.length) + ALPHABET.length) % ALPHABET.length);
  };

  // ------------------------------------------------------------------ //
  // Manual single-frame "Check" flow -- UNCHANGED, preserved as fallback.
  // ------------------------------------------------------------------ //
  const handleCheck = async () => {
    setError("");
    const captured = captureLandmarks();
    if (!captured) {
      setError("No hand detected — hold your handshape steady in frame and try again.");
      return;
    }

    setChecking(true);
    try {
      const { data } = await assessmentApi.submitAttempt({
        expected_label: currentLetter,
        session_id: sessionId,
        landmarks: captured.landmarks,
        hand_label: captured.hand_label,
      });
      setResult(data);
      setSessionAccuracy(data.session_accuracy);
      setAttemptCount(data.session_attempt_count);

      if (data.is_correct && autoNext) {
        autoNextTimeout.current = setTimeout(() => goToIndex(index + 1), 1400);
      }
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not score this attempt. Please try again.");
    } finally {
      setChecking(false);
    }
  };

  // ------------------------------------------------------------------ //
  // Real-time Live Mode pipeline:
  //   Camera -> Hand+Pose landmarks (hook, already running)
  //   -> Frame Validation (local, mirrors backend frame_validator.py)
  //   -> Temporal Buffer (raw hand landmarks, for stability scoring)
  //   -> Existing /api/v1/predict (same model, same feature engineering)
  //   -> Stable Gesture Detector (state machine)
  //   -> On ACCEPTED: POST /api/v1/realtime/attempt (Assessment + Feedback Engine)
  // ------------------------------------------------------------------ //
  const runPipelineTick = useCallback(async () => {
    if (submittingRef.current || !detectorRef.current || !bufferRef.current) return;

    loopFrameCountRef.current += 1;
    const now = performance.now();
    if (now - loopFpsWindowStartRef.current >= 1000) {
      setLoopFps(loopFrameCountRef.current);
      loopFrameCountRef.current = 0;
      loopFpsWindowStartRef.current = now;
    }

    const captured = captureLandmarks();
    const facts = captureValidationFacts();

    const validation = validateFrameLocal({
      handLandmarks: captured?.landmarks || null,
      numHandsDetected: facts.num_hands_detected,
      numPeopleDetected: facts.num_people_detected,
      poseVisibilityScores: facts.pose_visibility_scores,
    });

    if (captured) {
      bufferRef.current.push(captured.landmarks);
    }

    if (!validation.valid) {
      setValidationMessage(VALIDATION_MESSAGES[validation.reason] || "");
      detectorRef.current.push(null, 0, false);
      setPipelineState(detectorRef.current.state);
      return;
    }

    setValidationMessage("");

    let predictionResponse;
    try {
      const { data } = await predictApi.predict({
        landmarks: captured.landmarks,
        hand_label: captured.hand_label,
      });
      predictionResponse = data;
    } catch (err) {
      // Backend hiccup on a single frame -- don't crash the loop, just
      // treat this frame as invalid and keep going.
      detectorRef.current.push(null, 0, false);
      setPipelineState(detectorRef.current.state);
      return;
    }

    setInferenceLatencyMs(predictionResponse.processing_time * 1000);
    setLivePreviewConfidence(predictionResponse.top_confidence);

    const event = detectorRef.current.push(
      predictionResponse.top_label,
      predictionResponse.top_confidence,
      true
    );
    setPipelineState(event.state);

    if (event.accepted) {
      submittingRef.current = true;
      const landmarkSequence = bufferRef.current.getSequence();
      bufferRef.current.clear();

      try {
        const { data } = await assessmentApi.submitStableAttempt({
          expected_label: currentLetter,
          predicted_label: event.label,
          stable_confidence: event.stableConfidence,
          inference_time: predictionResponse.processing_time,
          completion_time_seconds: event.completionTimeSeconds,
          unstable_frame_count: event.unstableFrameCount,
          invalid_frame_count: event.invalidFrameCount,
          landmark_sequence: landmarkSequence,
          session_id: sessionId,
          person_detected: validation.person_detected,
          hand_detected: validation.hand_detected,
          hand_complete: validation.hand_complete,
          body_visible: validation.body_visible,
          multiple_people: validation.multiple_people,
          hand_centered: validation.hand_centered,
        });

        setResult({
          is_correct: data.is_correct,
          predicted_label: data.predicted_label,
          confidence: data.stable_confidence,
          feedback: data.feedback.map((f) => f.message),
          overall_assessment_score: data.overall_assessment_score,
          gesture_stability_score: data.gesture_stability_score,
          completion_time_seconds: data.completion_time_seconds,
        });
        setSessionAccuracy(data.session_accuracy);
        setAttemptCount(data.session_attempt_count);

        if (data.is_correct && autoNext) {
          autoNextTimeout.current = setTimeout(() => goToIndex(index + 1), 1400);
        }
      } catch (err) {
        setError(err?.response?.data?.detail || "Could not score this attempt. Please try again.");
      } finally {
        submittingRef.current = false;
      }
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [captureLandmarks, captureValidationFacts, currentLetter, sessionId, autoNext, index]);

  useEffect(() => {
    if (liveMode && isRunning) {
      loopIntervalRef.current = setInterval(runPipelineTick, PREDICTION_THROTTLE_MS);
    }
    return () => {
      if (loopIntervalRef.current) {
        clearInterval(loopIntervalRef.current);
        loopIntervalRef.current = null;
      }
    };
  }, [liveMode, isRunning, runPipelineTick]);

  const handleToggleLiveMode = () => {
    setLiveMode((prev) => {
      const next = !prev;
      if (!next) {
        detectorRef.current?.reset();
        bufferRef.current?.clear();
        setPipelineState(GestureState.IDLE);
        setValidationMessage("");
      }
      return next;
    });
  };

  const handleEndSession = async () => {
    if (!sessionId) {
      navigate("/practice-review");
      return;
    }
    try {
      await assessmentApi.endSession(sessionId);
    } catch (err) {
      // Best-effort -- still take the learner to their review.
    }
    navigate(`/practice-review?session=${sessionId}`);
  };

  const progressPct = useMemo(() => ((index + 1) / ALPHABET.length) * 100, [index]);

  return (
    <div className="max-w-6xl mx-auto px-4 sm:px-6 py-8">
      <div className="mb-4">
        <div className="flex items-center justify-between text-sm text-slate-500 mb-1">
          <span>
            Letter {index + 1} of {ALPHABET.length}
          </span>
          <div className="flex items-center gap-3">
            <span>
              Session accuracy: <strong className="text-slate-700">{(sessionAccuracy * 100).toFixed(0)}%</strong>{" "}
              · Attempts: <strong className="text-slate-700">{attemptCount}</strong>
            </span>
            <button
              onClick={handleEndSession}
              className="text-xs font-semibold text-brand-600 hover:text-brand-700 underline"
            >
              End Session &amp; Review
            </button>
          </div>
        </div>
        <div className="w-full bg-slate-200 rounded-full h-2">
          <div
            className="bg-brand-600 h-2 rounded-full transition-all"
            style={{ width: `${progressPct}%` }}
          />
        </div>
      </div>

      <div className="grid md:grid-cols-3 gap-6">
        {/* Reference panel */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 flex flex-col items-center text-center">
          <p className="text-xs font-semibold text-slate-400 uppercase tracking-wide mb-2">
            Sign this letter
          </p>
          <img
            src={courseApi.referenceImageUrl(currentLetter)}
            alt={`ASL sign for ${currentLetter}`}
            className="w-40 h-40 object-contain rounded-xl border border-slate-100 mb-3"
          />
          <div className="text-5xl font-black text-brand-600 mb-2">{currentLetter}</div>
          <p className="text-sm text-slate-500">{description}</p>

          <div className="flex gap-2 mt-4 w-full">
            <button
              onClick={() => goToIndex(index - 1)}
              className="flex-1 py-2 rounded-lg bg-slate-100 text-slate-600 font-medium hover:bg-slate-200"
            >
              ◀ Prev
            </button>
            <button
              onClick={() => goToIndex(index + 1)}
              className="flex-1 py-2 rounded-lg bg-slate-100 text-slate-600 font-medium hover:bg-slate-200"
            >
              Next ▶
            </button>
          </div>

          <label className="flex items-center gap-2 mt-4 text-sm text-slate-500">
            <input
              type="checkbox"
              checked={autoNext}
              onChange={(e) => setAutoNext(e.target.checked)}
              className="rounded"
            />
            Auto-advance on correct
          </label>

          <label className="flex items-center gap-2 mt-2 text-sm text-slate-500">
            <input
              type="checkbox"
              checked={overlayEnabled}
              onChange={(e) => setOverlayEnabled(e.target.checked)}
              className="rounded"
            />
            Show hand tracking overlay
          </label>
        </div>

        {/* Webcam panel */}
        <div className="md:col-span-2">
          <div className="relative rounded-xl overflow-hidden bg-slate-900 aspect-video">
            <video ref={videoRef} className="w-full h-full object-cover mirrored" playsInline muted />
            <canvas
              ref={canvasRef}
              className="absolute inset-0 w-full h-full mirrored pointer-events-none"
            />

            <div className="absolute top-3 left-3 flex flex-wrap gap-1.5">
              <StatusBadge ok={handCount > 0} okLabel="Hand Detected" badLabel="No Hand" />
              <StatusBadge ok={personDetected} okLabel="Person In View" badLabel="No Person" />
              <StatusBadge ok={bodyVisible} okLabel="Body Visible" badLabel="Body Not Visible" />
            </div>

            {liveMode && (
              <div className="absolute top-3 right-3 flex flex-col items-end gap-1.5">
                <span className="text-xs font-mono px-2 py-1 rounded bg-black/60 text-emerald-300">
                  {STATE_LABELS[pipelineState] || pipelineState}
                </span>
                {inferenceLatencyMs !== null && (
                  <span className="text-xs font-mono px-2 py-1 rounded bg-black/60 text-slate-300">
                    {inferenceLatencyMs.toFixed(0)}ms inference · {loopFps} fps loop · cam {fps.toFixed(0)}fps
                  </span>
                )}
                {livePreviewConfidence !== null && (
                  <span className="text-xs font-mono px-2 py-1 rounded bg-black/60 text-yellow-300">
                    {(livePreviewConfidence * 100).toFixed(0)}% confidence
                  </span>
                )}
              </div>
            )}

            {!isRunning && !loadError && (
              <div className="absolute inset-0 flex items-center justify-center text-slate-300 text-sm">
                Starting camera...
              </div>
            )}
          </div>

          {(loadError || error) && (
            <div className="mt-4 text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3">
              {loadError || error}
            </div>
          )}

          {liveMode && validationMessage && (
            <div className="mt-4 text-sm text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-4 py-3">
              {validationMessage}
            </div>
          )}

          <div className="mt-4 flex gap-3">
            <button
              onClick={handleToggleLiveMode}
              className={`flex-1 font-semibold py-3 rounded-lg transition text-lg ${
                liveMode
                  ? "bg-emerald-600 hover:bg-emerald-700 text-white"
                  : "bg-slate-100 hover:bg-slate-200 text-slate-700"
              }`}
            >
              {liveMode ? "⏸ Stop Live Mode" : "▶ Start Live Mode"}
            </button>
            {!liveMode && (
              <button
                onClick={handleCheck}
                disabled={checking}
                className="flex-1 bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white font-semibold py-3 rounded-lg transition text-lg"
              >
                {checking ? "Checking..." : `Check My Sign for "${currentLetter}"`}
              </button>
            )}
          </div>
          {liveMode && (
            <p className="mt-2 text-xs text-center text-slate-400">
              Hold the sign for "{currentLetter}" steady -- it will be captured automatically once stable.
            </p>
          )}

          {result && (
            <div
              className={`mt-4 rounded-xl border p-5 ${
                result.is_correct
                  ? "bg-emerald-50 border-emerald-200"
                  : "bg-rose-50 border-rose-200"
              }`}
            >
              <div className="flex items-center justify-between mb-2">
                <span
                  className={`text-lg font-bold ${
                    result.is_correct ? "text-emerald-700" : "text-rose-700"
                  }`}
                >
                  {result.is_correct ? "✅ Correct!" : "❌ Not quite"}
                </span>
                <span className="text-sm text-slate-500">
                  Predicted <strong>{result.predicted_label}</strong> ·{" "}
                  {(result.confidence * 100).toFixed(0)}% confidence
                </span>
              </div>
              {result.overall_assessment_score !== undefined && (
                <div className="flex gap-4 text-xs text-slate-500 mb-2">
                  <span>Overall score: {result.overall_assessment_score.toFixed(0)}/100</span>
                  {result.gesture_stability_score !== undefined && (
                    <span>Stability: {result.gesture_stability_score.toFixed(0)}/100</span>
                  )}
                  {result.completion_time_seconds != null && (
                    <span>Time: {result.completion_time_seconds.toFixed(1)}s</span>
                  )}
                </div>
              )}
              <ul className="space-y-1 text-sm text-slate-600 list-disc list-inside">
                {result.feedback.map((msg, i) => (
                  <li key={i}>{msg}</li>
                ))}
              </ul>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}

function StatusBadge({ ok, okLabel, badLabel }) {
  return (
    <span
      className={`text-xs font-mono px-2 py-1 rounded ${
        ok ? "bg-black/60 text-yellow-300" : "bg-black/60 text-red-400"
      }`}
    >
      {ok ? okLabel : badLabel}
    </span>
  );
}
