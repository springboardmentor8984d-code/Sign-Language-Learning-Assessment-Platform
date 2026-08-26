"use client";
// components/HandCameraCapture.tsx
//
// Live webcam feed with a MediaPipe hand-tracking overlay drawn on top
// (21 landmarks + connections + bounding box + tracking status). This
// is a visualization/guidance layer, separate from sign classification.
//
// captureCroppedFrame() grabs the current frame and, if a hand is being
// tracked, crops to the hand's bounding box (with padding) before
// returning it - this is what actually gets sent to the real ASL model,
// so the model sees a centered, background-reduced hand instead of a
// full arbitrary room shot.

import {
  forwardRef,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
} from "react";
import { HandLandmarker } from "@mediapipe/tasks-vision";
import { getHandLandmarker } from "@/lib/handLandmarker";

export type CameraStatus = "idle" | "requesting" | "ready" | "denied" | "error";

export interface HandCameraCaptureHandle {
  captureCroppedFrame: () => Promise<Blob | null>;
}

interface Props {
  onStatusChange?: (status: CameraStatus) => void;
  onHandDetectedChange?: (detected: boolean) => void;
}

interface Box {
  x: number;
  y: number;
  width: number;
  height: number;
}

// Hand landmark connections (MediaPipe standard 21-point topology)
const HAND_CONNECTIONS: [number, number][] = [
  [0, 1], [1, 2], [2, 3], [3, 4],
  [0, 5], [5, 6], [6, 7], [7, 8],
  [5, 9], [9, 10], [10, 11], [11, 12],
  [9, 13], [13, 14], [14, 15], [15, 16],
  [13, 17], [17, 18], [18, 19], [19, 20],
  [0, 17],
];

const BOX_PADDING_RATIO = 0.35; // extra margin around the hand, as a fraction of hand size

export const HandCameraCapture = forwardRef<HandCameraCaptureHandle, Props>(
  function HandCameraCapture({ onStatusChange, onHandDetectedChange }, ref) {
    const videoRef = useRef<HTMLVideoElement>(null);
    const overlayCanvasRef = useRef<HTMLCanvasElement>(null);
    const captureCanvasRef = useRef<HTMLCanvasElement>(null);
    const streamRef = useRef<MediaStream | null>(null);
    const landmarkerRef = useRef<HandLandmarker | null>(null);
    const lastBoxRef = useRef<Box | null>(null);
    const rafRef = useRef<number | null>(null);

    const [status, setStatus] = useState<CameraStatus>("idle");
    const [handDetected, setHandDetected] = useState(false);
    const [modelLoading, setModelLoading] = useState(true);

    const updateStatus = (s: CameraStatus) => {
      setStatus(s);
      onStatusChange?.(s);
    };
    const updateHandDetected = (d: boolean) => {
      setHandDetected(d);
      onHandDetectedChange?.(d);
    };

    useEffect(() => {
      let cancelled = false;

      async function setup() {
        updateStatus("requesting");
        try {
          const [stream, landmarker] = await Promise.all([
            navigator.mediaDevices.getUserMedia({
              video: { width: 640, height: 640 },
              audio: false,
            }),
            getHandLandmarker(),
          ]);
          if (cancelled) {
            stream.getTracks().forEach((t) => t.stop());
            return;
          }
          streamRef.current = stream;
          landmarkerRef.current = landmarker;
          setModelLoading(false);
          if (videoRef.current) {
            videoRef.current.srcObject = stream;
            await videoRef.current.play();
          }
          updateStatus("ready");
          startLoop();
        } catch (err) {
          console.error("Camera/HandLandmarker setup failed:", err);
          if (!cancelled) {
            updateStatus(
              (err as DOMException)?.name === "NotAllowedError" ? "denied" : "error"
            );
          }
        }
      }

      function startLoop() {
        const video = videoRef.current;
        const overlay = overlayCanvasRef.current;
        const landmarker = landmarkerRef.current;
        if (!video || !overlay || !landmarker) return;

        const ctx = overlay.getContext("2d");
        if (!ctx) return;

        const loop = () => {
          if (cancelled) return;
          if (video.readyState >= 2) {
            overlay.width = video.videoWidth;
            overlay.height = video.videoHeight;

            const result = landmarker.detectForVideo(video, performance.now());
            ctx.clearRect(0, 0, overlay.width, overlay.height);

            if (result.landmarks && result.landmarks.length > 0) {
              const lm = result.landmarks[0];
              drawHand(ctx, lm, overlay.width, overlay.height);
              lastBoxRef.current = computeBoundingBox(lm, overlay.width, overlay.height);
              updateHandDetected(true);
            } else {
              lastBoxRef.current = null;
              updateHandDetected(false);
            }
          }
          rafRef.current = requestAnimationFrame(loop);
        };
        rafRef.current = requestAnimationFrame(loop);
      }

      setup();

      return () => {
        cancelled = true;
        if (rafRef.current) cancelAnimationFrame(rafRef.current);
        streamRef.current?.getTracks().forEach((t) => t.stop());
      };
    }, []);

    useImperativeHandle(ref, () => ({
      async captureCroppedFrame(): Promise<Blob | null> {
        const video = videoRef.current;
        const canvas = captureCanvasRef.current;
        if (!video || !canvas) return null;

        canvas.width = video.videoWidth;
        canvas.height = video.videoHeight;
        const ctx = canvas.getContext("2d");
        if (!ctx) return null;
        ctx.drawImage(video, 0, 0, canvas.width, canvas.height);

        const box = lastBoxRef.current;
        if (box) {
          const cropCanvas = document.createElement("canvas");
          cropCanvas.width = box.width;
          cropCanvas.height = box.height;
          const cropCtx = cropCanvas.getContext("2d");
          if (cropCtx) {
            cropCtx.drawImage(
              canvas,
              box.x, box.y, box.width, box.height,
              0, 0, box.width, box.height
            );
            return new Promise((resolve) =>
              cropCanvas.toBlob((b) => resolve(b), "image/jpeg", 0.92)
            );
          }
        }

        // No hand tracked - fall back to the full frame
        return new Promise((resolve) =>
          canvas.toBlob((b) => resolve(b), "image/jpeg", 0.92)
        );
      },
    }));

    return (
      <div className="relative w-full h-full">
        {status === "requesting" && (
          <div className="absolute inset-0 flex items-center justify-center text-neutral-400 text-sm text-center px-4">
            {modelLoading ? "Loading hand tracking model…" : "Requesting camera access…"}
          </div>
        )}
        {status === "denied" && (
          <div className="absolute inset-0 flex items-center justify-center text-red-400 text-sm text-center px-4">
            Camera access denied. Allow camera permission and reload.
          </div>
        )}
        {status === "error" && (
          <div className="absolute inset-0 flex items-center justify-center text-red-400 text-sm text-center px-4">
            Could not access camera or load hand tracking.
          </div>
        )}

        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          className={`w-full h-full object-cover ${status === "ready" ? "" : "hidden"}`}
        />
        <canvas
          ref={overlayCanvasRef}
          className={`absolute inset-0 w-full h-full object-cover ${
            status === "ready" ? "" : "hidden"
          }`}
        />
        <canvas ref={captureCanvasRef} className="hidden" />

        {status === "ready" && (
          <div
            className={`absolute top-2 left-2 px-2 py-1 rounded text-xs font-medium ${
              handDetected ? "bg-green-900/80 text-green-300" : "bg-neutral-900/80 text-neutral-400"
            }`}
          >
            {handDetected ? "Hand detected" : "No hand detected — center your hand in frame"}
          </div>
        )}
      </div>
    );
  }
);

