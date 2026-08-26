"use client";
// app/practice/wlasl/page.tsx
//
// Word-level sign practice. Only the 14 real, deployable (tested SOLID)
// glosses are selectable - excluded classes aren't offered, since
// showing them would mean confidently wrong predictions for a learner.
//
// Reference clip = a real training video for that gloss (Phase 6 prep).
// "Start Recording" -> user signs the word -> clip auto-stops -> sent
// to the REAL /api/predict/wlasl endpoint -> real result shown.

import { useRef, useState } from "react";
import wordsData from "@/data/wlasl_words.json";
import type { WlaslWordsMetadata, WlaslPredictResponse } from "@/lib/types";
import { predictWLASL, logPracticeAttempt } from "@/lib/api";
import {
  WlaslVideoRecorder,
  type WlaslVideoRecorderHandle,
  type WlaslCameraStatus,
  type RecordingState,
} from "@/components/WlaslVideoRecorder";

const words = wordsData as WlaslWordsMetadata;
const wordList = Object.values(words).sort((a, b) => a.gloss.localeCompare(b.gloss));

export default function WlaslPracticePage() {
  const [selectedGloss, setSelectedGloss] = useState(wordList[0]?.gloss ?? "");
  const recorderRef = useRef<WlaslVideoRecorderHandle>(null);

  const [cameraStatus, setCameraStatus] = useState<WlaslCameraStatus>("idle");
  const [recordingState, setRecordingState] = useState<RecordingState>("idle");
  const [result, setResult] = useState<WlaslPredictResponse | null>(null);
  const [predictError, setPredictError] = useState<string | null>(null);
  const [isPredicting, setIsPredicting] = useState(false);

  const selectedWord = words[selectedGloss];

  async function handleClipReady(blob: Blob) {
    setPredictError(null);
    setIsPredicting(true);
    setResult(null);
    try {
      const prediction = await predictWLASL(blob);
      setResult(prediction);

      // Log this real attempt (silently no-ops if not logged in)
      logPracticeAttempt({
        course: "wlasl_words",
        item: selectedGloss,
        predicted: prediction.prediction,
        correct: prediction.prediction === selectedGloss,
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

  function handleSelectWord(gloss: string) {
    setSelectedGloss(gloss);
    setResult(null);
    setPredictError(null);
  }

  if (wordList.length === 0) {
    return (
      <main className="min-h-screen bg-neutral-950 text-neutral-100 px-6 py-10">
        <p>No deployable WLASL words found. Run generate_wlasl_reference_videos.py first.</p>
      </main>
    );
  }

  const isCorrect = result && result.prediction === selectedGloss;

  return (
    <main className="min-h-screen bg-neutral-950 text-neutral-100 px-6 py-10">
      <div className="max-w-5xl mx-auto">
        <h1 className="text-3xl font-semibold mb-1">Practice: Word Signs (WLASL)</h1>
        <p className="text-neutral-400 mb-6">
          {wordList.length} words available &middot; only signs the model tested reliably on are shown
        </p>

        {/* Word picker */}
        <div className="flex flex-wrap gap-2 mb-6">
          {wordList.map((w) => (
            <button
              key={w.gloss}
              onClick={() => handleSelectWord(w.gloss)}
              className={`px-3 py-1.5 rounded-full text-sm font-medium border transition-colors ${
                w.gloss === selectedGloss
                  ? "bg-blue-600 border-blue-600 text-white"
                  : "border-neutral-700 text-neutral-300 hover:border-neutral-500"
              }`}
            >
              {w.gloss}
            </button>
          ))}
        </div>

        <div className="grid md:grid-cols-2 gap-6">
          {/* LEFT: reference video */}
          <div className="rounded-xl border border-neutral-800 bg-neutral-900 overflow-hidden">
            <div className="px-4 py-3 border-b border-neutral-800 text-sm text-neutral-400">
              Reference sign: &quot;{selectedGloss}&quot;
            </div>
            <div className="relative aspect-square bg-black">
              {selectedWord && (
                <video
                  key={selectedWord.gloss}
                  src={selectedWord.reference_video}
                  autoPlay
                  loop
                  muted
                  playsInline
                  className="w-full h-full object-contain"
                />
              )}
            </div>
            <div className="p-4 text-center text-3xl font-bold">{selectedGloss}</div>
          </div>

          {/* RIGHT: webcam recorder + result */}
          <div className="rounded-xl border border-neutral-800 bg-neutral-900 overflow-hidden">
            <div className="px-4 py-3 border-b border-neutral-800 text-sm text-neutral-400">
              Your camera
            </div>
            <div className="relative aspect-square bg-black">
              <WlaslVideoRecorder
                ref={recorderRef}
                onStatusChange={setCameraStatus}
                onRecordingStateChange={setRecordingState}
                onClipReady={handleClipReady}
              />
            </div>

            <div className="p-4 space-y-3">
              <button
                onClick={() => recorderRef.current?.startRecording()}
                disabled={cameraStatus !== "ready" || recordingState !== "idle" || isPredicting}
                className="w-full rounded-lg bg-blue-600 hover:bg-blue-500 disabled:bg-neutral-700 disabled:cursor-not-allowed text-white font-medium py-2.5 transition-colors"
              >
                {recordingState === "recording"
                  ? "Recording…"
                  : isPredicting
                  ? "Checking…"
                  : "Start Recording (4s)"}
              </button>
              <p className="text-xs text-neutral-500 text-center">
                Sign &quot;{selectedGloss}&quot; as soon as recording starts - it auto-stops after 4 seconds.
              </p>

              {predictError && <p className="text-red-400 text-sm">{predictError}</p>}

              {result && (
                <div className="rounded-lg bg-neutral-800 p-4 space-y-2">
                  <div className="flex justify-between text-sm">
                    <span className="text-neutral-400">Expected</span>
                    <span className="font-semibold">{selectedGloss}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-neutral-400">Detected</span>
                    <span className="font-semibold">{result.prediction}</span>
                  </div>
                  <div className="flex justify-between text-sm">
                    <span className="text-neutral-400">Model confidence</span>
                    <span className="font-semibold">{(result.confidence * 100).toFixed(1)}%</span>
                  </div>
                  <div className="flex justify-between text-xs text-neutral-500">
                    <span>Hand/pose tracked</span>
                    <span>{result.pose_detected ? "yes" : "no - try repositioning"}</span>
                  </div>
                  <div
                    className={`text-center rounded-md py-1.5 font-semibold ${
                      isCorrect ? "bg-green-900/50 text-green-400" : "bg-red-900/50 text-red-400"
                    }`}
                  >
                    {isCorrect ? "Correct ✓" : "Not quite - try again"}
                  </div>

                  <details className="text-xs text-neutral-500 pt-1">
                    <summary className="cursor-pointer">Top predictions</summary>
                    <ul className="mt-1 space-y-0.5">
                      {result.top_predictions.map((p) => (
                        <li key={p.gloss} className="flex justify-between">
                          <span>
                            {p.gloss} {!p.deployable && <em className="text-neutral-600">(not deployable)</em>}
                          </span>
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