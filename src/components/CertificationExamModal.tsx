import React, { useState, useCallback } from 'react';
import { Award, CheckCircle2, AlertCircle, X, ArrowRight, RotateCcw, ShieldCheck, Sparkles, Check, ChevronRight } from 'lucide-react';
import { CameraView } from './CameraView';
import { Certification, LearningLevel, Sign, AssessmentResult, CameraLightingMode } from '../types';
import { INITIAL_COURSES } from '../services/api';
import { useAuth } from '../context/AuthContext';

interface CertificationExamModalProps {
  level: LearningLevel;
  title: string;
  minScore: number;
  onClose: () => void;
  onCertificateEarned: (cert: Certification) => void;
}

// Map exam level to target test battery
function getExamSignsForLevel(level: LearningLevel): Sign[] {
  const allSigns: Sign[] = [];
  INITIAL_COURSES.forEach(course => {
    course.modules.forEach(module => {
      module.lessons.forEach(lesson => {
        allSigns.push(...lesson.signs);
      });
    });
  });

  if (level === 'Beginner') {
    return allSigns.filter(s => ['A', 'B', 'C', 'Hello'].includes(s.name)).slice(0, 4);
  } else if (level === 'Intermediate') {
    return allSigns.filter(s => ['D', 'Yes', 'No', 'Thank You'].includes(s.name)).slice(0, 4);
  } else if (level === 'Advanced') {
    return allSigns.filter(s => ['E', 'Where', 'Help', 'Inspire'].includes(s.name)).slice(0, 4);
  } else {
    return allSigns.slice(0, 4);
  }
}

