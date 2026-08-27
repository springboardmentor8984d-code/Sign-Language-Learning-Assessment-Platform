import React, { useEffect, useRef, useState, useCallback } from "react";
import axios from "axios";

const API_BASE = process.env.REACT_APP_API_BASE_URL || "http://localhost:8000";
const THUMB_TIP = 4;
const INDEX_TIP = 8;

function euclideanDistance(a, b) {
  return Math.sqrt((a.x - b.x) ** 2 + (a.y - b.y) ** 2 + (a.z - b.z) ** 2);
}

/**
 * LiveCameraTab
 * -------------
 * Runs MediaPipe Hands directly in the browser (via CDN-loaded WASM
 * assets pulled by the @mediapipe/hands package) against the user's
 * webcam feed. This mirrors the Python backend/run_tracking.py engine:
 *   - draws all 21 landmarks + connections per detected hand
 *   - shows a live FPS counter
 *   - shows "No Hand Detected" when idle, or the active hand count
 *   - draws the thumb-tip <-> index-tip pinch distance live
 *   - lets the user "Capture" the current landmarks and send them to
 *     the FastAPI /api/v1/predict endpoint for a live gesture prediction
 */
export default function LiveCameraTab() {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const handsRef = useRef(null);
  const cameraRef = useRef(null);
  const lastFrameTimeRef = useRef(performance.now());
  const latestLandmarksRef = useRef(null);

  const [isRunning, setIsRunning] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [fps, setFps] = useState(0);
  const [handCount, setHandCount] = useState(0);
  const [pinchDistance, setPinchDistance] = useState(null);
  const [prediction, setPrediction] = useState(null);
  const [predicting, setPredicting] = useState(false);
  const [lastSavedAt, setLastSavedAt] = useState(null);

  const onResults = useCallback((results) => {
    const canvas = canvasRef.current;
    const video = videoRef.current;
    if (!canvas || !video) return;

    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext("2d");

    ctx.save();
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    // FPS calculation
    const now = performance.now();
    const delta = now - lastFrameTimeRef.current;
    lastFrameTimeRef.current = now;
    const currentFps = delta > 0 ? 1000 / delta : 0;
    setFps(currentFps);

    const hasHands = results.multiHandLandmarks && results.multiHandLandmarks.length > 0;
    setHandCount(hasHands ? results.multiHandLandmarks.length : 0);

    if (hasHands) {
      latestLandmarksRef.current = results.multiHandLandmarks[0];

      results.multiHandLandmarks.forEach((landmarks) => {
        // eslint-disable-next-line no-undef
        window.drawConnectors(ctx, landmarks, window.HAND_CONNECTIONS, {
          color: "#6366f1",
          lineWidth: 3,
        });
        // eslint-disable-next-line no-undef
        window.drawLandmarks(ctx, landmarks, {
          color: "#f472b6",
          lineWidth: 1,
          radius: 4,
        });

        const thumb = landmarks[THUMB_TIP];
        const index = landmarks[INDEX_TIP];
        const dist = euclideanDistance(thumb, index);
        setPinchDistance(dist);

        const thumbPx = { x: thumb.x * canvas.width, y: thumb.y * canvas.height };
        const indexPx = { x: index.x * canvas.width, y: index.y * canvas.height };

        ctx.strokeStyle = "#f472b6";
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(thumbPx.x, thumbPx.y);
        ctx.lineTo(indexPx.x, indexPx.y);
        ctx.stroke();

        ctx.fillStyle = "#f472b6";
        ctx.font = "16px sans-serif";
        ctx.fillText(
          `Pinch: ${dist.toFixed(3)}`,
          (thumbPx.x + indexPx.x) / 2 + 10,
          (thumbPx.y + indexPx.y) / 2
        );
      });
    } else {
      latestLandmarksRef.current = null;
      setPinchDistance(null);
    }

    ctx.restore();
  }, []);

  useEffect(() => {
    let isMounted = true;

    async function setup() {
      try {
        // These globals are attached to `window` by the MediaPipe UMD
        // bundles once imported (they self-register for browser use).
        const { Hands } = await import("@mediapipe/hands");
        const { Camera } = await import("@mediapipe/camera_utils");
        const drawingUtils = await import("@mediapipe/drawing_utils");

        window.drawConnectors = drawingUtils.drawConnectors;
        window.drawLandmarks = drawingUtils.drawLandmarks;
        window.HAND_CONNECTIONS = (await import("@mediapipe/hands")).HAND_CONNECTIONS;

        const hands = new Hands({
          locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/hands/${file}`,
        });
        hands.setOptions({
          maxNumHands: 2,
          modelComplexity: 1,
          minDetectionConfidence: 0.6,
          minTrackingConfidence: 0.6,
        });
        hands.onResults(onResults);
        handsRef.current = hands;

        if (!isMounted || !videoRef.current) return;

        const camera = new Camera(videoRef.current, {
          onFrame: async () => {
            if (handsRef.current && videoRef.current) {
              await handsRef.current.send({ image: videoRef.current });
            }
          },
          width: 640,
          height: 480,
        });
        cameraRef.current = camera;
        await camera.start();

        if (isMounted) setIsRunning(true);
      } catch (err) {
        console.error(err);
        if (isMounted) {
          setLoadError(
            "Could not start the camera / MediaPipe Hands. Please grant camera " +
              "permission and ensure you're on http://localhost or https://."
          );
        }
      }
    }

    setup();

    return () => {
      isMounted = false;
      if (cameraRef.current) {
        cameraRef.current.stop();
      }
      if (handsRef.current) {
        handsRef.current.close();
      }
    };
  }, [onResults]);

  const capturePrediction = async () => {
    const landmarks = latestLandmarksRef.current;
    if (!landmarks || landmarks.length !== 21) {
      setLoadError("No hand currently detected — hold a steady handshape in frame and try again.");
      return;
    }
    setLoadError("");
    setPredicting(true);
    setPrediction(null);
    try {
      const payload = {
        landmarks: landmarks.map((lm) => ({ x: lm.x, y: lm.y, z: lm.z })),
        hand_label: "Right",
      };
      const response = await axios.post(`${API_BASE}/api/v1/predict`, payload);
      setPrediction(response.data);
      setLastSavedAt(new Date().toLocaleTimeString());
    } catch (err) {
      setLoadError(
        err?.response?.data?.detail ||
          `Could not reach backend at ${API_BASE}. Is FastAPI running (uvicorn app.main:app)?`
      );
    } finally {
      setPredicting(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8">
      <h2 className="text-2xl font-bold text-slate-800 mb-1">Live Camera</h2>
      <p className="text-slate-500 mb-6">
        Real-time MediaPipe Hands tracking, running fully in your browser.
      </p>

      <div className="grid md:grid-cols-3 gap-6">
        <div className="md:col-span-2">
          <div className="relative rounded-xl overflow-hidden bg-slate-900 aspect-video">
            <video ref={videoRef} className="hidden" playsInline />
            <canvas ref={canvasRef} className="w-full h-full mirrored" />

            <div className="absolute top-3 left-3 flex flex-col gap-1.5">
              <span className="bg-black/60 text-green-400 text-xs font-mono px-2 py-1 rounded">
                FPS: {fps.toFixed(1)}
              </span>
              <span
                className={`text-xs font-mono px-2 py-1 rounded ${
                  handCount > 0 ? "bg-black/60 text-yellow-300" : "bg-black/60 text-red-400"
                }`}
              >
                {handCount > 0 ? `Hands Detected: ${handCount}` : "No Hand Detected"}
              </span>
              {pinchDistance !== null && (
                <span className="bg-black/60 text-pink-400 text-xs font-mono px-2 py-1 rounded">
                  Pinch Distance: {pinchDistance.toFixed(3)}
                </span>
              )}
            </div>

            {!isRunning && !loadError && (
              <div className="absolute inset-0 flex items-center justify-center text-slate-300 text-sm">
                Starting camera...
              </div>
            )}
          </div>

          {loadError && (
            <div className="mt-4 text-sm text-red-600 bg-red-50 border border-red-200 rounded-lg px-4 py-3">
              {loadError}
            </div>
          )}

          <div className="mt-4 flex gap-3">
            <button
              onClick={capturePrediction}
              disabled={predicting}
              className="bg-brand-600 hover:bg-brand-700 disabled:opacity-60 text-white font-semibold px-6 py-2.5 rounded-lg transition"
            >
              {predicting ? "Predicting..." : "📸 Capture & Predict"}
            </button>
          </div>
        </div>

        <div className="space-y-4">
          <div className="bg-white border border-slate-200 rounded-xl p-5">
            <h3 className="font-semibold text-slate-800 mb-3">Prediction Result</h3>
            {prediction ? (
              <>
                <div className="text-4xl font-black text-brand-600 mb-1">
                  {prediction.top_label}
                </div>
                <p className="text-sm text-slate-500 mb-3">
                  {(prediction.top_confidence * 100).toFixed(1)}% confidence
                </p>
                <p className="text-xs text-slate-400 mb-3">
                  processing_time: {prediction.processing_time.toFixed(4)}s
                  {lastSavedAt && <> · captured at {lastSavedAt}</>}
                </p>
                <ul className="space-y-1.5">
                  {prediction.predictions.map((p) => (
                    <li key={p.label} className="flex items-center gap-2 text-xs">
                      <span className="w-6 font-mono text-slate-500">{p.label}</span>
                      <div className="flex-1 bg-slate-200 rounded-full h-1.5">
                        <div
                          className="bg-brand-500 h-1.5 rounded-full"
                          style={{ width: `${p.confidence * 100}%` }}
                        />
                      </div>
                    </li>
                  ))}
                </ul>
              </>
            ) : (
              <p className="text-sm text-slate-400">
                Hold a handshape steady and click "Capture &amp; Predict".
              </p>
            )}
          </div>

          <div className="bg-white border border-slate-200 rounded-xl p-5">
            <h3 className="font-semibold text-slate-800 mb-2">Desktop Tracking Engine</h3>
            <p className="text-xs text-slate-500 leading-relaxed">
              For higher-fidelity capture with console landmark logging and
              JSON serialization to <code className="bg-slate-100 px-1 rounded">captures/</code>,
              run the standalone Python engine:
            </p>
            <pre className="mt-2 bg-slate-900 text-slate-200 text-xs rounded-lg p-3 overflow-x-auto">
{`cd backend
python run_tracking.py
# S = save capture, Q = quit`}
            </pre>
          </div>
        </div>
      </div>
    </div>
  );
}