function computeBoundingBox(
  landmarks: { x: number; y: number }[],
  videoWidth: number,
  videoHeight: number
): Box {
  let minX = Infinity, minY = Infinity, maxX = -Infinity, maxY = -Infinity;
  for (const p of landmarks) {
    const px = p.x * videoWidth;
    const py = p.y * videoHeight;
    minX = Math.min(minX, px);
    minY = Math.min(minY, py);
    maxX = Math.max(maxX, px);
    maxY = Math.max(maxY, py);
  }
  const w = maxX - minX;
  const h = maxY - minY;
  const padX = w * BOX_PADDING_RATIO;
  const padY = h * BOX_PADDING_RATIO;

  const x = Math.max(0, minX - padX);
  const y = Math.max(0, minY - padY);
  const width = Math.min(videoWidth - x, w + padX * 2);
  const height = Math.min(videoHeight - y, h + padY * 2);

  return { x, y, width, height };
}

function drawHand(
  ctx: CanvasRenderingContext2D,
  landmarks: { x: number; y: number }[],
  width: number,
  height: number
) {
  ctx.save();
  ctx.strokeStyle = "#22c55e";
  ctx.lineWidth = 2;
  ctx.fillStyle = "#22c55e";

  for (const [a, b] of HAND_CONNECTIONS) {
    const p1 = landmarks[a];
    const p2 = landmarks[b];
    ctx.beginPath();
    ctx.moveTo(p1.x * width, p1.y * height);
    ctx.lineTo(p2.x * width, p2.y * height);
    ctx.stroke();
  }
  for (const p of landmarks) {
    ctx.beginPath();
    ctx.arc(p.x * width, p.y * height, 3, 0, Math.PI * 2);
    ctx.fill();
  }

  const box = computeBoundingBox(landmarks, width, height);
  ctx.strokeStyle = "#3b82f6";
  ctx.lineWidth = 2;
  ctx.strokeRect(box.x, box.y, box.width, box.height);

  ctx.restore();
}
