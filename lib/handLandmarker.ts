// lib/handLandmarker.ts
//
// Loads Google's MediaPipe HandLandmarker (21-point hand tracking) once
// and caches it. This is PURELY for tracking/visualization + cropping
// the region we send to our own classifier - it does NOT do sign
// classification itself. That stays the job of our trained ASL model.

import { FilesetResolver, HandLandmarker } from "@mediapipe/tasks-vision";

let handLandmarkerPromise: Promise<HandLandmarker> | null = null;

const WASM_BASE =
  "https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm";
const MODEL_URL =
  "https://storage.googleapis.com/mediapipe-models/hand_landmarker/hand_landmarker/float16/1/hand_landmarker.task";

async function createLandmarker(delegate: "GPU" | "CPU") {
  const vision = await FilesetResolver.forVisionTasks(WASM_BASE);
  return HandLandmarker.createFromOptions(vision, {
    baseOptions: {
      modelAssetPath: MODEL_URL,
      delegate,
    },
    runningMode: "VIDEO",
    numHands: 1,
  });
}

export function getHandLandmarker(): Promise<HandLandmarker> {
  if (!handLandmarkerPromise) {
    handLandmarkerPromise = createLandmarker("GPU").catch((err) => {
      console.warn("GPU delegate failed for HandLandmarker, falling back to CPU:", err);
      return createLandmarker("CPU");
    });
  }
  return handLandmarkerPromise;
}
