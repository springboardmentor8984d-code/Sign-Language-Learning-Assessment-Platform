"use client";
// app/learn/asl/[letter]/page.tsx
//
// Detail/practice view for a single ASL alphabet letter. Shows the real
// reference image for this letter, lets the user capture a hand frame
// via HandCameraCapture, sends it to the real /api/predict/asl endpoint,
// and logs the attempt (silently no-ops if not logged in). Lets the
// learner move to the previous/next letter without going back to the
// grid.

import { useMemo, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import Link from "next/link";
import Image from "next/image";
import signsData from "@/data/signs.json";
import type { SignsMetadata, PredictResponse } from "@/lib/types";
import { predictASL, logPracticeAttempt } from "@/lib/api";
import {
  HandCameraCapture,
  type HandCameraCaptureHandle,
  type CameraStatus,
} from "@/components/HandCameraCapture";

const signs = signsData as SignsMetadata;

export default function AslLetterPage() {
  const params = useParams<{ letter: string }>();
  const router = useRouter();
  const captureRef = useRef<HandCameraCaptureHandle>(null);

  const letters = useMemo(
    () =>
      Object.values(signs)
        .filter((s) => s.type === "alphabet")
        .sort((a, b) => a.name.localeCompare(b.name)),
    []
  );

  const letterParam = params.letter;
  const sign = signs[letterParam];
  const currentIndex = letters.findIndex((s) => s.name === letterParam);
  const prevSign = currentIndex > 0 ? letters[currentIndex - 1] : null;
  const nextSign =
    currentIndex >= 0 && currentIndex < letters.length - 1
      ? letters[currentIndex + 1]
      : null;

  const [cameraStatus, setCameraStatus] = useState<CameraStatus>("idle");
  const [handDetected, setHandDetected] = useState(false);
  const [isPredicting, setIsPredicting] = useState(false);
  const [result, setResult] = useState<PredictResponse | null>(null);
  const [predictError, setPredictError] = useState<string | null>(null);

  if (!sign) {
    return (
      <main className="min-h-screen bg-neutral-950 text-neutral-100 px-6 py-10">
        <div className="max-w-md mx-auto text-center">
          <p className="text-neutral-400 mb-4">
            No sign found for &quot;{letterParam}&quot;.
          </p>
          <Link href="/learn/asl" className="text-blue-400 hover:underline">
            Back to ASL alphabet
          </Link>
        </div>
      </main>
    );
  }

  async function handleCapture() {
    setPredictError(null);
    setIsPredicting(true);
    setResult(null);
    try {
      const blob = await captureRef.current?.captureCroppedFrame();
      if (!blob) {
        setPredictError("Could not capture a frame from the camera.");
        return;
      }
      const prediction = await predictASL(blob);
      setResult(prediction);

      logPracticeAttempt({
        course: "asl_alphabet",
        item: sign.name,
        predicted: prediction.prediction,
        correct: prediction.prediction === sign.name,
        confidence: prediction.confidence,
      }).catch((err) => console.warn("Could not log practice attempt:", err));
    } catch (err) {
      console.error(err);
      setPredictError(
        err instanceof Error ? err.message : "Prediction failed - is the backend running?"
      );
    } finally {
      setIsPredicting(false);
    }
  }

  function goToLetter(name: string) {
    setResult(null);
    setPredictError(null);
    router.push(`/learn/asl/${name}`);
  }

  const isCorrect = result && result.prediction === sign.name;

  return (
    <main className="min-h-screen bg-neutral-950 text-neutral-100 px-6 py-10">
      <div className="max-w-5xl mx-auto">
        <Link href="/learn/asl" className="text-sm text-blue-400 hover:underline">
          &larr; Back to ASL alphabet
        </Link>

        <div className="flex items-center justify-between mt-4 mb-8">
          <button
            onClick={() => prevSign && goToLetter(prevSign.name)}
            disabled={!prevSign}
            className="text-sm text-neutral-400 hover:text-white disabled:opacity-30 disabled:cursor-not-allowed"
          >
            &larr; {prevSign ? prevSign.name : ""}
          </button>
          <h1 className="text-3xl font-semibold">Letter: {sign.name}</h1>
          <button
            onClick={() => nextSign && goToLetter(nextSign.name)}
            disabled={!nextSign}
            className="text-sm text-neutral-400 hover:text-white disabled:opacity-30 disabled:cursor-not-allowed"
          >
            {nextSign ? nextSign.name : ""} &rarr;
          </button>
        </div>

        <div className="grid md:grid-cols-2 gap-6">
          {/* LEFT: reference image */}
          <div className="rounded-xl border border-neutral-800 bg-neutral-900 overflow-hidden">
            <div className="px-4 py-3 border-b border-neutral-800 text-sm text-neutral-400">
              Reference sign: &quot;{sign.name}&quot;
            </div>
            <div className="relative aspect-square bg-neutral-800">
              <Image
                src={sign.reference_image}
                alt={`ASL sign for ${sign.name}`}
                fill
                className="object-cover"
                sizes="(max-width: 768px) 100vw, 50vw"
              />
            </div>
            <div className="p-4 text-center text-3xl font-bold">{sign.name}</div>
          </div>

          {/* RIGHT: webcam capture + result */}
          <div className="rounded-xl border border-neutral-800 bg-neutral-900 overflow-hidden">
            <div className="px-4 py-3 border-b border-neutral-800 text-sm text-neutral-400">
              Your camera
            </div>
            <div className="relative aspect-square bg-black">
              <HandCameraCapture
                ref={captureRef}
                onStatusChange={setCameraStatus}
                onHandDetectedChange={setHandDetected}
              />
            </div>

            <div className="p-4 space-y-3">
              <button
                onClick={handleCapture}
                disabled={cameraStatus !== "ready" || isPredicting}
                className="w-full rounded-lg bg-blue-600 hover:bg-blue-500 disabled:bg-neutral-700 disabled:cursor-not-allowed text-white font-medium py-2.5 transition-colors"
              >
                {isPredicting ? "Checking..." : "Capture & Check"}
              </button>
              <p className="text-xs text-neutral-500 text-center">
                Hold the sign for &quot;{sign.name}&quot; steady, then capture.
                {!handDetected && cameraStatus === "ready" && " No hand detected yet."}
              </p>

              {predictError && <p className="text-red-400 text-sm">{predictError}</p>}

              {result && (
                <div className="rounded-lg bg-neutral-800 p-4 space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-neutral-400">Expected</span>
                    <span className="font-semibold">{sign.name}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-neutral-400">Detected</span>
                    <span className="font-semibold">{result.prediction}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-neutral-400">Model confidence</span>
                    <span className="font-semibold">
                      {(result.confidence * 100).toFixed(1)}%
                    </span>
                  </div>
                  <div
                    className={`text-center rounded-md py-1.5 font-semibold ${
                      isCorrect ? "bg-green-900/50 text-green-400" : "bg-red-900/50 text-red-400"
                    }`}
                  >
                    {isCorrect ? "Correct" : "Not quite - try again"}
                  </div>

                  <details className="text-xs text-neutral-500 pt-1">
                    <summary className="cursor-pointer">Top predictions</summary>
                    <ul className="mt-1 space-y-0.5">
                      {result.top_predictions.map((p) => (
                        <li key={p.label} className="flex justify-between">
                          <span>{p.label}</span>
                          <span>{(p.confidence * 100).toFixed(1)}%</span>
                        </li>
                      ))}
                    </ul>
                  </details>
                </div>
              )}
            </div>
          </div>
        </div>
      </div>
    </main>
  );
}
