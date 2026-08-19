import React from 'react';
import { CheckCircle2, AlertTriangle, XCircle, ArrowRight, RotateCcw, Award, Lightbulb, Zap } from 'lucide-react';
import { AssessmentResult } from '../types';

interface FeedbackPanelProps {
  result: AssessmentResult | null;
  onRetry: () => void;
  onNext?: () => void;
}

export const FeedbackPanel: React.FC<FeedbackPanelProps> = ({ result, onRetry, onNext }) => {
  if (!result) {
    return (
      <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 text-center text-slate-400">
        <Zap className="w-8 h-8 text-teal-400 mx-auto mb-2 opacity-80" />
        <h4 className="text-sm font-semibold text-slate-200">AI Feedback Engine Standing By</h4>
        <p className="text-xs mt-1 text-slate-400">Click "Capture & Check Sign" on the camera stage to evaluate your hand shape, timing, and motion accuracy.</p>
      </div>
    );
  }

  const { metrics, feedback, passed, sign_name } = result;

  return (
    <div className="bg-slate-900 border border-slate-800 rounded-2xl p-6 shadow-xl space-y-5 animate-in fade-in">
      
      {/* Top Banner Result */}
      <div className={`p-4 rounded-xl flex items-center justify-between border ${
        passed 
          ? 'bg-emerald-950/40 border-emerald-500/30 text-emerald-300' 
          : 'bg-amber-950/40 border-amber-500/30 text-amber-300'
      }`}>
        <div className="flex items-center space-x-3">
          {passed ? (
            <div className="w-10 h-10 rounded-xl bg-emerald-500/20 text-emerald-400 flex items-center justify-center">
              <CheckCircle2 className="w-6 h-6" />
            </div>
          ) : (
            <div className="w-10 h-10 rounded-xl bg-amber-500/20 text-amber-400 flex items-center justify-center">
              <AlertTriangle className="w-6 h-6" />
            </div>
          )}
          <div>
            <h3 className="font-bold text-base text-white">
              {passed ? `Sign '${sign_name}' Validated!` : `Sign '${sign_name}' Needs Refinement`}
            </h3>
            <p className="text-xs opacity-90">
              {passed ? 'Score exceeds passing fluency threshold (≥70%).' : 'Review the AI corrections below and retry.'}
            </p>
          </div>
        </div>

        <div className="text-right">
          <span className="text-2xl font-black font-mono text-white">{metrics.overall_sign_accuracy}%</span>
          <span className="block text-[10px] text-slate-400 uppercase tracking-wider font-semibold">Overall Match</span>
        </div>
      </div>

      {/* 4 Core Metric Gauges */}
      <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
        <div className="p-3 bg-slate-950/60 rounded-xl border border-slate-800">
          <span className="text-[11px] text-slate-400 block font-medium">Hand Shape</span>
          <div className="flex items-baseline justify-between mt-1">
            <span className="text-lg font-bold font-mono text-teal-400">{metrics.hand_shape_accuracy}%</span>
            <span className="text-[10px] text-slate-500">45% weight</span>
          </div>
          <div className="w-full bg-slate-800 h-1.5 rounded-full mt-2 overflow-hidden">
            <div className="bg-teal-500 h-full rounded-full transition-all duration-500" style={{ width: `${metrics.hand_shape_accuracy}%` }} />
          </div>
        </div>

        <div className="p-3 bg-slate-950/60 rounded-xl border border-slate-800">
          <span className="text-[11px] text-slate-400 block font-medium">Motion Flow</span>
          <div className="flex items-baseline justify-between mt-1">
            <span className="text-lg font-bold font-mono text-sky-400">{metrics.motion_accuracy}%</span>
            <span className="text-[10px] text-slate-500">25% weight</span>
          </div>
          <div className="w-full bg-slate-800 h-1.5 rounded-full mt-2 overflow-hidden">
            <div className="bg-sky-500 h-full rounded-full transition-all duration-500" style={{ width: `${metrics.motion_accuracy}%` }} />
          </div>
        </div>

        <div className="p-3 bg-slate-950/60 rounded-xl border border-slate-800">
          <span className="text-[11px] text-slate-400 block font-medium">Spatial Position</span>
          <div className="flex items-baseline justify-between mt-1">
            <span className="text-lg font-bold font-mono text-indigo-400">{metrics.position_accuracy}%</span>
            <span className="text-[10px] text-slate-500">15% weight</span>
          </div>
          <div className="w-full bg-slate-800 h-1.5 rounded-full mt-2 overflow-hidden">
            <div className="bg-indigo-500 h-full rounded-full transition-all duration-500" style={{ width: `${metrics.position_accuracy}%` }} />
          </div>
        </div>

        <div className="p-3 bg-slate-950/60 rounded-xl border border-slate-800">
          <span className="text-[11px] text-slate-400 block font-medium">Hold Cadence</span>
          <div className="flex items-baseline justify-between mt-1">
            <span className="text-lg font-bold font-mono text-purple-400">{metrics.gesture_timing}%</span>
            <span className="text-[10px] text-slate-500">15% weight</span>
          </div>
          <div className="w-full bg-slate-800 h-1.5 rounded-full mt-2 overflow-hidden">
            <div className="bg-purple-500 h-full rounded-full transition-all duration-500" style={{ width: `${metrics.gesture_timing}%` }} />
          </div>
        </div>
      </div>

      {/* Explainable AI Recommendations */}
      <div className="space-y-2">
        <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400 flex items-center space-x-1.5">
          <Lightbulb className="w-3.5 h-3.5 text-amber-400" />
          <span>Explainable Diagnostic Breakdown</span>
        </h4>

        <div className="space-y-2">
          {feedback.map((item, idx) => (
            <div key={idx} className="p-3 bg-slate-950/80 rounded-xl border border-slate-800/80 flex items-start space-x-3">
              <span className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase mt-0.5 ${
                item.severity === 'HIGH' ? 'bg-rose-500/20 text-rose-400 border border-rose-500/30' :
                item.severity === 'MEDIUM' ? 'bg-amber-500/20 text-amber-400 border border-amber-500/30' :
                'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30'
              }`}>
                {item.type.replace(/_/g, ' ')}
              </span>
              <div className="text-xs flex-1">
                <p className="font-semibold text-slate-200">{item.message}</p>
                <p className="text-slate-400 mt-0.5 text-[11px] leading-relaxed">
                  <strong className="text-teal-400">Action Tip:</strong> {item.correction_suggestion}
                </p>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Footer Controls */}
      <div className="flex items-center justify-between pt-2 border-t border-slate-800">
        <button
          id="retry-practice-btn"
          onClick={onRetry}
          className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-300 hover:text-white hover:bg-slate-800 border border-slate-700 flex items-center space-x-2 transition"
        >
          <RotateCcw className="w-3.5 h-3.5" />
          <span>Retry Sign</span>
        </button>

        {onNext && (
          <button
            id="next-sign-btn"
            onClick={onNext}
            className="px-5 py-2 rounded-xl text-xs font-bold bg-teal-500 hover:bg-teal-400 text-slate-950 flex items-center space-x-1.5 shadow-md shadow-teal-500/20 transition"
          >
            <span>Continue Next Sign</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        )}
      </div>

    </div>
  );
};
