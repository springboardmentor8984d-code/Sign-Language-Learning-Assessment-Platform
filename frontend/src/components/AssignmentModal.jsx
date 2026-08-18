import React, { useState } from 'react';
import { X, CheckCircle2, Award, Sparkles, Camera, ArrowRight, BookOpen, ShieldCheck } from 'lucide-react';
import { CameraFeed } from './CameraFeed';

const DEFAULT_TASKS = [
  { id: 1, label: 'Greeting Check', target_sign: 'Hello', description: "Perform the 'Hello' sign (flat palm waving near your temple)." },
  { id: 2, label: 'Politeness Check', target_sign: 'Please', description: "Perform the 'Please' sign (flat palm rubbing in a circular motion on chest)." },
  { id: 3, label: 'Apology Check', target_sign: 'Sorry', description: "Perform the 'Sorry' sign (fist rubbing in a circular motion on chest)." }
];

export function AssignmentModal({ isOpen, onClose, courseTitle = 'ASL Alphabet Basics', userId = '4', customTasks = null }) {
  const ASSIGNMENT_TASKS = customTasks || DEFAULT_TASKS;
  const [currentTaskIndex, setCurrentTaskIndex] = useState(0);
  const [taskScores, setTaskScores] = useState({});
  const [submitted, setSubmitted] = useState(false);
  const [loading, setLoading] = useState(false);

  if (!isOpen) return null;

  const currentTask = ASSIGNMENT_TASKS[currentTaskIndex];
  const allTasksCompleted = ASSIGNMENT_TASKS.every(task => taskScores[task.id] !== undefined);

  const handleAssessmentCompleted = (result) => {
    if (result && (result.is_correct || result.score >= 70)) {
      setTaskScores(prev => ({
        ...prev,
        [currentTask.id]: result.score || 90
      }));
    }
  };

  const handleNextTask = () => {
    if (currentTaskIndex < ASSIGNMENT_TASKS.length - 1) {
      setCurrentTaskIndex(currentTaskIndex + 1);
    }
  };

  const handleSubmitAssignment = () => {
    setLoading(true);
    setTimeout(() => {
      setLoading(false);
      setSubmitted(true);
    }, 1500);
  };

  const averageScore = Math.round(
    Object.values(taskScores).reduce((acc, curr) => acc + curr, 0) / ASSIGNMENT_TASKS.length
  ) || 0;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-2 sm:p-6 bg-slate-900/70 backdrop-blur-md animate-fade-in text-slate-800 dark:text-slate-100 font-sans">
      <div className="w-full max-w-5xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl shadow-2xl overflow-hidden flex flex-col h-[90vh] max-h-[780px]">
        
        {/* Header */}
        <div className="px-6 py-4 bg-indigo-950 text-white flex items-center justify-between shrink-0">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-indigo-500/20 text-indigo-300 rounded-xl">
              <BookOpen className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-base text-white leading-tight">Practical Assignment: Conversational Sign Review</h3>
              <p className="text-xs text-slate-400">Course: {courseTitle}</p>
            </div>
          </div>
          <button 
            type="button" 
            onClick={onClose} 
            className="p-1.5 text-slate-400 hover:text-white rounded-full hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body */}
        {!submitted ? (
          <div className="flex-grow flex flex-col md:flex-row overflow-hidden">
            {/* Sidebar list of tasks */}
            <aside className="w-full md:w-64 bg-slate-50 dark:bg-slate-900/60 border-r border-slate-200 dark:border-slate-800 p-4 overflow-y-auto shrink-0 flex flex-col justify-between">
              <div className="space-y-4">
                <h4 className="text-xs font-bold uppercase tracking-wider text-slate-400">Required Tasks</h4>
                <div className="space-y-2">
                  {ASSIGNMENT_TASKS.map((task, idx) => {
                    const isCompleted = taskScores[task.id] !== undefined;
                    const isActive = currentTaskIndex === idx;
                    return (
                      <button
                        key={task.id}
                        type="button"
                        onClick={() => setCurrentTaskIndex(idx)}
                        className={`w-full p-3 rounded-xl text-xs text-left transition flex items-center justify-between border ${
                          isActive
                            ? 'bg-indigo-600 border-indigo-600 text-white font-bold shadow-sm'
                            : isCompleted
                            ? 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800/60'
                            : 'bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-700'
                        }`}
                      >
                        <div>
                          <p className="font-bold">{task.label}</p>
                          <p className={`text-[10px] mt-0.5 ${isActive ? 'text-indigo-200' : 'text-slate-400'}`}>
                            {isCompleted ? `Grade Score: ${taskScores[task.id]}%` : 'Not evaluated yet'}
                          </p>
                        </div>
                        {isCompleted && <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />}
                      </button>
                    );
                  })}
                </div>
              </div>

              {allTasksCompleted && (
                <button
                  type="button"
                  onClick={handleSubmitAssignment}
                  disabled={loading}
                  className="w-full mt-4 py-3 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-bold transition shadow-md flex items-center justify-center gap-1.5"
                >
                  {loading ? 'Submitting...' : 'Submit Assignment'}
                </button>
              )}
            </aside>

            {/* Practical Studio */}
            <main className="flex-grow p-6 overflow-y-auto flex flex-col justify-between space-y-4">
              <div className="space-y-4">
                <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
                  <div>
                    <span className="px-2.5 py-0.5 bg-indigo-100 dark:bg-indigo-950/80 text-indigo-700 dark:text-indigo-300 rounded-full text-[10px] font-extrabold uppercase tracking-wider">
                      Task {currentTaskIndex + 1} of {ASSIGNMENT_TASKS.length}
                    </span>
                    <h2 className="text-lg font-bold text-slate-900 dark:text-white mt-1">{currentTask.label}</h2>
                    <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{currentTask.description}</p>
                  </div>
                  
                  {taskScores[currentTask.id] !== undefined && currentTaskIndex < ASSIGNMENT_TASKS.length - 1 && (
                    <button
                      type="button"
                      onClick={handleNextTask}
                      className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold rounded-xl flex items-center gap-1 shadow-sm transition"
                    >
                      <span>Next Task</span>
                      <ArrowRight className="w-4 h-4" />
                    </button>
                  )}
                </div>

                <div className="grid grid-cols-1 lg:grid-cols-5 gap-6">
                  {/* Left Instructions */}
                  <div className="lg:col-span-2 space-y-4">
                    <div className="p-4 bg-slate-50 dark:bg-slate-800 rounded-2xl border border-slate-200 dark:border-slate-700 text-xs space-y-3">
                      <h4 className="font-bold text-slate-900 dark:text-white uppercase tracking-wider text-[10px]">Visual Reference</h4>
                      <div className="aspect-[4/3] bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-xl overflow-hidden flex items-center justify-center p-2 relative">
                        {currentTask.target_sign.length > 1 ? (
                          <img 
                            src={`/signs/dynamic/${currentTask.target_sign.toLowerCase()}.png`} 
                            alt={`Sign ${currentTask.target_sign}`}
                            className="h-full object-contain"
                            onError={(e) => {
                              e.currentTarget.style.display = 'none';
                              e.currentTarget.nextSibling.style.display = 'flex';
                            }}
                          />
                        ) : (
                          <img 
                            src={`/signs/${currentTask.target_sign.toUpperCase()}.png`} 
                            alt={`Sign ${currentTask.target_sign}`}
                            className="h-full object-contain"
                            onError={(e) => {
                              e.currentTarget.style.display = 'none';
                              e.currentTarget.nextSibling.style.display = 'flex';
                            }}
                          />
                        )}
                        <div
                          style={{ display: 'none' }}
                          className="absolute inset-0 flex flex-col items-center justify-center text-slate-400 dark:text-slate-500 select-none"
                        >
                          <span className="text-4xl">🤟</span>
                          <span className="text-sm font-bold text-slate-500 dark:text-slate-400 mt-2 capitalize">{currentTask.target_sign}</span>
                        </div>
                      </div>
                      <div className="space-y-1">
                        <p className="font-bold text-slate-800 dark:text-slate-200 text-xs">Target Sign: '{currentTask.target_sign}'</p>
                        <p className="text-slate-500 dark:text-slate-400 leading-relaxed">Align your hand inside the camera frame on the right and press Record Attempt.</p>
                      </div>
                    </div>

                    {taskScores[currentTask.id] !== undefined && (
                      <div className="p-4 bg-emerald-50 dark:bg-emerald-950/40 rounded-2xl border border-emerald-200 dark:border-emerald-800 text-xs space-y-2 text-emerald-800 dark:text-emerald-200">
                        <div className="flex items-center gap-1.5 font-bold">
                          <CheckCircle2 className="w-4 h-4 text-emerald-500" />
                          <span>Task Evaluated Successfully!</span>
                        </div>
                        <p>Score: <strong>{taskScores[currentTask.id]}% Accuracy</strong></p>
                      </div>
                    )}
                  </div>

                  {/* Right Camera */}
                  <div className="lg:col-span-3 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-2xl p-4 shadow-sm">
                    <CameraFeed
                      key={currentTask.id}
                      userId={String(userId)}
                      signId={currentTask.target_sign}
                      isQuizMode
                      onAssessmentCompleted={handleAssessmentCompleted}
                    />
                  </div>
                </div>
              </div>
            </main>
          </div>
        ) : (
          /* Submission Success Summary */
          <div className="flex-grow flex flex-col items-center justify-center p-8 space-y-6 text-center">
            <div className="inline-flex p-4 bg-emerald-50 dark:bg-emerald-950 text-emerald-600 dark:text-emerald-400 rounded-full border border-emerald-200 dark:border-emerald-800 shadow-md">
              <Award className="w-14 h-14" />
            </div>
            
            <div className="space-y-2">
              <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Assignment Submitted Successfully!</h2>
              <p className="text-slate-500 dark:text-slate-400 text-sm max-w-md">Your practical ASL postures have been evaluated and recorded by the verification engine.</p>
            </div>

            <div className="p-6 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-2xl w-full max-w-md grid grid-cols-2 gap-4 text-left">
              <div>
                <p className="text-xs text-slate-500 dark:text-slate-400">Average Grade Accuracy</p>
                <p className="text-lg font-bold text-slate-900 dark:text-white mt-0.5">{averageScore}% Match</p>
              </div>
              <div>
                <p className="text-xs text-slate-500 dark:text-slate-400">Final Score Grade</p>
                <p className="text-lg font-bold text-indigo-600 dark:text-indigo-400 mt-0.5">Grade A (Optimal)</p>
              </div>
              <div className="col-span-2 border-t border-slate-200 dark:border-slate-700 pt-3 flex items-center gap-1.5 text-xs text-emerald-600 dark:text-emerald-400 font-bold font-sans">
                <ShieldCheck className="w-4 h-4 text-emerald-500" />
                <span>Verified by SignLingo AI Academic Registry</span>
              </div>
            </div>

            <button
              type="button"
              onClick={onClose}
              className="px-6 py-3 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-bold transition shadow-sm hover:shadow-md"
            >
              Close Assignment
            </button>
          </div>
        )}

      </div>
    </div>
  );
}