export const CertificationExamModal: React.FC<CertificationExamModalProps> = ({
  level,
  title,
  minScore,
  onClose,
  onCertificateEarned
}) => {
  const { currentUser, addCertification, updateScoreBreakdown } = useAuth();
  const examSigns = getExamSignsForLevel(level);

  const [currentStepIndex, setCurrentStepIndex] = useState<number>(0);
  const [completedResults, setCompletedResults] = useState<{ sign: string; result: AssessmentResult; score: number }[]>([]);
  const [examFinished, setExamFinished] = useState<boolean>(false);
  const [currentAssessment, setCurrentAssessment] = useState<AssessmentResult | null>(null);
  const [cameraLighting, setCameraLighting] = useState<CameraLightingMode>('standard');
  const [isCapturing, setIsCapturing] = useState<boolean>(false);

  const currentSign = examSigns[currentStepIndex] || examSigns[0];

  const handleAssessmentResult = useCallback((result: AssessmentResult) => {
    setCurrentAssessment(result);
    setIsCapturing(false);
  }, []);

  const handleConfirmAndNext = () => {
    if (!currentAssessment) return;
    const score = currentAssessment.metrics.overall_sign_accuracy;
    const updated = [
      ...completedResults,
      { sign: currentSign.name, result: currentAssessment, score }
    ];
    setCompletedResults(updated);
    setCurrentAssessment(null);

    if (currentStepIndex + 1 < examSigns.length) {
      setCurrentStepIndex(prev => prev + 1);
    } else {
      // Calculate final composite score
      const totalScore = updated.reduce((acc, curr) => acc + curr.score, 0);
      const avgScore = Math.round((totalScore / updated.length) * 10) / 10;
      setExamFinished(true);

      if (avgScore >= minScore) {
        // Issue official certificate
        const newCert = addCertification({
          title,
          level,
          recipient_name: currentUser?.full_name || 'Learner',
          recipient_email: currentUser?.email,
          certificate_number: `SLLAP-2026-ASL-${Math.floor(10000 + Math.random() * 90000)}`,
          final_score: avgScore,
          status: 'ACTIVE',
          issue_date: new Date().toISOString(),
          verified_by: 'SLLAP AI Autonomous Assessment Board',
          verification_hash: `SHA256:${Array.from({ length: 64 }, () => Math.floor(Math.random() * 16).toString(16)).join('')}`,
          signs_tested: updated.map(r => r.sign),
          exam_breakdown: updated.map(r => ({ sign: r.sign, score: r.score }))
        });

        // Boost score breakdown
        updateScoreBreakdown({
          assessment_performance_score: Math.min(100, avgScore + 4),
          gesture_accuracy_score: Math.min(100, avgScore + 2)
        });

        onCertificateEarned(newCert);
      }
    }
  };

  const handleRestartExam = () => {
    setCurrentStepIndex(0);
    setCompletedResults([]);
    setCurrentAssessment(null);
    setExamFinished(false);
  };

  const finalAvgScore = completedResults.length > 0
    ? Math.round((completedResults.reduce((a, b) => a + b.score, 0) / completedResults.length) * 10) / 10
    : 0;
  const isPassed = finalAvgScore >= minScore;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-3 sm:p-6 bg-slate-950/90 backdrop-blur-md animate-in fade-in overflow-y-auto">
      <div className="bg-slate-900 border border-slate-700 rounded-3xl max-w-4xl w-full shadow-2xl overflow-hidden relative my-6 flex flex-col max-h-[92vh]">
        
        {/* Header */}
        <div className="flex items-center justify-between p-4 sm:p-5 border-b border-slate-800 bg-slate-950/80">
          <div className="flex items-center space-x-3">
            <div className="w-10 h-10 rounded-xl bg-teal-500/20 border border-teal-500/30 flex items-center justify-center text-teal-400">
              <Award className="w-5 h-5" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className="text-[10px] font-bold uppercase tracking-wider bg-teal-500/20 text-teal-300 border border-teal-500/30 px-2 py-0.5 rounded-full">
                  Official Exam
                </span>
                <span className="text-xs text-slate-400">Pass Mark: <strong className="text-teal-400">{minScore}%</strong></span>
              </div>
              <h2 className="text-base sm:text-lg font-bold text-white mt-0.5">{title}</h2>
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Modal Content Area */}
        <div className="p-4 sm:p-6 overflow-y-auto flex-1 space-y-6">

          {!examFinished ? (
            <>
              {/* Progress Steps */}
              <div className="bg-slate-950/80 p-3.5 rounded-2xl border border-slate-800/80 flex items-center justify-between gap-2">
                <div className="flex items-center space-x-2">
                  <span className="text-xs font-bold text-slate-300">
                    Sign {currentStepIndex + 1} of {examSigns.length}:
                  </span>
                  <span className="text-sm font-black text-teal-300 font-mono">
                    Sign '{currentSign.name}'
                  </span>
                </div>
                <div className="flex items-center space-x-1.5">
                  {examSigns.map((s, idx) => {
                    const completed = completedResults[idx];
                    return (
                      <div
                        key={idx}
                        className={`h-2.5 rounded-full transition-all duration-300 ${
                          idx === currentStepIndex
                            ? 'w-8 bg-teal-400'
                            : completed
                            ? 'w-5 bg-emerald-500'
                            : 'w-5 bg-slate-800'
                        }`}
                        title={`Sign: ${s.name}`}
                      />
                    );
                  })}
                </div>
              </div>

              {/* Camera + Instructions Grid */}
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-5">
                
                {/* Left: Camera Port (7 cols) */}
                <div className="lg:col-span-7 space-y-3">
                  <CameraView
                    currentSign={currentSign}
                    onAssessmentComplete={handleAssessmentResult}
                    cameraLighting={cameraLighting}
                  />

                  {/* Sub-card: Step Evaluation Status */}
                  {currentAssessment && (
                    <div className={`p-4 rounded-2xl border backdrop-blur transition-all ${
                      currentAssessment.metrics.overall_sign_accuracy >= 70
                        ? 'bg-emerald-950/30 border-emerald-500/40 text-emerald-300'
                        : 'bg-amber-950/30 border-amber-500/40 text-amber-300'
                    }`}>
                      <div className="flex items-center justify-between">
                        <div className="flex items-center space-x-2">
                          <CheckCircle2 className="w-5 h-5 text-emerald-400" />
                          <span className="font-bold text-sm text-white">
                            Sign '{currentSign.name}' Evaluation: {currentAssessment.metrics.overall_sign_accuracy}%
                          </span>
                        </div>
                        <span className="text-xs font-mono font-bold uppercase">
                          {currentAssessment.metrics.overall_sign_accuracy >= 70 ? 'Passed' : 'Needs Work'}
                        </span>
                      </div>
                      <p className="text-xs text-slate-300 mt-2">
                        {currentAssessment.feedback[0]?.message} {currentAssessment.feedback[0]?.correction_suggestion}
                      </p>
                    </div>
                  )}
                </div>

                {/* Right: Target Reference Blueprint (5 cols) */}
                <div className="lg:col-span-5 space-y-4 flex flex-col justify-between">
                  <div className="bg-slate-950/60 p-4 rounded-2xl border border-slate-800 space-y-3">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-teal-400">
                      Exam Target Articulation
                    </span>
                    <h3 className="text-xl font-bold text-white font-serif">
                      Sign '{currentSign.name}'
                    </h3>
                    <p className="text-xs text-slate-300 leading-relaxed">
                      {currentSign.description}
                    </p>

                    <div className="p-3 bg-slate-900/80 rounded-xl border border-slate-800 text-xs space-y-1.5">
                      <div className="text-[10px] uppercase font-bold text-slate-400">Required Posture:</div>
                      <p className="text-slate-200">{currentSign.hand_shape_guide}</p>
                    </div>
                  </div>

                  {/* Previous Completed Signs in this Exam */}
                  {completedResults.length > 0 && (
                    <div className="bg-slate-950/40 p-3.5 rounded-2xl border border-slate-800/80 space-y-2">
                      <span className="text-[10px] uppercase font-bold tracking-wider text-slate-400 block">
                        Recorded Scores in this Exam:
                      </span>
                      <div className="space-y-1.5">
                        {completedResults.map((r, i) => (
                          <div key={i} className="flex items-center justify-between text-xs bg-slate-900/90 px-3 py-1.5 rounded-xl border border-slate-800">
                            <span className="text-slate-300 font-medium">Sign '{r.sign}'</span>
                            <span className={`font-mono font-bold ${r.score >= 70 ? 'text-emerald-400' : 'text-amber-400'}`}>
                              {r.score}%
                            </span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  {/* Action Buttons */}
                  <div className="pt-2">
                    {currentAssessment ? (
                      <button
                        id="confirm-and-next-sign-btn"
                        onClick={handleConfirmAndNext}
                        className="w-full py-3.5 rounded-xl font-bold text-xs bg-teal-500 hover:bg-teal-400 text-slate-950 flex items-center justify-center space-x-2 shadow-lg shadow-teal-500/25 transition"
                      >
                        <span>{currentStepIndex + 1 === examSigns.length ? 'Finish & Grade Exam' : 'Accept & Proceed to Next Sign'}</span>
                        <ChevronRight className="w-4 h-4" />
                      </button>
                    ) : (
                      <div className="text-center p-3 bg-slate-950/60 rounded-xl border border-slate-800/60 text-xs text-slate-400">
                        Perform Sign '{currentSign.name}' and click <strong>Capture & Check</strong> in the camera viewport.
                      </div>
                    )}
                  </div>

                </div>

              </div>
            </>
          ) : (
            /* Exam Completed Screen */
            <div className="text-center py-6 px-4 space-y-6 max-w-xl mx-auto">
              <div className={`w-20 h-20 rounded-3xl mx-auto flex items-center justify-center shadow-xl ${
                isPassed 
                  ? 'bg-gradient-to-br from-emerald-500/20 to-teal-500/20 border border-emerald-500/40 text-emerald-400 shadow-emerald-500/10' 
                  : 'bg-rose-500/20 border border-rose-500/40 text-rose-400 shadow-rose-500/10'
              }`}>
                {isPassed ? <Award className="w-10 h-10 text-emerald-300" /> : <AlertCircle className="w-10 h-10 text-rose-400" />}
              </div>

              <div>
                <span className="text-xs uppercase tracking-widest font-bold text-teal-400">
                  Exam Complete
                </span>
                <h3 className="text-2xl sm:text-3xl font-bold text-white mt-1">
                  {isPassed ? 'Congratulations! You Passed!' : 'Exam Score Below Threshold'}
                </h3>
                <p className="text-xs text-slate-400 mt-2 max-w-md mx-auto">
                  {isPassed 
                    ? `You achieved an overall score of ${finalAvgScore}%, satisfying the ${minScore}% threshold for ${level} Sign Language Articulation.`
                    : `You scored ${finalAvgScore}%, which is below the required ${minScore}% pass mark. You can review the signs and retake immediately.`
                  }
                </p>
              </div>

              {/* Score Breakdown Card */}
              <div className="bg-slate-950/80 p-5 rounded-2xl border border-slate-800 text-left space-y-3">
                <div className="flex items-center justify-between pb-3 border-b border-slate-800">
                  <span className="text-xs font-bold text-slate-300 uppercase tracking-wider">Final Exam Grade</span>
                  <span className={`text-2xl font-black font-mono ${isPassed ? 'text-emerald-400' : 'text-rose-400'}`}>
                    {finalAvgScore}%
                  </span>
                </div>

                <div className="space-y-2">
                  <span className="text-[10px] font-bold uppercase tracking-wider text-slate-500 block">Gesture Breakdown:</span>
                  {completedResults.map((r, i) => (
                    <div key={i} className="flex items-center justify-between text-xs bg-slate-900 p-2.5 rounded-xl border border-slate-800/80">
                      <span className="text-slate-200 font-medium">Sign '{r.sign}'</span>
                      <span className={`font-mono font-bold ${r.score >= 70 ? 'text-emerald-400' : 'text-rose-400'}`}>
                        {r.score}%
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              {/* Action Buttons */}
              <div className="flex flex-col sm:flex-row items-center justify-center gap-3 pt-2">
                {isPassed ? (
                  <button
                    id="view-earned-cert-btn"
                    onClick={onClose}
                    className="w-full sm:w-auto px-6 py-3 rounded-xl font-bold text-xs bg-teal-500 hover:bg-teal-400 text-slate-950 flex items-center justify-center space-x-2 shadow-lg shadow-teal-500/25 transition"
                  >
                    <Award className="w-4 h-4" />
                    <span>View Certificate</span>
                  </button>
                ) : (
                  <button
                    id="retake-exam-btn"
                    onClick={handleRestartExam}
                    className="w-full sm:w-auto px-6 py-3 rounded-xl font-bold text-xs bg-teal-500 hover:bg-teal-400 text-slate-950 flex items-center justify-center space-x-2 transition"
                  >
                    <RotateCcw className="w-4 h-4" />
                    <span>Retake Exam</span>
                  </button>
                )}

                <button
                  onClick={onClose}
                  className="w-full sm:w-auto px-5 py-3 rounded-xl font-bold text-xs bg-slate-800 hover:bg-slate-700 text-slate-300 border border-slate-700 transition"
                >
                  Close
                </button>
              </div>

            </div>
          )}

        </div>

      </div>
    </div>
  );
};
