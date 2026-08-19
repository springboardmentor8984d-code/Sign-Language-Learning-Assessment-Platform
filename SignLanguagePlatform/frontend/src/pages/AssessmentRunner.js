import React, { useCallback, useEffect, useRef, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { assessmentsApi, predictApi } from "../api/client";
import { useHandTracking } from "../hooks/useHandTracking";
import { validateFrameLocal, VALIDATION_MESSAGES } from "../realtime/frameValidator";
import { TemporalLandmarkBuffer } from "../realtime/temporalBuffer";

const LIVE_PREVIEW_THROTTLE_MS = 350;

/**
 * Runs a full assessment attempt, one question at a time.
 *
 * UX design (per product feedback): rather than requiring the learner to
 * hold a perfectly stable handshape for N consecutive frames before an
 * answer is auto-accepted, the practice flow here gives the learner
 * direct control: they form the sign, watch a live "Current detection"
 * preview update as they adjust their hand, and press "Capture My Sign"
 * whenever THEY feel ready. Whatever the camera sees at that exact
 * moment becomes their submitted answer for that letter. Hand landmarks
 * are still drawn live the whole time (via the same professional
 * color-coded skeleton overlay used elsewhere) so the learner gets
 * continuous visual feedback -- capture is just a deliberate, explicit
 * action instead of an automatic one.
 *
 * Camera-mount fix (carried over): the <video>/<canvas> pair is always
 * mounted in the DOM (hidden via CSS, not unmounted) so the camera
 * reliably starts regardless of loading state or question type.
 */
export default function AssessmentRunner() {
  const { assessmentId } = useParams();
  const navigate = useNavigate();

  const [attempt, setAttempt] = useState(null);
  const [question, setQuestion] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [lastResult, setLastResult] = useState(null);
  const [advancing, setAdvancing] = useState(false);
  const [capturing, setCapturing] = useState(false);

  const [validationMessage, setValidationMessage] = useState("");
  const [livePreview, setLivePreview] = useState(null); // { label, confidence }
  const bufferRef = useRef(null);
  const loopIntervalRef = useRef(null);
  const questionStartRef = useRef(null);

  const {
    videoRef,
    canvasRef,
    isRunning,
    loadError,
    handCount,
    personDetected,
    bodyVisible,
    overlayEnabled,
    setOverlayEnabled,
    captureLandmarks,
    captureValidationFacts,
  } = useHandTracking({ maxNumHands: 1, withPose: true });

  useEffect(() => {
    bufferRef.current = new TemporalLandmarkBuffer(30);
  }, []);

  const loadNextQuestion = useCallback(
    async (attemptId) => {
      setLastResult(null);
      setValidationMessage("");
      setLivePreview(null);
      bufferRef.current?.clear();

      const { data } = await assessmentsApi.nextQuestion(attemptId);
      if (data.done) {
        const result = await assessmentsApi.complete(attemptId);
        navigate(`/assessments/result/${attemptId}`, { state: result.data });
        return;
      }
      questionStartRef.current = performance.now();
      setQuestion(data);
    },
    [navigate]
  );

  useEffect(() => {
    let mounted = true;
    (async () => {
      try {
        const { data } = await assessmentsApi.start(assessmentId);
        if (!mounted) return;
        setAttempt(data);
        await loadNextQuestion(data.attempt_id);
      } catch (err) {
        setError(err?.response?.data?.detail || "Could not start this assessment.");
      } finally {
        if (mounted) setLoading(false);
      }
    })();
    return () => {
      mounted = false;
      if (loopIntervalRef.current) clearInterval(loopIntervalRef.current);
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [assessmentId]);

  const handlePictureAnswer = async (option) => {
    if (advancing || !attempt || !question) return;
    setAdvancing(true);
    try {
      const { data } = await assessmentsApi.answerPicture(attempt.attempt_id, {
        question_id: question.question_id,
        selected_option: option,
      });
      setLastResult(data);
      setTimeout(() => {
        loadNextQuestion(attempt.attempt_id);
        setAdvancing(false);
      }, 900);
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not submit your answer.");
      setAdvancing(false);
    }
  };

  // --- Live preview loop: continuously shows "what the model currently
  // thinks" + buffers landmarks for the stability score, but never
  // auto-submits anything. ---
  const runPreviewTick = useCallback(async () => {
    if (!question || question.type !== "practice" || lastResult) return;

    const captured = captureLandmarks();
    const facts = captureValidationFacts();
    const validation = validateFrameLocal({
      handLandmarks: captured?.landmarks || null,
      numHandsDetected: facts.num_hands_detected,
      numPeopleDetected: facts.num_people_detected,
      poseVisibilityScores: facts.pose_visibility_scores,
    });

    if (captured) bufferRef.current?.push(captured.landmarks);

    if (!validation.valid) {
      setValidationMessage(VALIDATION_MESSAGES[validation.reason] || "");
      setLivePreview(null);
      return;
    }
    setValidationMessage("");

    try {
      const { data } = await predictApi.predict({
        landmarks: captured.landmarks,
        hand_label: captured.hand_label,
      });
      setLivePreview({ label: data.top_label, confidence: data.top_confidence });
    } catch {
      // Transient prediction hiccup -- just skip this preview tick.
    }
  }, [captureLandmarks, captureValidationFacts, question, lastResult]);

  useEffect(() => {
    const shouldRun = question?.type === "practice" && isRunning && !lastResult && !loading;
    if (shouldRun) {
      loopIntervalRef.current = setInterval(runPreviewTick, LIVE_PREVIEW_THROTTLE_MS);
    }
    return () => {
      if (loopIntervalRef.current) {
        clearInterval(loopIntervalRef.current);
        loopIntervalRef.current = null;
      }
    };
  }, [question, isRunning, lastResult, loading, runPreviewTick]);

  // --- The explicit, learner-triggered capture action. ---
  const handleCapture = async () => {
    if (capturing || !attempt || !question) return;

    const captured = captureLandmarks();
    if (!captured) {
      setValidationMessage(VALIDATION_MESSAGES.NO_HAND);
      return;
    }

    setCapturing(true);
    setError("");
    try {
      const { data: prediction } = await predictApi.predict({
        landmarks: captured.landmarks,
        hand_label: captured.hand_label,
      });
      const responseTime = (performance.now() - questionStartRef.current) / 1000;
      const landmarkSequence = bufferRef.current?.getSequence() || [];

      const { data } = await assessmentsApi.answerPractice(attempt.attempt_id, {
        question_id: question.question_id,
        predicted_label: prediction.top_label,
        stable_confidence: prediction.top_confidence,
        response_time_seconds: responseTime,
        landmark_sequence: landmarkSequence,
      });
      setLastResult(data);
      setTimeout(() => {
        loadNextQuestion(attempt.attempt_id);
      }, 1300);
    } catch (err) {
      setError(err?.response?.data?.detail || "Could not capture your sign. Please try again.");
    } finally {
      setCapturing(false);
    }
  };

  const isPracticeQuestion = question?.type === "practice";
  const showCamera = loading || isPracticeQuestion;
  const canCapture = isPracticeQuestion && isRunning && !lastResult && !capturing && handCount > 0 && !validationMessage;

  return (
    <div className="max-w-3xl mx-auto px-4 sm:px-6 py-8">
      {question && (
        <>
          <div className="flex items-center justify-between text-sm text-slate-500 mb-2">
            <span>
              Question {question.question_number} of {question.total_questions}
            </span>
            <span className="uppercase text-xs font-bold text-slate-400">{question.type} assessment</span>
          </div>
          <div className="w-full bg-slate-200 rounded-full h-2 mb-6">
            <div
              className="bg-brand-600 h-2 rounded-full transition-all"
              style={{ width: `${(question.question_number / question.total_questions) * 100}%` }}
            />
          </div>
        </>
      )}

      {error && (
        <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3 mb-4">
          {error}
        </div>
      )}

      {loading && !error && <p className="text-slate-400 text-sm mb-4">Starting assessment...</p>}

      {question?.type === "picture" && (
        <PictureQuestion question={question} onAnswer={handlePictureAnswer} disabled={advancing} lastResult={lastResult} />
      )}

      {isPracticeQuestion && (
        <div className="text-center mb-4">
          <p className="text-sm font-semibold text-slate-500 uppercase mb-1">Sign this letter</p>
          <p className="text-6xl font-black text-brand-600 mb-1">{question.target_letter}</p>
          <p className="text-xs text-slate-400">No reference image is shown -- perform the sign from memory.</p>
        </div>
      )}

      <div className={showCamera && isPracticeQuestion ? "" : "hidden"}>
        <div className="relative rounded-xl overflow-hidden bg-slate-900 aspect-video mb-3">
          <video ref={videoRef} className="w-full h-full object-cover mirrored" playsInline muted />
          <canvas ref={canvasRef} className="absolute inset-0 w-full h-full mirrored pointer-events-none" />

          <div className="absolute top-3 left-3 flex flex-wrap gap-1.5">
            <Badge ok={handCount > 0} okLabel="Hand Detected" badLabel="No Hand" />
            <Badge ok={personDetected} okLabel="Person In View" badLabel="No Person" />
            <Badge ok={bodyVisible} okLabel="Body Visible" badLabel="Body Not Visible" />
          </div>

          {livePreview && !lastResult && (
            <div className="absolute top-3 right-3">
              <span className="text-xs font-mono px-2.5 py-1.5 rounded-lg bg-black/70 text-emerald-300">
                Detecting: <strong>{livePreview.label}</strong> ({Math.round(livePreview.confidence * 100)}%)
              </span>
            </div>
          )}

          {lastResult && (
            <div className="absolute inset-0 bg-black/40 flex items-center justify-center">
              <span className="text-white font-bold text-lg">📸 Captured!</span>
            </div>
          )}

          {!isRunning && !loadError && (
            <div className="absolute inset-0 flex items-center justify-center text-slate-300 text-sm">
              Starting camera...
            </div>
          )}
        </div>

        {loadError && (
          <div className="text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3 mb-3">
            {loadError}
          </div>
        )}
        {validationMessage && !lastResult && (
          <div className="text-sm text-amber-700 bg-amber-50 border border-amber-200 rounded-lg px-4 py-3 mb-3">
            {validationMessage}
          </div>
        )}

        {/* The explicit, learner-controlled capture action. */}
        <button
          onClick={handleCapture}
          disabled={!canCapture}
          className="w-full bg-brand-600 hover:bg-brand-700 disabled:bg-slate-200 disabled:text-slate-400 disabled:cursor-not-allowed text-white font-bold py-4 rounded-xl transition text-lg flex items-center justify-center gap-2 shadow-sm"
        >
          {capturing ? (
            "Capturing..."
          ) : (
            <>
              <span>📸</span> Capture My Sign
            </>
          )}
        </button>
        <p className="text-xs text-center text-slate-400 mt-2">
          Hold your handshape steady, check the live detection above, then tap Capture when ready.
        </p>

        <label className="flex items-center gap-2 text-sm text-slate-500 mt-3">
          <input
            type="checkbox"
            checked={overlayEnabled}
            onChange={(e) => setOverlayEnabled(e.target.checked)}
            className="rounded"
          />
          Show hand tracking overlay
        </label>

        {lastResult && (
          <p className={`mt-3 text-center font-semibold ${lastResult.is_correct ? "text-emerald-600" : "text-rose-600"}`}>
            {lastResult.is_correct ? "✅ Correct!" : "❌ Incorrect"}
          </p>
        )}
      </div>
    </div>
  );
}

function PictureQuestion({ question, onAnswer, disabled, lastResult }) {
  return (
    <div className="bg-white border border-slate-200 rounded-xl p-6 text-center">
      <p className="text-sm font-semibold text-slate-500 uppercase mb-4">{question.prompt}</p>
      <img
        src={`${process.env.REACT_APP_API_BASE_URL || "http://localhost:8000"}/api/v1/course/reference-image/${question.image_label}`}
        alt="ASL gesture to identify"
        className="w-48 h-48 object-contain mx-auto mb-6 rounded-xl border border-slate-100"
      />
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        {question.options.map((opt) => (
          <button
            key={opt}
            disabled={disabled}
            onClick={() => onAnswer(opt)}
            className="py-4 rounded-lg border-2 border-slate-200 hover:border-brand-500 hover:bg-brand-50 font-bold text-xl text-slate-700 transition disabled:opacity-50"
          >
            {opt}
          </button>
        ))}
      </div>
      {lastResult && (
        <p className={`mt-4 font-semibold ${lastResult.is_correct ? "text-emerald-600" : "text-rose-600"}`}>
          {lastResult.is_correct ? "✅ Correct!" : "❌ Incorrect"}
        </p>
      )}
    </div>
  );
}

function Badge({ ok, okLabel, badLabel }) {
  return (
    <span className={`text-xs font-mono px-2 py-1 rounded ${ok ? "bg-black/60 text-yellow-300" : "bg-black/60 text-red-400"}`}>
      {ok ? okLabel : badLabel}
    </span>
  );
}
