import React, { useState } from 'react';
import confetti from 'canvas-confetti';
import { CameraView } from '../components/CameraView';
import { FeedbackPanel } from '../components/FeedbackPanel';
import { Sign, AssessmentResult } from '../types';
import { INITIAL_COURSES } from '../services/api';
import { useAuth } from '../context/AuthContext';
import { useLighting, CameraLightingMode } from '../context/LightingContext';
import { 
  Sparkles, CheckCircle, ChevronLeft, ChevronRight, 
  HelpCircle, BookOpen, Layers, Target, Info, Sun, Zap, Moon, Eye, Sliders 
} from 'lucide-react';

interface PracticeStudioProps {
  selectedSign: Sign | null;
  onSelectSign: (sign: Sign) => void;
  onNavigate: (page: string) => void;
}

export const PracticeStudio: React.FC<PracticeStudioProps> = ({ 
  selectedSign, 
  onSelectSign, 
  onNavigate 
}) => {
  const { recordPracticeSession } = useAuth();
  const { cameraLighting, setCameraLighting } = useLighting();
  
  // Flatten available signs
  const allSigns = INITIAL_COURSES.flatMap(c => 
    c.modules.flatMap(m => 
      m.lessons.flatMap(l => l.signs)
    )
  );

  const activeSign = selectedSign || allSigns[0];
  const [assessmentResult, setAssessmentResult] = useState<AssessmentResult | null>(null);
  const [liveResult, setLiveResult] = useState<AssessmentResult | null>(null);
  const [liveAccuracy, setLiveAccuracy] = useState<number>(0);
  const [handPresent, setHandPresent] = useState<boolean>(false);

  // Automatically reset assessment state when switching signs
  React.useEffect(() => {
    setAssessmentResult(null);
    setLiveResult(null);
    setLiveAccuracy(0);
  }, [activeSign.id]);

  const handleLiveEvaluationChange = (result: AssessmentResult | null, accuracy: number, detected: boolean) => {
    setLiveResult(result);
    setLiveAccuracy(accuracy);
    setHandPresent(detected);
  };

  const currentIndex = allSigns.findIndex(s => s.id === activeSign.id);
  const prevSign = currentIndex > 0 ? allSigns[currentIndex - 1] : null;
  const nextSign = currentIndex < allSigns.length - 1 ? allSigns[currentIndex + 1] : null;

  const handleAssessmentComplete = (result: AssessmentResult) => {
    setAssessmentResult(result);
    if (result.passed) {
      confetti({
        particleCount: 80,
        spread: 60,
        origin: { y: 0.7 }
      });
    }

    // Record practice session directly in AuthContext to update all dashboard stats, minutes, streaks, and score pillars
    recordPracticeSession({
      sign_id: activeSign.id,
      sign_name: activeSign.name,
      accuracy: result.metrics.overall_sign_accuracy,
      duration_minutes: 2,
      passed: result.passed
    });
  };

  const handleRetry = () => {
    setAssessmentResult(null);
  };

  const handleNextSign = () => {
    if (nextSign) {
      onSelectSign(nextSign);
      setAssessmentResult(null);
    }
  };

  const lightingPresets: { mode: CameraLightingMode; label: string; icon: any; desc: string }[] = [
    { mode: 'boost', label: 'AI Light Boost', icon: Sun, desc: 'Auto exposure & edge boost' },
    { mode: 'studio', label: 'Studio Warmth', icon: Zap, desc: 'High saturation & contrast' },
    { mode: 'night', label: 'Night / Low-Light', icon: Moon, desc: 'Gamma boost for dark spaces' },
    { mode: 'high-contrast', label: 'High Contrast', icon: Eye, desc: 'Accessibility contouring' },
    { mode: 'normal', label: 'Raw Camera', icon: Sliders, desc: 'Native feed' }
  ];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 animate-in fade-in">
      
      {/* Header with Navigation Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-800 pb-5">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-xs font-bold uppercase tracking-wider bg-teal-500/20 text-teal-400 border border-teal-500/30 px-2.5 py-0.5 rounded-full">
              Practice
            </span>
            <span className="text-xs text-slate-400">• Real-Time CV Feedback</span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white mt-1">
            Practicing: <span className="text-teal-300">{activeSign.name}</span>
          </h1>
        </div>

        {/* Previous / Next Switchers */}
        <div className="flex items-center space-x-2">
          <button
            disabled={!prevSign}
            onClick={() => {
              if (prevSign) {
                onSelectSign(prevSign);
                setAssessmentResult(null);
              }
            }}
            className="px-3.5 py-2 rounded-xl text-xs font-semibold bg-slate-900 border border-slate-800 text-slate-300 hover:text-white disabled:opacity-40 disabled:cursor-not-allowed flex items-center space-x-1 transition"
          >
            <ChevronLeft className="w-4 h-4" />
            <span>Prev Sign</span>
          </button>
          <button
            disabled={!nextSign}
            onClick={handleNextSign}
            className="px-3.5 py-2 rounded-xl text-xs font-semibold bg-slate-900 border border-slate-800 text-slate-300 hover:text-white disabled:opacity-40 disabled:cursor-not-allowed flex items-center space-x-1 transition"
          >
            <span>Next Sign</span>
            <ChevronRight className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Main Practice Workbench */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
        
        {/* Left Column: Camera Stage & Live Evaluation (7 cols) */}
        <div className="lg:col-span-7 space-y-6">
          <CameraView 
            currentSign={activeSign} 
            onAssessmentComplete={handleAssessmentComplete}
            onLiveEvaluationChange={handleLiveEvaluationChange}
          />

          {/* Live Posture Dynamic Status Card */}
          {handPresent && (
            <div className={`p-4 rounded-2xl border transition-all ${
              liveAccuracy >= 70
                ? 'bg-emerald-950/40 border-emerald-500/40 text-emerald-300'
                : 'bg-amber-950/40 border-amber-500/40 text-amber-300'
            }`}>
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-2">
                  <div className={`w-3 h-3 rounded-full ${liveAccuracy >= 70 ? 'bg-emerald-400 animate-pulse' : 'bg-amber-400'}`} />
                  <span className="font-bold text-sm">
                    {liveAccuracy >= 70 
                      ? `Matching Sign "${activeSign.name}" (${liveAccuracy}%)` 
                      : liveResult?.predicted_sign && liveResult.predicted_sign !== "Unknown Posture" && liveResult.predicted_sign !== "No Hand Detected"
                        ? `AI Detected: ${liveResult.predicted_sign} (${liveAccuracy}% Match for ${activeSign.name})`
                        : `Live Posture Needs Adjustment (${liveAccuracy}%)`
                    }
                  </span>
                </div>
                <span className="text-xs font-mono px-2 py-0.5 rounded-md bg-slate-900/80 border border-slate-700 text-slate-300">
                  Live CV Feed
                </span>
              </div>
              {liveResult && liveResult.feedback.length > 0 && liveAccuracy < 70 && (
                <p className="text-xs text-slate-300 mt-1.5 pl-5">
                  {liveResult.feedback[0].message} {liveResult.feedback[0].correction_suggestion}
                </p>
              )}
            </div>
          )}

          {/* Camera Lighting Quick Switcher Panel */}
          <div className="bg-slate-900/90 border border-slate-800 rounded-2xl p-4 shadow-lg">
            <div className="flex items-center justify-between mb-3">
              <span className="text-xs font-bold text-slate-200 flex items-center space-x-1.5">
                <Sun className="w-4 h-4 text-amber-400" />
                <span>Computer Vision Lighting Mode</span>
              </span>
              <span className="text-[10px] text-teal-400 font-mono">Live Hardware Shaders</span>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-5 gap-2">
              {lightingPresets.map(p => (
                <button
                  key={p.mode}
                  onClick={() => setCameraLighting(p.mode)}
                  className={`p-2 rounded-xl text-left border text-xs transition ${
                    cameraLighting === p.mode
                      ? 'bg-teal-500/20 text-teal-300 border-teal-500/40 font-semibold'
                      : 'bg-slate-950/60 border-slate-800 text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
                  }`}
                >
                  <p.icon className="w-3.5 h-3.5 text-amber-400 mb-1" />
                  <div className="truncate font-medium">{p.label}</div>
                </button>
              ))}
            </div>
          </div>
          
          <FeedbackPanel 
            result={assessmentResult} 
            onRetry={handleRetry} 
            onNext={nextSign ? handleNextSign : undefined}
          />
        </div>

        {/* Right Column: Reference Sign Blueprint & Anatomical Guide (5 cols) */}
        <div className="lg:col-span-5 space-y-6">
          
          {/* Sign Anatomical Guide */}
          <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-5">
            <div className="flex items-center justify-between border-b border-slate-800 pb-3">
              <h3 className="text-sm font-bold text-white flex items-center space-x-2">
                <Target className="w-4 h-4 text-teal-400" />
                <span>Reference Articulation Guide</span>
              </h3>
              <span className="text-xs text-slate-400 font-mono">{activeSign.category}</span>
            </div>

            <p className="text-xs text-slate-300 leading-relaxed bg-slate-950/60 p-3 rounded-xl border border-slate-800/80">
              {activeSign.description}
            </p>

            <div className="space-y-3 text-xs">
              <div className="p-3 bg-slate-950/80 rounded-xl border border-slate-800/80">
                <span className="text-[10px] text-teal-400 font-bold uppercase tracking-wider block">Hand Shape & Finger Angles</span>
                <p className="text-slate-200 mt-1 font-medium">{activeSign.hand_shape_guide}</p>
              </div>

              <div className="p-3 bg-slate-950/80 rounded-xl border border-slate-800/80">
                <span className="text-[10px] text-sky-400 font-bold uppercase tracking-wider block">Motion Trajectory</span>
                <p className="text-slate-200 mt-1 font-medium">{activeSign.motion_guide}</p>
              </div>
            </div>
          </div>

          {/* Quick Sign Picker */}
          <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
            <h3 className="text-sm font-bold text-white flex items-center space-x-2">
              <Layers className="w-4 h-4 text-amber-400" />
              <span>Jump to Sign</span>
            </h3>

            <div className="grid grid-cols-2 gap-2">
              {allSigns.map((s) => (
                <button
                  key={s.id}
                  onClick={() => {
                    onSelectSign(s);
                    setAssessmentResult(null);
                  }}
                  className={`p-2.5 rounded-xl text-left text-xs font-semibold border transition ${
                    activeSign.id === s.id
                      ? 'bg-teal-500/20 text-teal-300 border-teal-500/40 shadow-sm'
                      : 'bg-slate-950/60 text-slate-400 border-slate-800 hover:text-white hover:border-slate-700'
                  }`}
                >
                  <div className="truncate">{s.name}</div>
                  <span className="text-[10px] text-slate-500 block font-normal">{s.category}</span>
                </button>
              ))}
            </div>
          </div>

        </div>

      </div>

    </div>
  );
};
