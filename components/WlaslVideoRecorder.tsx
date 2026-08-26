"use client";
// components/WlaslVideoRecorder.tsx
//
// Live webcam preview + a real MediaRecorder-based clip recorder.
// Click "Start Recording", sign the word, click "Stop & Check" (or it
// auto-stops after MAX_DURATION_MS). Produces a real video/webm Blob
// that gets sent to /api/predict/wlasl - no synthetic data.

import {
  forwardRef,
  useEffect,
  useImperativeHandle,
  useRef,
  useState,
} from "react";

export type WlaslCameraStatus = "idle" | "requesting" | "ready" | "denied" | "error";
export type RecordingState = "idle" | "recording" | "processing";

export interface WlaslVideoRecorderHandle {
  startRecording: () => void;
  stopRecording: () => void;
}

interface Props {
  onStatusChange?: (status: WlaslCameraStatus) => void;
  onRecordingStateChange?: (state: RecordingState) => void;
  onClipReady: (blob: Blob) => void;
}

const MAX_DURATION_MS = 4000; // auto-stop after 4s so clips stay comparable to training data length

export const WlaslVideoRecorder = forwardRef<WlaslVideoRecorderHandle, Props>(
  function WlaslVideoRecorder({ onStatusChange, onRecordingStateChange, onClipReady }, ref) {
    const videoRef = useRef<HTMLVideoElement>(null);
    const streamRef = useRef<MediaStream | null>(null);
    const recorderRef = useRef<MediaRecorder | null>(null);
    const chunksRef = useRef<Blob[]>([]);
    const autoStopTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

    const [status, setStatus] = useState<WlaslCameraStatus>("idle");
    const [recordingState, setRecordingState] = useState<RecordingState>("idle");
    const [elapsedMs, setElapsedMs] = useState(0);

    const updateStatus = (s: WlaslCameraStatus) => {
      setStatus(s);
      onStatusChange?.(s);
    };
    const updateRecordingState = (s: RecordingState) => {
      setRecordingState(s);
      onRecordingStateChange?.(s);
    };

    useEffect(() => {
      let cancelled = false;

      async function setup() {
        updateStatus("requesting");
        try {
          const stream = await navigator.mediaDevices.getUserMedia({
            video: { width: 480, height: 480 },
            audio: false,
          });
          if (cancelled) {
            stream.getTracks().forEach((t) => t.stop());
            return;
          }
          streamRef.current = stream;
          if (videoRef.current) {
            videoRef.current.srcObject = stream;
            await videoRef.current.play();
          }
          updateStatus("ready");
        } catch (err) {
          console.error("Camera setup failed:", err);
          updateStatus((err as DOMException)?.name === "NotAllowedError" ? "denied" : "error");
        }
      }

      setup();
      return () => {
        cancelled = true;
        if (autoStopTimerRef.current) clearTimeout(autoStopTimerRef.current);
        streamRef.current?.getTracks().forEach((t) => t.stop());
      };
    }, []);

    function startRecording() {
      if (!streamRef.current || recordingState !== "idle") return;
      chunksRef.current = [];

      const mimeType = MediaRecorder.isTypeSupported("video/webm;codecs=vp9")
        ? "video/webm;codecs=vp9"
        : "video/webm";
      const recorder = new MediaRecorder(streamRef.current, { mimeType });

      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data);
      };
      recorder.onstop = () => {
        updateRecordingState("processing");
        const blob = new Blob(chunksRef.current, { type: mimeType });
        onClipReady(blob);
        updateRecordingState("idle");
        setElapsedMs(0);
      };

      recorderRef.current = recorder;
      recorder.start();
      updateRecordingState("recording");

      const startTime = Date.now();
      const tick = () => {
        setElapsedMs(Date.now() - startTime);
      };
      const interval = setInterval(tick, 100);

      autoStopTimerRef.current = setTimeout(() => {
        clearInterval(interval);
        stopRecording();
      }, MAX_DURATION_MS);
    }

    function stopRecording() {
      if (autoStopTimerRef.current) {
        clearTimeout(autoStopTimerRef.current);
        autoStopTimerRef.current = null;
      }
      if (recorderRef.current && recorderRef.current.state !== "inactive") {
        recorderRef.current.stop();
      }
    }

    useImperativeHandle(ref, () => ({ startRecording, stopRecording }));

    return (
      <div className="relative w-full h-full">
        {status === "requesting" && (
          <div className="absolute inset-0 flex items-center justify-center text-neutral-400 text-sm text-center px-4">
            Requesting camera access…
          </div>
        )}
        {status === "denied" && (
          <div className="absolute inset-0 flex items-center justify-center text-red-400 text-sm text-center px-4">
            Camera access denied. Allow camera permission and reload.
          </div>
        )}
        {status === "error" && (
          <div className="absolute inset-0 flex items-center justify-center text-red-400 text-sm text-center px-4">
            Could not access camera.
          </div>
        )}

        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          className={`w-full h-full object-cover ${status === "ready" ? "" : "hidden"}`}
        />

        {recordingState === "recording" && (
          <div className="absolute top-2 left-2 flex items-center gap-2 bg-red-900/80 text-red-200 px-2 py-1 rounded text-xs font-medium">
            <span className="w-2 h-2 rounded-full bg-red-400 animate-pulse" />
            Recording {(elapsedMs / 1000).toFixed(1)}s / {(MAX_DURATION_MS / 1000).toFixed(1)}s
          </div>
        )}
        {recordingState === "processing" && (
          <div className="absolute top-2 left-2 bg-neutral-900/80 text-neutral-300 px-2 py-1 rounded text-xs">
            Processing clip…
          </div>
        )}
      </div>
    );
  }
);
