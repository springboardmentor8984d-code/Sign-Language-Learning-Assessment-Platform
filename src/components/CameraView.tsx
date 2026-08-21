import React, { useRef, useEffect, useState, useCallback } from 'react';
import { 
  Camera, CameraOff, Play, RefreshCw, Sparkles, Activity, Sun, Moon, Zap, Sliders, Eye, AlertTriangle, CheckCircle2, Hand, Power
} from 'lucide-react';
import { Sign, AssessmentResult } from '../types';
import { evaluateLandmarksLocally } from '../services/api';
import { useLighting, CameraLightingMode } from '../context/LightingContext';
import { 
  MediaPipeHandTracker, 
  analyzeHandGeometry, 
  NormalizedLandmark 
} from '../services/handDetector';

interface CameraViewProps {
  currentSign: Sign;
  onAssessmentComplete: (result: AssessmentResult) => void;
  onLiveEvaluationChange?: (liveResult: AssessmentResult | null, liveAccuracy: number, handDetected: boolean) => void;
  isAssessmentMode?: boolean;
}

export const CameraView: React.FC<CameraViewProps> = ({ 
  currentSign, 
  onAssessmentComplete,
  onLiveEvaluationChange,
  isAssessmentMode = false 
}) => {
  const { cameraLighting, setCameraLighting } = useLighting();
  const videoRef = useRef<HTMLVideoElement | null>(null);
  const canvasRef = useRef<HTMLCanvasElement | null>(null);
  const activeStreamRef = useRef<MediaStream | null>(null);
  const trackerRef = useRef<MediaPipeHandTracker | null>(null);

  const [cameraActive, setCameraActive] = useState<boolean>(false);
  const [cameraEnabled, setCameraEnabled] = useState<boolean>(true);
  const [cameraError, setCameraError] = useState<string | null>(null);
  const [isRecording, setIsRecording] = useState<boolean>(false);
  const [countdown, setCountdown] = useState<number | null>(null);
  const [fps, setFps] = useState<number>(30);
  const [liveAccuracy, setLiveAccuracy] = useState<number>(0);
  const [predictedSign, setPredictedSign] = useState<string>('');
  const [predictedConfidence, setPredictedConfidence] = useState<number>(0);
  const [fingerSummary, setFingerSummary] = useState<{ thumb: string; index: string; middle: string; ring: string; pinky: string } | null>(null);
  const [handDetected, setHandDetected] = useState<boolean>(false);
  const [showLightingMenu, setShowLightingMenu] = useState<boolean>(false);
  const [engineStatus, setEngineStatus] = useState<string>('Initializing AI Model...');
  const [flashEffect, setFlashEffect] = useState<boolean>(false);

  // Store latest detected real landmarks in ref for capture access
  const latestLandmarksRef = useRef<NormalizedLandmark[] | null>(null);
  const lastValidLandmarksRef = useRef<NormalizedLandmark[] | null>(null);
  const latestAllHandsRef = useRef<NormalizedLandmark[][]>([]);

  // Initialize MediaPipe vision detector
  useEffect(() => {
    let isMounted = true;
    const tracker = new MediaPipeHandTracker();
    trackerRef.current = tracker;

    tracker.onResults((primaryHand, allHands) => {
      if (!isMounted) return;
      latestLandmarksRef.current = primaryHand;
      latestAllHandsRef.current = allHands;
      if (primaryHand && primaryHand.length > 0) {
        lastValidLandmarksRef.current = primaryHand;
      }
    });

    tracker.initialize().then((success) => {
      if (isMounted) {
        setEngineStatus(success ? 'MediaPipe AI Active' : 'Model Ready');
      }
    });

    return () => {
      isMounted = false;
      tracker.close();
      trackerRef.current = null;
    };
  }, []);

  const stopCameraStream = useCallback(() => {
    if (activeStreamRef.current) {
      activeStreamRef.current.getTracks().forEach(track => track.stop());
      activeStreamRef.current = null;
    }
    if (videoRef.current) {
      try {
        videoRef.current.pause();
      } catch {}
      videoRef.current.srcObject = null;
    }
    setCameraActive(false);
    setHandDetected(false);
    setLiveAccuracy(0);
    setPredictedSign('');
    setPredictedConfidence(0);
    setFingerSummary(null);
    latestLandmarksRef.current = null;
    latestAllHandsRef.current = [];
    if (canvasRef.current) {
      const ctx = canvasRef.current.getContext('2d');
      if (ctx) {
        ctx.clearRect(0, 0, canvasRef.current.width, canvasRef.current.height);
      }
    }
  }, []);

  const startCameraStream = useCallback(async () => {
    try {
      setCameraError(null);
      if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        setCameraError("Camera access unavailable in this environment.");
        setCameraActive(false);
        return;
      }

      const stream = await navigator.mediaDevices.getUserMedia({
        video: { 
          width: { ideal: 640 }, 
          height: { ideal: 480 }, 
          facingMode: 'user' 
        }
      });

      activeStreamRef.current = stream;

      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        videoRef.current.onloadedmetadata = () => {
          if (videoRef.current) {
            const playPromise = videoRef.current.play();
            if (playPromise !== undefined) {
              playPromise.catch((err) => {
                if (err.name !== 'AbortError' && err.name !== 'NotAllowedError') {
                  console.warn("Video play notice:", err);
                }
              });
            }
          }
        };
        setCameraActive(true);
      }
    } catch (err: any) {
      console.warn("Camera access fallback:", err);
      setCameraError("Webcam permission denied or camera unavailable. Please allow camera permissions.");
      setCameraActive(false);
    }
  }, []);

  // Manage start/stop lifecycle based on cameraEnabled state
  useEffect(() => {
    if (cameraEnabled) {
      startCameraStream();
    } else {
      stopCameraStream();
    }

    return () => {
      stopCameraStream();
    };
  }, [cameraEnabled, startCameraStream, stopCameraStream]);

  // Compute CSS filter string based on current camera lighting mode
  const getVideoFilterStyle = () => {
    switch (cameraLighting) {
      case 'boost':
        return 'brightness(1.35) contrast(1.2) saturate(1.1)';
      case 'studio':
        return 'brightness(1.15) contrast(1.3) saturate(1.25) drop-shadow(0 0 10px rgba(45,212,191,0.2))';
      case 'night':
        return 'brightness(1.6) contrast(1.4) saturate(0.85)';
      case 'high-contrast':
        return 'contrast(1.7) brightness(1.2) grayscale(0.25)';
      case 'normal':
      default:
        return 'none';
    }
  };

  // Real-time Canvas Rendering & Live Hand Tracking Loop
  useEffect(() => {
    let animFrame: number;
    let frameCount = 0;
    let fpsTimer = performance.now();
    let lastInferenceTime = 0;
    let lastLiveNotifyTime = 0;
    let smoothedLandmarks: NormalizedLandmark[] | null = null;

    const renderLoop = () => {
      const now = performance.now();
      frameCount++;
      if (now - fpsTimer >= 1000) {
        setFps(Math.round((frameCount * 1000) / (now - fpsTimer)));
        frameCount = 0;
        fpsTimer = now;
      }

      const canvas = canvasRef.current;
      const video = videoRef.current;
      const tracker = trackerRef.current;

      if (canvas && video && video.readyState >= 2 && video.videoWidth > 0) {
        const ctx = canvas.getContext('2d');
        if (ctx) {
          if (canvas.width !== video.videoWidth || canvas.height !== video.videoHeight) {
            canvas.width = video.videoWidth || 640;
            canvas.height = video.videoHeight || 480;
          }

          // Send camera frame to MediaPipe model at smooth ~30 FPS
          if (tracker && now - lastInferenceTime >= 30) {
            lastInferenceTime = now;
            tracker.detectFrame(video, now);
          }

          const rawPrimaryHand = latestLandmarksRef.current;
          const allHands = latestAllHandsRef.current;

          // Apply EMA smoothing to the detected hand landmarks for jitter-free skeleton rendering
          if (rawPrimaryHand && rawPrimaryHand.length === 21) {
            if (!smoothedLandmarks || smoothedLandmarks.length !== 21) {
              smoothedLandmarks = rawPrimaryHand;
            } else {
              const alpha = 0.65;
              smoothedLandmarks = rawPrimaryHand.map((p, i) => ({
                x: smoothedLandmarks![i].x * (1 - alpha) + p.x * alpha,
                y: smoothedLandmarks![i].y * (1 - alpha) + p.y * alpha,
                z: (smoothedLandmarks![i].z || 0) * (1 - alpha) + (p.z || 0) * alpha
              }));
            }
          } else {
            smoothedLandmarks = null;
          }

          ctx.clearRect(0, 0, canvas.width, canvas.height);

          // If a hand is genuinely detected by MediaPipe
          if (smoothedLandmarks && smoothedLandmarks.length === 21) {
            setHandDetected(true);

            // Official 21-point MediaPipe Hand Bone Connections
            const bones = [
              [0, 1], [1, 2], [2, 3], [3, 4],       // Thumb
              [0, 5], [5, 6], [6, 7], [7, 8],       // Index
              [0, 9], [9, 10], [10, 11], [11, 12],  // Middle
              [0, 13], [13, 14], [14, 15], [15, 16],// Ring
              [0, 17], [17, 18], [18, 19], [19, 20],// Pinky
              [5, 9], [9, 13], [13, 17]             // Palm base
            ];

            const handsToRender = allHands.length > 0 ? allHands : [smoothedLandmarks];

            handsToRender.forEach((handLm, handIdx) => {
              const activePoints = handIdx === 0 ? smoothedLandmarks! : handLm;
              const pixelPoints = activePoints.map(p => ({
                x: p.x * canvas.width,
                y: p.y * canvas.height
              }));

              // Draw skeletal connecting lines
              ctx.save();
              ctx.strokeStyle = handIdx === 0 
                ? (isRecording ? '#f59e0b' : '#2dd4bf')
                : '#38bdf8';
              ctx.lineWidth = cameraLighting === 'high-contrast' ? 4.5 : 3.0;
              ctx.lineCap = 'round';
              ctx.lineJoin = 'round';

              bones.forEach(([i, j]) => {
                ctx.beginPath();
                ctx.moveTo(pixelPoints[i].x, pixelPoints[i].y);
                ctx.lineTo(pixelPoints[j].x, pixelPoints[j].y);
                ctx.stroke();
              });

              // Draw landmark joint points
              pixelPoints.forEach((p, idx) => {
                ctx.beginPath();
                const isTip = idx === 4 || idx === 8 || idx === 12 || idx === 16 || idx === 20;
                const isWrist = idx === 0;
                const radius = isWrist ? 7 : (isTip ? 5.5 : 4);
                ctx.arc(p.x, p.y, radius, 0, Math.PI * 2);

                if (isWrist) {
                  ctx.fillStyle = '#f59e0b';
                } else if (isTip) {
                  ctx.fillStyle = '#10b981';
                } else {
                  ctx.fillStyle = '#38bdf8';
                }
                ctx.fill();
                ctx.strokeStyle = '#0f172a';
                ctx.lineWidth = 1.5;
                ctx.stroke();
              });
              ctx.restore();
            });

            // Calculate live accuracy on real hand posture vs target sign
            const liveEval = evaluateLandmarksLocally(currentSign.name, smoothedLandmarks, 1.5);
            setLiveAccuracy(liveEval.metrics.overall_sign_accuracy);
            if (liveEval.predicted_sign) {
              setPredictedSign(liveEval.predicted_sign);
              setPredictedConfidence(liveEval.predicted_confidence || liveEval.metrics.overall_sign_accuracy);
            }

            try {
              const geom = analyzeHandGeometry(smoothedLandmarks);
              setFingerSummary({
                thumb: geom.thumb.isExtended ? 'Extended' : geom.thumb.isUpright ? 'Upright' : 'Tucked',
                index: geom.index.isExtended ? 'Extended' : geom.index.isCupped ? 'Curved' : 'Curled',
                middle: geom.middle.isExtended ? 'Extended' : geom.middle.isCupped ? 'Curved' : 'Curled',
                ring: geom.ring.isExtended ? 'Extended' : geom.ring.isCupped ? 'Curved' : 'Curled',
                pinky: geom.pinky.isExtended ? 'Extended' : geom.pinky.isCupped ? 'Curved' : 'Curled'
              });
            } catch {}

            if (onLiveEvaluationChange && now - lastLiveNotifyTime > 100) {
              lastLiveNotifyTime = now;
              onLiveEvaluationChange(liveEval, liveEval.metrics.overall_sign_accuracy, true);
            }
          } else {
            // No hand detected in frame: clear canvas and reset state completely
            ctx.clearRect(0, 0, canvas.width, canvas.height);
            setHandDetected(false);
            setLiveAccuracy(0);
            setPredictedSign('');
            setPredictedConfidence(0);
            setFingerSummary(null);
            if (onLiveEvaluationChange && now - lastLiveNotifyTime > 150) {
              lastLiveNotifyTime = now;
              onLiveEvaluationChange(null, 0, false);
            }
          }
        }
      }

      animFrame = requestAnimationFrame(renderLoop);
    };

    animFrame = requestAnimationFrame(renderLoop);
    return () => cancelAnimationFrame(animFrame);
  }, [currentSign, isRecording, cameraLighting, onLiveEvaluationChange]);

  // Instant Capture without countdown
  const handleInstantCapture = useCallback(() => {
    if (isRecording || !cameraActive) return;
    const capturedLandmarks = latestLandmarksRef.current || lastValidLandmarksRef.current;
    const evalResult = evaluateLandmarksLocally(
      currentSign.name, 
      capturedLandmarks || [], 
      2.0
    );
    setFlashEffect(true);
    setTimeout(() => setFlashEffect(false), 350);
    onAssessmentComplete(evalResult);
  }, [currentSign, isRecording, cameraActive, onAssessmentComplete]);

  // Initiate Practice / Assessment Capture Sequence with REAL detected hand
  const handleStartCapture = useCallback(() => {
    setIsRecording(true);
    setCountdown(3);

    const timer = setInterval(() => {
      setCountdown(prev => {
        if (prev === 1) {
          clearInterval(timer);
          setTimeout(() => {
            const capturedLandmarks = latestLandmarksRef.current || lastValidLandmarksRef.current;
            const evalResult = evaluateLandmarksLocally(
              currentSign.name, 
              capturedLandmarks || [], 
              2.0
            );
            setFlashEffect(true);
            setTimeout(() => setFlashEffect(false), 350);
            setIsRecording(false);
            setCountdown(null);
            onAssessmentComplete(evalResult);
          }, 350);
          return null;
        }
        return prev ? prev - 1 : null;
      });
    }, 1000);
  }, [currentSign, onAssessmentComplete]);

  const lightingPresets: { mode: CameraLightingMode; label: string; icon: any; desc: string }[] = [
    { mode: 'boost', label: 'AI Light Boost', icon: Sun, desc: 'Auto-boosts exposure & edge sharpness' },
    { mode: 'studio', label: 'Studio Warmth', icon: Zap, desc: 'High saturation & ambient fill' },
    { mode: 'night', label: 'Low-Light / Night', icon: Moon, desc: 'Maximum brightness for dark rooms' },
    { mode: 'high-contrast', label: 'High Contrast', icon: Eye, desc: 'Bold joints & thick skeletal lines' },
    { mode: 'normal', label: 'Standard / Raw', icon: Sliders, desc: 'Unfiltered native camera feed' }
  ];

  return (
    <div className="relative rounded-2xl overflow-hidden bg-slate-950 border border-slate-800 shadow-2xl">
      
      {/* Video & Canvas Stage */}
      <div className="relative aspect-video w-full flex items-center justify-center bg-slate-950 overflow-hidden">
        
        {/* Real HTML5 Webcam Video with lighting filter applied */}
        <video
          ref={videoRef}
          autoPlay
          playsInline
          muted
          style={{ filter: getVideoFilterStyle() }}
          className="absolute inset-0 w-full h-full object-cover -scale-x-100 opacity-80 transition-all duration-300"
        />

        {/* Real-time Computer Vision Landmark Canvas - exact CSS lock with video */}
        <canvas
          ref={canvasRef}
          className="absolute inset-0 w-full h-full object-cover -scale-x-100 pointer-events-none"
        />

        {/* Camera Error / Warning Overlay if camera blocked */}
        {cameraError && (
          <div className="absolute inset-0 bg-slate-950/90 flex flex-col items-center justify-center p-6 text-center z-30">
            <AlertTriangle className="w-12 h-12 text-amber-400 mb-3" />
            <h3 className="text-lg font-bold text-white mb-1">Camera Access Required</h3>
            <p className="text-xs text-slate-400 max-w-sm">{cameraError}</p>
          </div>
        )}

        {/* Camera Off / Paused Overlay */}
        {!cameraEnabled && !cameraError && (
          <div className="absolute inset-0 bg-slate-950/95 flex flex-col items-center justify-center p-6 text-center z-25">
            <div className="w-16 h-16 rounded-2xl bg-slate-900 border border-slate-800 flex items-center justify-center mb-4 text-slate-500 shadow-xl">
              <CameraOff className="w-8 h-8 text-slate-400" />
            </div>
            <h3 className="text-lg font-bold text-white mb-1">Webcam Is Stopped</h3>
            <p className="text-xs text-slate-400 max-w-xs mb-5">
              The camera feed and background tracking have been paused to protect your privacy and save power.
            </p>
            <button
              id="camera-resume-btn"
              onClick={() => setCameraEnabled(true)}
              className="px-5 py-2.5 bg-teal-500 hover:bg-teal-400 text-slate-950 font-bold text-xs rounded-xl flex items-center space-x-2 transition shadow-lg shadow-teal-500/20 active:scale-95"
            >
              <Play className="w-4 h-4 fill-current" />
              <span>Start Camera</span>
            </button>
          </div>
        )}

        {/* Top Overlay: Detection Status & Lighting Mode Toggle */}
        <div className="absolute top-4 left-4 right-4 flex items-center justify-between z-20">
          <div className="flex items-center space-x-2 bg-slate-900/85 backdrop-blur px-3 py-1.5 rounded-xl border border-slate-700/60 text-xs font-mono">
            {cameraEnabled ? (
              <>
                <span className={`w-2.5 h-2.5 rounded-full ${handDetected ? 'bg-emerald-400 animate-ping' : 'bg-amber-400'}`} />
                <span className={handDetected ? 'text-emerald-400 font-bold' : 'text-amber-400 font-bold'}>
                  {handDetected ? 'HAND DETECTED' : 'WAITING FOR HAND'}
                </span>
                <span className="text-slate-500">|</span>
                <span className="text-slate-300">{fps} FPS</span>
                <span className="text-slate-500 hidden sm:inline">|</span>
                <span className="text-teal-300 hidden sm:inline">{engineStatus}</span>
              </>
            ) : (
              <>
                <span className="w-2.5 h-2.5 rounded-full bg-rose-500" />
                <span className="text-rose-400 font-bold">CAMERA STOPPED</span>
              </>
            )}
          </div>

          <div className="flex items-center space-x-2">
            {/* Toggle Stop / Start Camera Button */}
            <button
              id="camera-toggle-power-btn"
              onClick={() => setCameraEnabled(prev => !prev)}
              className={`flex items-center space-x-1.5 px-3 py-1.5 rounded-xl border text-xs font-semibold backdrop-blur transition ${
                cameraEnabled
                  ? 'bg-rose-500/15 hover:bg-rose-500/25 text-rose-300 border-rose-500/40 hover:border-rose-500/60'
                  : 'bg-emerald-500/20 hover:bg-emerald-500/30 text-emerald-300 border-emerald-500/40'
              }`}
              title={cameraEnabled ? 'Stop Webcam' : 'Start Webcam'}
            >
              {cameraEnabled ? (
                <>
                  <CameraOff className="w-3.5 h-3.5 text-rose-400" />
                  <span className="hidden sm:inline">Stop Camera</span>
                </>
              ) : (
                <>
                  <Play className="w-3.5 h-3.5 fill-current text-emerald-400" />
                  <span className="hidden sm:inline">Start Camera</span>
                </>
              )}
            </button>

            {/* Quick Lighting Mode Selector */}
            {cameraEnabled && (
              <div className="relative">
                <button
                  id="camera-lighting-mode-toggle"
                  onClick={() => setShowLightingMenu(!showLightingMenu)}
                  className="flex items-center space-x-1.5 bg-slate-900/90 hover:bg-slate-800 backdrop-blur px-3 py-1.5 rounded-xl border border-slate-700/80 text-xs text-amber-300 font-semibold transition"
                  title="Adjust Camera Lighting Mode"
                >
                  <Sun className="w-3.5 h-3.5 text-amber-400" />
                  <span className="capitalize hidden sm:inline">Lighting: {cameraLighting}</span>
                </button>

                {/* Lighting Menu Popover */}
                {showLightingMenu && (
                  <div className="absolute right-0 mt-2 w-60 bg-slate-900 border border-slate-800 rounded-xl shadow-2xl p-2 z-50">
                    <div className="px-2.5 py-1.5 border-b border-slate-800 mb-1 flex items-center justify-between">
                      <span className="text-xs font-bold text-slate-200">Camera Lighting Modes</span>
                      <span className="text-[10px] text-teal-400 font-mono">Real-Time</span>
                    </div>
                    <div className="space-y-1">
                      {lightingPresets.map(preset => (
                        <button
                          key={preset.mode}
                          onClick={() => {
                            setCameraLighting(preset.mode);
                            setShowLightingMenu(false);
                          }}
                          className={`w-full text-left px-2.5 py-1.5 rounded-lg flex items-start space-x-2.5 transition text-xs ${
                            cameraLighting === preset.mode
                              ? 'bg-teal-500/20 text-teal-300 border border-teal-500/40'
                              : 'text-slate-300 hover:bg-slate-800'
                          }`}
                        >
                          <preset.icon className="w-4 h-4 mt-0.5 shrink-0 text-amber-400" />
                          <div>
                            <div className="font-semibold">{preset.label}</div>
                            <div className="text-[10px] text-slate-400">{preset.desc}</div>
                          </div>
                        </button>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>

        {/* Live Match Accuracy & AI Prediction HUD */}
        {cameraEnabled && handDetected && (
          <div className="absolute top-16 left-4 z-20 space-y-2 max-w-sm">
            {/* Target vs Accuracy Card */}
            <div className={`backdrop-blur border px-3.5 py-2 rounded-xl shadow-xl flex items-center space-x-3 transition-colors ${
              liveAccuracy >= 70
                ? 'bg-slate-900/90 border-emerald-500/50 shadow-emerald-950/40'
                : 'bg-slate-900/90 border-slate-700/80 shadow-slate-950/40'
            }`}>
              <div className="flex flex-col">
                <div className="flex items-center space-x-2">
                  <span className="text-[10px] uppercase font-mono tracking-wider text-teal-400 font-bold">
                    Target: Sign '{currentSign.name}'
                  </span>
                  {predictedSign && (
                    <span className="text-[10px] font-mono px-1.5 py-0.2 rounded bg-slate-800 text-slate-300 border border-slate-700">
                      AI: {predictedSign}
                    </span>
                  )}
                </div>
                <div className="flex items-center space-x-2 mt-0.5">
                  <span className="text-lg font-black font-mono text-white">
                    {liveAccuracy}%
                  </span>
                  <div className="w-20 h-2 bg-slate-800 rounded-full overflow-hidden">
                    <div 
                      className={`h-full transition-all duration-150 ${
                        liveAccuracy >= 75 ? 'bg-emerald-400' : liveAccuracy >= 50 ? 'bg-amber-400' : 'bg-rose-400'
                      }`}
                      style={{ width: `${liveAccuracy}%` }}
                    />
                  </div>
                  <span className={`text-[10px] font-bold uppercase tracking-wider ${
                    liveAccuracy >= 75 ? 'text-emerald-400' : liveAccuracy >= 50 ? 'text-amber-400' : 'text-rose-400'
                  }`}>
                    {liveAccuracy >= 75 ? 'Matching' : liveAccuracy >= 50 ? 'Close' : 'Adjust'}
                  </span>
                </div>
              </div>
            </div>

            {/* Real-time Anatomical Finger Status Chips */}
            {fingerSummary && (
              <div className="hidden sm:flex items-center space-x-1.5 bg-slate-900/85 backdrop-blur px-2.5 py-1.5 rounded-xl border border-slate-800/80 text-[10px] font-mono">
                <span className="text-slate-400 mr-1">Fingers:</span>
                <span className={`px-1.5 py-0.5 rounded border ${
                  fingerSummary.thumb === 'Upright' ? 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30' :
                  fingerSummary.thumb === 'Extended' ? 'bg-sky-500/20 text-sky-300 border-sky-500/30' :
                  'bg-slate-800 text-slate-400 border-slate-700'
                }`}>
                  T:{fingerSummary.thumb}
                </span>
                <span className={`px-1.5 py-0.5 rounded border ${
                  fingerSummary.index === 'Extended' ? 'bg-sky-500/20 text-sky-300 border-sky-500/30' :
                  fingerSummary.index === 'Curved' ? 'bg-amber-500/20 text-amber-300 border-amber-500/30' :
                  'bg-slate-800 text-slate-400 border-slate-700'
                }`}>
                  I:{fingerSummary.index}
                </span>
                <span className={`px-1.5 py-0.5 rounded border ${
                  fingerSummary.middle === 'Extended' ? 'bg-sky-500/20 text-sky-300 border-sky-500/30' :
                  fingerSummary.middle === 'Curved' ? 'bg-amber-500/20 text-amber-300 border-amber-500/30' :
                  'bg-slate-800 text-slate-400 border-slate-700'
                }`}>
                  M:{fingerSummary.middle}
                </span>
                <span className={`px-1.5 py-0.5 rounded border ${
                  fingerSummary.ring === 'Extended' ? 'bg-sky-500/20 text-sky-300 border-sky-500/30' :
                  fingerSummary.ring === 'Curved' ? 'bg-amber-500/20 text-amber-300 border-amber-500/30' :
                  'bg-slate-800 text-slate-400 border-slate-700'
                }`}>
                  R:{fingerSummary.ring}
                </span>
                <span className={`px-1.5 py-0.5 rounded border ${
                  fingerSummary.pinky === 'Extended' ? 'bg-sky-500/20 text-sky-300 border-sky-500/30' :
                  fingerSummary.pinky === 'Curved' ? 'bg-amber-500/20 text-amber-300 border-amber-500/30' :
                  'bg-slate-800 text-slate-400 border-slate-700'
                }`}>
                  P:{fingerSummary.pinky}
                </span>
              </div>
            )}
          </div>
        )}

        {/* Shutter Flash Effect Overlay */}
        {flashEffect && (
          <div className="absolute inset-0 bg-white/70 pointer-events-none z-50 animate-out fade-out duration-300" />
        )}

        {/* Countdown Flash during capture */}
        {countdown !== null && (
          <div className="absolute inset-0 bg-slate-950/70 backdrop-blur-sm flex flex-col items-center justify-center z-40 animate-in fade-in duration-200">
            <div className="text-8xl font-black text-amber-400 font-mono animate-bounce drop-shadow-[0_0_25px_rgba(251,191,36,0.6)]">
              {countdown}
            </div>
            <p className="text-white text-sm font-semibold tracking-wider uppercase mt-4">
              Hold the sign steady...
            </p>
          </div>
        )}

        {/* Bottom Bar: Action Triggers */}
        {cameraEnabled && (
          <div className="absolute bottom-4 left-4 right-4 flex flex-wrap items-center justify-between gap-2 z-20">
            <div className="bg-slate-900/90 backdrop-blur px-3 py-1.5 rounded-xl border border-slate-700/60 text-xs text-slate-300 flex items-center space-x-2">
              <Sparkles className="w-3.5 h-3.5 text-amber-400" />
              <span>Target: <strong className="text-white">Sign '{currentSign.name}'</strong></span>
            </div>

            <div className="flex items-center space-x-2">
              <button
                id="instant-check-btn"
                onClick={handleInstantCapture}
                disabled={isRecording || !cameraActive}
                title="Instant snapshot without countdown"
                className={`px-3.5 py-2.5 rounded-xl font-bold text-xs flex items-center space-x-1.5 transition shadow-lg active:scale-95 ${
                  isRecording || !cameraActive
                    ? 'bg-slate-800 text-slate-500 cursor-not-allowed border border-slate-700'
                    : 'bg-slate-800 hover:bg-slate-700 text-teal-300 border border-teal-500/40 hover:text-white'
                }`}
              >
                <Zap className="w-3.5 h-3.5 text-amber-400" />
                <span>Instant Check</span>
              </button>

              <button
                id="capture-assessment-btn"
                onClick={handleStartCapture}
                disabled={isRecording || !cameraActive}
                className={`px-5 py-2.5 rounded-xl font-bold text-xs flex items-center space-x-2 transition shadow-xl active:scale-95 ${
                  isRecording || !cameraActive
                    ? 'bg-slate-800 text-slate-500 cursor-not-allowed border border-slate-700'
                    : 'bg-teal-500 hover:bg-teal-400 text-slate-950 shadow-teal-500/25'
                }`}
              >
                <Camera className="w-4 h-4" />
                <span>{isRecording ? 'Analyzing Gesture...' : 'Capture & Check (3s)'}</span>
              </button>
            </div>
          </div>
        )}

      </div>
    </div>
  );
};
