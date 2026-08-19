import { useCallback, useEffect, useRef, useState } from "react";
import { drawProfessionalHandSkeleton } from "../realtime/handSkeletonRenderer";

/**
 * useHandTracking
 * ---------------
 * Runs MediaPipe Hands (always) + MediaPipe Pose (optional, default on)
 * in the browser against a webcam feed.
 *
 * IMPORTANT -- the hand-only ASL classifier's input contract is untouched:
 * pose landmarks are exposed here purely for (a) visualization, (b)
 * body/person-visibility validation facts, and (c) future extensibility.
 * `captureLandmarks()` below still only ever returns the 21 hand
 * landmarks the existing model expects -- pose is never concatenated
 * into it and never sent to `/api/v1/predict`.
 *
 * Camera UI: the <video> element is the visible, normal camera preview
 * (no longer hidden behind a black canvas). A transparent <canvas> is
 * layered on top purely as an OPTIONAL landmark overlay -- toggle it with
 * `setOverlayEnabled(false)` and the camera preview still works exactly
 * the same, just without the dots/lines drawn on top.
 */
export function useHandTracking({ maxNumHands = 1, withPose = true } = {}) {
  const videoRef = useRef(null);
  const canvasRef = useRef(null);
  const handsRef = useRef(null);
  const poseRef = useRef(null);
  const cameraRef = useRef(null);
  const lastFrameTimeRef = useRef(performance.now());
  const latestLandmarksRef = useRef(null);
  const latestHandednessRef = useRef("Right");
  const latestPoseVisibilityRef = useRef(null); // array of 33 visibility floats, or null
  const latestPersonDetectedRef = useRef(false);
  const overlayEnabledRef = useRef(true);

  const [isRunning, setIsRunning] = useState(false);
  const [loadError, setLoadError] = useState("");
  const [fps, setFps] = useState(0);
  const [handCount, setHandCount] = useState(0);
  const [personDetected, setPersonDetected] = useState(false);
  const [bodyVisible, setBodyVisible] = useState(true);
  const [overlayEnabled, setOverlayEnabledState] = useState(true);

  const setOverlayEnabled = useCallback((value) => {
    overlayEnabledRef.current = value;
    setOverlayEnabledState(value);
  }, []);

  const drawFrame = useCallback((handResults) => {
    const canvas = canvasRef.current;
    const video = videoRef.current;
    if (!canvas || !video) return;

    canvas.width = video.videoWidth || 640;
    canvas.height = video.videoHeight || 480;
    const ctx = canvas.getContext("2d");
    ctx.save();
    ctx.clearRect(0, 0, canvas.width, canvas.height);

    if (!overlayEnabledRef.current) {
      ctx.restore();
      return;
    }

    const hasHands = handResults?.multiHandLandmarks && handResults.multiHandLandmarks.length > 0;
    if (hasHands) {
      handResults.multiHandLandmarks.forEach((landmarks) => {
        drawProfessionalHandSkeleton(ctx, landmarks, canvas.width, canvas.height);
      });
    }
    ctx.restore();
  }, []);

  const onHandResults = useCallback(
    (results) => {
      const now = performance.now();
      const delta = now - lastFrameTimeRef.current;
      lastFrameTimeRef.current = now;
      setFps(delta > 0 ? 1000 / delta : 0);

      const hasHands = results.multiHandLandmarks && results.multiHandLandmarks.length > 0;
      setHandCount(hasHands ? results.multiHandLandmarks.length : 0);

      if (hasHands) {
        latestLandmarksRef.current = results.multiHandLandmarks[0];
        latestHandednessRef.current = results.multiHandedness?.[0]?.label || latestHandednessRef.current;
      } else {
        latestLandmarksRef.current = null;
      }

      drawFrame(results);
    },
    [drawFrame]
  );

  const onPoseResults = useCallback((results) => {
    const hasPose = !!results.poseLandmarks;
    latestPersonDetectedRef.current = hasPose;
    setPersonDetected(hasPose);

    if (hasPose) {
      const visibility = results.poseLandmarks.map((lm) => lm.visibility ?? 0);
      latestPoseVisibilityRef.current = visibility;
      // Shoulders (11,12) + hips (23,24) -- minimal "upper body" signal.
      const indices = [11, 12, 23, 24];
      const scores = indices.map((i) => visibility[i]).filter((v) => v !== undefined);
      const visibleCount = scores.filter((s) => s >= 0.5).length;
      setBodyVisible(scores.length === 0 || visibleCount >= Math.max(1, Math.floor(scores.length / 2)));
    } else {
      latestPoseVisibilityRef.current = null;
      setBodyVisible(true); // don't block on pose if nothing detected yet
    }
  }, []);

  useEffect(() => {
    let isMounted = true;

    async function setup() {
      try {
        const { Hands } = await import("@mediapipe/hands");
        const { Camera } = await import("@mediapipe/camera_utils");

        const hands = new Hands({
          locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/hands/${file}`,
        });
        hands.setOptions({
          maxNumHands,
          modelComplexity: 1,
          minDetectionConfidence: 0.6,
          minTrackingConfidence: 0.6,
        });
        hands.onResults(onHandResults);
        handsRef.current = hands;

        if (withPose) {
          try {
            const { Pose } = await import("@mediapipe/pose");
            const pose = new Pose({
              locateFile: (file) => `https://cdn.jsdelivr.net/npm/@mediapipe/pose/${file}`,
            });
            pose.setOptions({
              modelComplexity: 1,
              smoothLandmarks: true,
              minDetectionConfidence: 0.5,
              minTrackingConfidence: 0.5,
            });
            pose.onResults(onPoseResults);
            poseRef.current = pose;
          } catch (poseErr) {
            // Pose is optional infrastructure -- if it fails to load, hand
            // tracking (and therefore ASL prediction) still works fine.
            console.warn("Pose tracking unavailable, continuing hand-only:", poseErr);
          }
        }

        if (!isMounted || !videoRef.current) return;

        const camera = new Camera(videoRef.current, {
          onFrame: async () => {
            if (handsRef.current && videoRef.current) {
              await handsRef.current.send({ image: videoRef.current });
            }
            if (poseRef.current && videoRef.current) {
              await poseRef.current.send({ image: videoRef.current });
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
      cameraRef.current?.stop();
      handsRef.current?.close();
      poseRef.current?.close();
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [onHandResults, onPoseResults, maxNumHands, withPose]);

  /** Returns { landmarks: [{x,y,z}...], hand_label } or null if no hand is currently visible.
   * This is the ONLY thing sent to the existing ASL classifier -- pose is never included. */
  const captureLandmarks = useCallback(() => {
    const landmarks = latestLandmarksRef.current;
    if (!landmarks || landmarks.length !== 21) return null;
    return {
      landmarks: landmarks.map((lm) => ({ x: lm.x, y: lm.y, z: lm.z })),
      hand_label: latestHandednessRef.current,
    };
  }, []);

  /** Structured frame-validation facts, computed locally every call. */
  const captureValidationFacts = useCallback(() => {
    const landmarks = latestLandmarksRef.current;
    return {
      hand_landmarks: landmarks ? landmarks.map((lm) => ({ x: lm.x, y: lm.y, z: lm.z })) : null,
      num_hands_detected: landmarks ? 1 : 0,
      num_people_detected: latestPersonDetectedRef.current ? 1 : 0,
      pose_visibility_scores: latestPoseVisibilityRef.current,
    };
  }, []);

  return {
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
  };
}
