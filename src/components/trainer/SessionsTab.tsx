import React, { useState } from 'react';
import { Calendar, CheckCircle2, X } from 'lucide-react';
import { TrainingSession } from '../../types/trainer';

interface SessionsTabProps {
  sessions: TrainingSession[];
  isLight: boolean;
  cardBg: string;
  subCardBg: string;
  textPrimary: string;
  textSecondary: string;
  textMuted: string;
  onCompleteSession: (sessionId: string, notes: string) => void;
  onScheduleSession: () => void;
}

export const SessionsTab: React.FC<SessionsTabProps> = ({
  sessions,
  isLight,
  cardBg,
  subCardBg,
  textPrimary,
  textSecondary,
  textMuted,
  onCompleteSession,
  onScheduleSession
}) => {
  const [selectedSessionForNotes, setSelectedSessionForNotes] = useState<TrainingSession | null>(null);
  const [sessionNotesInput, setSessionNotesInput] = useState<string>('');

  const handleOpenComplete = (sess: TrainingSession) => {
    setSelectedSessionForNotes(sess);
    setSessionNotesInput('');
  };

  const handleSaveAndComplete = () => {
    if (!selectedSessionForNotes) return;
    onCompleteSession(selectedSessionForNotes.id, sessionNotesInput);
    setSelectedSessionForNotes(null);
    setSessionNotesInput('');
  };

  return (
    <div className="space-y-6 animate-in fade-in">
      <div className="flex items-center justify-between">
        <div>
          <h2 className={`text-xl font-bold flex items-center space-x-2 ${textPrimary}`}>
            <Calendar className="w-5 h-5 text-amber-500" />
            <span>1:1 Practice Sessions</span>
          </h2>
          <p className={`text-xs mt-1 ${textSecondary}`}>
            Schedule and lead one-on-one coaching sessions with learners.
          </p>
        </div>
        <button
          onClick={onScheduleSession}
          className="px-4 py-2 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white shadow-sm transition flex items-center space-x-1.5 cursor-pointer"
        >
          <Calendar className="w-3.5 h-3.5" />
          <span>Schedule Session</span>
        </button>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {sessions.map((sess) => (
          <div 
            key={sess.id}
            className={`border rounded-3xl p-5 shadow-xl flex flex-col justify-between space-y-4 ${cardBg} ${
              sess.completed ? 'opacity-70' : ''
            }`}
          >
            <div>
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-bold uppercase tracking-wider bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 px-2.5 py-0.5 rounded-full">
                  {sess.type}
                </span>
                <span className={`text-xs font-mono font-bold ${sess.completed ? 'text-slate-500' : 'text-amber-400'}`}>
                  {sess.date}, {sess.time}
                </span>
              </div>

              <h3 className={`font-bold text-base mt-2 ${textPrimary}`}>{sess.traineeName}</h3>
              <p className={`text-xs mt-1 ${textSecondary}`}>
                Focus: <span className="font-semibold text-slate-200">{sess.focusArea}</span>
              </p>

              {sess.trainerNotes && (
                <div className={`mt-3 p-3 rounded-xl border ${subCardBg} text-xs text-slate-300 space-y-1`}>
                  <span className="text-[10px] uppercase font-bold text-emerald-400">Coaching Notes Logged:</span>
                  <p className="text-[11px] leading-relaxed">{sess.trainerNotes}</p>
                </div>
              )}
            </div>

            <div className="pt-3 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between">
              <span className={`text-xs ${sess.completed ? 'text-emerald-400 font-bold' : textMuted}`}>
                {sess.completed ? '✓ Completed' : 'Pending Session'}
              </span>

              {!sess.completed && (
                <button
                  onClick={() => handleOpenComplete(sess)}
                  className="px-3.5 py-1.5 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white shadow-sm transition flex items-center space-x-1.5 cursor-pointer"
                >
                  <CheckCircle2 className="w-3.5 h-3.5" />
                  <span>Conduct & Complete</span>
                </button>
              )}
            </div>
          </div>
        ))}
      </div>

      {/* Session Notes Modal */}
      {selectedSessionForNotes && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className={`max-w-md w-full rounded-3xl p-6 border shadow-2xl space-y-4 animate-in zoom-in-95 ${cardBg}`}>
            <div className="flex items-center justify-between border-b pb-3 border-slate-200 dark:border-slate-800">
              <div>
                <h3 className={`font-bold text-base ${textPrimary}`}>Complete Coaching Session</h3>
                <p className={`text-xs ${textSecondary}`}>{selectedSessionForNotes.traineeName} • {selectedSessionForNotes.focusArea}</p>
              </div>
              <button
                onClick={() => setSelectedSessionForNotes(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-2">
              <label className={`text-xs font-bold ${textPrimary}`}>Coaching Notes & Observations:</label>
              <textarea
                rows={4}
                value={sessionNotesInput}
                onChange={(e) => setSessionNotesInput(e.target.value)}
                placeholder="Log sign adjustments made, joint angle observations, or student feedback..."
                className={`w-full p-3 rounded-xl text-xs border outline-none transition ${
                  isLight ? 'bg-white border-slate-200 text-slate-900 focus:border-emerald-500' : 'bg-slate-950 border-slate-800 text-slate-100 focus:border-emerald-500'
                }`}
              />
            </div>

            <div className="flex justify-end space-x-2 pt-2">
              <button
                onClick={() => setSelectedSessionForNotes(null)}
                className="px-4 py-2 rounded-xl text-xs font-bold bg-slate-800 hover:bg-slate-700 text-slate-200 cursor-pointer"
              >
                Cancel
              </button>
              <button
                onClick={handleSaveAndComplete}
                className="px-4 py-2 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white cursor-pointer"
              >
                Save & Complete
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
