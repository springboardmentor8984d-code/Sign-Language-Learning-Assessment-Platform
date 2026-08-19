import React, { useState } from 'react';
import { Layers, Check } from 'lucide-react';
import { AccommodationProfile } from '../../types/trainer';

interface PracticeProfilesTabProps {
  profiles: AccommodationProfile[];
  isLight: boolean;
  cardBg: string;
  subCardBg: string;
  textPrimary: string;
  textSecondary: string;
  textMuted: string;
  onApplyProfile: (profile: AccommodationProfile) => void;
}

export const PracticeProfilesTab: React.FC<PracticeProfilesTabProps> = ({
  profiles,
  isLight,
  cardBg,
  textPrimary,
  textSecondary,
  textMuted,
  onApplyProfile
}) => {
  const [selectedProfileCategory, setSelectedProfileCategory] = useState<string>('All');

  const filteredProfiles = profiles.filter(p => {
    if (selectedProfileCategory === 'All') return true;
    return p.category === selectedProfileCategory;
  });

  return (
    <div className="space-y-6 animate-in fade-in">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className={`text-xl font-bold flex items-center space-x-2 ${textPrimary}`}>
            <Layers className="w-5 h-5 text-indigo-500" />
            <span>Practice Profiles</span>
          </h2>
          <p className={`text-xs mt-1 ${textSecondary}`}>
            Pre-set learning styles and accommodation configurations for different student needs, gesture speeds, and hand sizes.
          </p>
        </div>
      </div>

      {/* Natural Category Filter Tabs for Practice Profiles */}
      <div className="flex flex-wrap items-center gap-2 pt-1 pb-1">
        {[
          { id: 'All', label: 'All Profiles' },
          { id: 'Motion Assist', label: 'Motion Assist' },
          { id: 'Pacing', label: 'Pacing & Hold' },
          { id: 'Visual & Sound', label: 'Visual & Sound' },
          { id: 'Hand Options', label: 'Hand Options' },
          { id: 'Hand Size', label: 'Hand Size' }
        ].map((cat) => {
          const count = cat.id === 'All' ? profiles.length : profiles.filter(p => p.category === cat.id).length;
          const isSelected = selectedProfileCategory === cat.id;
          return (
            <button
              key={cat.id}
              onClick={() => setSelectedProfileCategory(cat.id)}
              className={`px-3.5 py-1.5 rounded-xl text-xs transition-all duration-150 flex items-center space-x-1.5 cursor-pointer border ${
                isSelected
                  ? 'bg-indigo-500/15 border-indigo-500/40 text-indigo-600 dark:text-indigo-300 font-semibold shadow-xs'
                  : isLight
                    ? 'bg-white border-slate-200 text-slate-600 hover:bg-slate-50 hover:text-slate-900'
                    : 'bg-slate-900 border-slate-800 text-slate-400 hover:bg-slate-800 hover:text-slate-200'
              }`}
            >
              <span>{cat.label}</span>
              <span className={`text-[10px] px-1.5 py-0.5 rounded-full ${
                isSelected 
                  ? 'bg-indigo-500/20 text-indigo-600 dark:text-indigo-300 font-bold' 
                  : isLight ? 'bg-slate-100 text-slate-500' : 'bg-slate-800 text-slate-400'
              }`}>
                {count}
              </span>
            </button>
          );
        })}
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {filteredProfiles.map((prof) => (
          <div 
            key={prof.id}
            className={`border rounded-3xl p-6 shadow-xl flex flex-col justify-between space-y-4 transition hover:border-emerald-500/50 ${cardBg}`}
          >
            <div>
              <div className="flex items-center justify-between">
                <span className="text-[10px] font-bold uppercase tracking-wider bg-indigo-500/10 text-indigo-500 dark:text-indigo-400 border border-indigo-500/30 px-2.5 py-0.5 rounded-full">
                  {prof.category}
                </span>
                <span className="text-xs text-slate-400 font-mono">
                  {prof.studentCount} students using this
                </span>
              </div>

              <h3 className={`font-bold text-base mt-3 ${textPrimary}`}>{prof.name}</h3>
              <p className={`text-xs mt-1 leading-relaxed ${textSecondary}`}>
                {prof.description}
              </p>

              <div className="mt-4 pt-3 border-t border-slate-200 dark:border-slate-800 grid grid-cols-2 gap-2 text-[11px] font-mono">
                <div className="text-slate-400">
                  Hold Time: <span className="font-bold text-emerald-400">{prof.holdBuffer}s</span>
                </div>
                <div className="text-slate-400">
                  Smoothing: <span className="font-bold text-teal-400">{(prof.dampingFactor * 100).toFixed(0)}%</span>
                </div>
                <div className="text-slate-400">
                  Flexibility: <span className="font-bold text-sky-400">{prof.toleranceThreshold}%</span>
                </div>
                <div className="text-slate-400">
                  Hand Lines: <span className="font-bold text-indigo-400">{prof.wireframeThickness}px</span>
                </div>
              </div>
            </div>

            <button
              onClick={() => onApplyProfile(prof)}
              className="w-full py-2.5 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white shadow-md shadow-emerald-600/20 transition flex items-center justify-center space-x-2 cursor-pointer"
            >
              <Check className="w-3.5 h-3.5" />
              <span>Use This Profile</span>
            </button>
          </div>
        ))}
      </div>
    </div>
  );
};
