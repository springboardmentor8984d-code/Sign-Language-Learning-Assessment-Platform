import React, { useState } from 'react';
import { Search, Check, Sliders, CheckCircle2, X } from 'lucide-react';
import { Trainee, AccommodationProfile } from '../../types/trainer';

interface LearnersTabProps {
  trainees: Trainee[];
  profiles: AccommodationProfile[];
  isLight: boolean;
  cardBg: string;
  subCardBg: string;
  textPrimary: string;
  textSecondary: string;
  textMuted: string;
  onAssignProfile: (traineeId: string, profileId: string) => void;
}

export const LearnersTab: React.FC<LearnersTabProps> = ({
  trainees,
  profiles,
  isLight,
  cardBg,
  subCardBg,
  textPrimary,
  textSecondary,
  textMuted,
  onAssignProfile
}) => {
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [selectedCategoryFilter, setSelectedCategoryFilter] = useState<string>('All');
  const [selectedTraineeForEdit, setSelectedTraineeForEdit] = useState<Trainee | null>(null);

  const filteredTrainees = trainees.filter(t => {
    const matchesSearch = t.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
      t.email.toLowerCase().includes(searchQuery.toLowerCase()) ||
      t.conditionNote.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesCategory = selectedCategoryFilter === 'All' || t.category === selectedCategoryFilter;
    return matchesSearch && matchesCategory;
  });

  return (
    <div className="space-y-6 animate-in fade-in">
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
        <div>
          <h2 className={`text-xl font-bold ${textPrimary}`}>Learners & Practice Profiles</h2>
          <p className={`text-xs mt-1 ${textSecondary}`}>
            View learning goals, accuracy scores, and practice settings for each student.
          </p>
        </div>

        <div className="relative">
          <Search className="w-4 h-4 absolute left-3 top-3 text-slate-400" />
          <input
            type="text"
            placeholder="Search student, goal or email..."
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            className={`pl-9 pr-4 py-2 rounded-xl text-xs border outline-none transition w-full sm:w-72 ${
              isLight 
                ? 'bg-white border-slate-200 text-slate-900 focus:border-emerald-500 shadow-xs' 
                : 'bg-slate-900 border-slate-800 text-slate-100 focus:border-emerald-500 shadow-xs'
            }`}
          />
        </div>
      </div>

      {/* Natural Category Filter Tabs for Learners */}
      <div className="flex flex-wrap items-center gap-2 pt-1 pb-1">
        {[
          { id: 'All', label: 'All Learners' },
          { id: 'Standard Practice', label: 'Standard Practice' },
          { id: 'Gentle Pace', label: 'Gentle Pace' },
          { id: 'High-Contrast Visual', label: 'High-Contrast Visual' },
          { id: 'Single-Hand', label: 'Single-Hand' },
          { id: 'Kids & Beginners', label: 'Kids & Beginners' }
        ].map((cat) => {
          const count = cat.id === 'All' ? trainees.length : trainees.filter(t => t.category === cat.id).length;
          const isSelected = selectedCategoryFilter === cat.id;
          return (
            <button
              key={cat.id}
              onClick={() => setSelectedCategoryFilter(cat.id)}
              className={`px-3.5 py-1.5 rounded-xl text-xs transition-all duration-150 flex items-center space-x-1.5 cursor-pointer border ${
                isSelected
                  ? 'bg-emerald-500/15 border-emerald-500/40 text-emerald-600 dark:text-emerald-300 font-semibold shadow-xs'
                  : isLight
                    ? 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                    : 'bg-slate-900 border-slate-800 text-slate-400 hover:bg-slate-800 hover:text-slate-200'
              }`}
            >
              <span>{cat.label}</span>
              <span className={`text-[10px] px-1.5 py-0.5 rounded-full ${
                isSelected 
                  ? 'bg-emerald-500/20 text-emerald-600 dark:text-emerald-300 font-bold' 
                  : isLight ? 'bg-slate-100 text-slate-500' : 'bg-slate-800 text-slate-400'
              }`}>
                {count}
              </span>
            </button>
          );
        })}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {filteredTrainees.map((t) => {
          const prof = profiles.find(p => p.id === t.profileId);
          return (
            <div 
              key={t.id}
              className={`border rounded-3xl p-5 shadow-xl flex flex-col justify-between space-y-4 transition hover:border-emerald-500/50 ${cardBg}`}
            >
              <div>
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-3">
                    <div className="w-10 h-10 rounded-2xl bg-emerald-500/15 text-emerald-400 font-bold font-mono flex items-center justify-center text-sm border border-emerald-500/30">
                      {t.avatar}
                    </div>
                    <div>
                      <h3 className={`font-bold text-sm ${textPrimary}`}>{t.name}</h3>
                      <p className={`text-[11px] ${textMuted}`}>{t.email}</p>
                    </div>
                  </div>

                  <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                    t.status === 'Active' ? 'bg-emerald-500/15 text-emerald-400' : 'bg-amber-500/15 text-amber-400'
                  }`}>
                    {t.status}
                  </span>
                </div>

                <div className="mt-3">
                  <span className="inline-flex items-center space-x-1.5 px-2.5 py-1 rounded-full text-[11px] font-bold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20">
                    <Check className="w-3 h-3" />
                    <span>{prof?.name || 'Custom Adaptation'}</span>
                  </span>
                </div>

                <p className={`text-xs mt-3 leading-relaxed ${textSecondary}`}>
                  {t.conditionNote}
                </p>

                <div className={`mt-3 p-3 rounded-xl border ${subCardBg} space-y-1.5`}>
                  <div className="flex items-center justify-between text-[11px]">
                    <span className={textMuted}>Target Goal:</span>
                    <span className={`font-medium ${textPrimary}`}>{t.currentGoal}</span>
                  </div>
                  <div className="flex items-center justify-between text-[11px]">
                    <span className={textMuted}>Sign Accuracy:</span>
                    <span className="font-bold text-teal-400">{t.accuracy}%</span>
                  </div>
                </div>
              </div>

              <div className="pt-2 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between">
                <span className={`text-[10px] ${textMuted}`}>Last evaluated: {t.lastSession}</span>
                <button
                  onClick={() => setSelectedTraineeForEdit(t)}
                  className="px-3 py-1.5 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white shadow-sm transition flex items-center space-x-1 cursor-pointer"
                >
                  <Sliders className="w-3 h-3" />
                  <span>Adjust Profile</span>
                </button>
              </div>
            </div>
          );
        })}
      </div>

      {/* Trainee Profile Assignment Modal */}
      {selectedTraineeForEdit && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className={`max-w-lg w-full rounded-3xl p-6 border shadow-2xl space-y-5 animate-in zoom-in-95 ${cardBg}`}>
            <div className="flex items-center justify-between border-b pb-3 border-slate-200 dark:border-slate-800">
              <div>
                <h3 className={`font-bold text-base ${textPrimary}`}>Select Practice Profile</h3>
                <p className={`text-xs ${textSecondary}`}>{selectedTraineeForEdit.name} ({selectedTraineeForEdit.email})</p>
              </div>
              <button
                onClick={() => setSelectedTraineeForEdit(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3">
              <label className={`text-xs font-bold ${textPrimary}`}>Choose Learning & Practice Style:</label>
              <div className="space-y-2">
                {profiles.map((p) => (
                  <div
                    key={p.id}
                    onClick={() => {
                      onAssignProfile(selectedTraineeForEdit.id, p.id);
                      setSelectedTraineeForEdit(null);
                    }}
                    className={`p-3.5 rounded-2xl border cursor-pointer transition flex items-center justify-between ${
                      selectedTraineeForEdit.profileId === p.id 
                        ? 'bg-emerald-500/15 border-emerald-500 text-emerald-300' 
                        : `${subCardBg} text-slate-300 hover:border-slate-600`
                    }`}
                  >
                    <div>
                      <div className="font-bold text-xs">{p.name}</div>
                      <div className="text-[11px] text-slate-400">{p.description}</div>
                      <div className="text-[10px] text-teal-400 mt-1 font-mono">
                        {p.holdBuffer}s hold time • {(p.dampingFactor * 100).toFixed(0)}% smoothing • {p.toleranceThreshold}% match tolerance
                      </div>
                    </div>
                    {selectedTraineeForEdit.profileId === p.id && (
                      <CheckCircle2 className="w-5 h-5 text-emerald-400 shrink-0 ml-2" />
                    )}
                  </div>
                ))}
              </div>
            </div>

            <div className="flex justify-end space-x-2 pt-2">
              <button
                onClick={() => setSelectedTraineeForEdit(null)}
                className="px-4 py-2 rounded-xl text-xs font-bold bg-slate-800 hover:bg-slate-700 text-slate-200 cursor-pointer"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
