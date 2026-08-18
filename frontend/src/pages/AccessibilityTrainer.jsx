import React, { useState, useEffect } from 'react';
import { Eye, Award, Sliders, BookPlus, Clock } from 'lucide-react';
import { CourseStudioModal } from '../components/CourseStudioModal';
import { getCoursesForRole } from '../utils/courseCatalog';

export const AccessibilityTrainer = ({ userId = '1', userRole = 'Trainer' }) => {
  const [isStudioOpen, setIsStudioOpen] = useState(false);
  const [authoredCourses, setAuthoredCourses] = useState([]);
  const [assistiveSettings, setAssistiveSettings] = useState({
    highContrast: true,
    reducedSpeed: false,
    audioSubtitles: true,
    enlargedCanvas: true
  });

  const [data, setData] = useState({
    accommodations: {
      high_contrast_users: 12,
      reduced_speed_motor_users: 6,
      subtitles_audio_desc_users: 18,
      large_canvas_guides_users: 9
    },
    certifications: [
      { name: 'Alex Morgan', cert: 'ASL Alphabet Basics', progress: 100, target: '2026-08-10' },
      { name: 'Elena Rostova', cert: 'Essential Conversational Signs', progress: 70, target: '2026-08-15' },
      { name: 'Marcus Vance', cert: 'Emergency & Help Signs', progress: 45, target: '2026-09-10' }
    ]
  });

  useEffect(() => {
    const localAuthored = getCoursesForRole('Trainer', userId);
    setAuthoredCourses(localAuthored);

    fetch(`http://localhost:8000/api/v1/courses/?role=Trainer&user_id=${userId}`)
      .then(res => res.json())
      .then(courses => {
        if (Array.isArray(courses)) {
          const ownCourses = courses.filter(course => Number(course.created_by_id) === Number(userId));
          setAuthoredCourses([...ownCourses, ...localAuthored.filter(local => !ownCourses.some(course => course.id === local.id || course.title === local.title))]);
        }
      })
      .catch(err => console.log('Using local trainer course submissions:', err));

    fetch('http://localhost:8000/api/v1/analytics/accessibility')
      .then(res => res.json())
      .then(result => {
        if (result && result.certifications) {
          setData(result);
        }
      })
      .catch(err => console.log('Using default accessibility data:', err));
  }, [userId]);

  const toggleSetting = (key) => {
    setAssistiveSettings(prev => ({
      ...prev,
      [key]: !prev[key]
    }));
  };

  return (
    <div className="space-y-6 animate-fade-in text-slate-800 dark:text-slate-100 transition-colors duration-300">
      {isStudioOpen && (
        <CourseStudioModal
          isOpen={isStudioOpen}
          onClose={() => setIsStudioOpen(false)}
          onCourseCreated={(course) => setAuthoredCourses(prev => [course, ...prev.filter(item => item.id !== course.id)])}
          creatorUserId={userId}
          creatorRole={userRole}
        />
      )}

      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Accessibility Program & Assistive Trainer</h2>
          <p className="text-slate-500 dark:text-slate-400 text-sm mt-0.5">Manage accommodation needs, monitor accessibility outcomes, and submit adapted courses for admin approval.</p>
        </div>

        <button
          type="button"
          onClick={() => setIsStudioOpen(true)}
          className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-bold shadow-sm transition flex items-center gap-1.5 hover:-translate-y-0.5"
        >
          <BookPlus className="w-4 h-4" /> Create Adapted Course
        </button>
      </div>

      {/* Assistive Controls & Accommodation Stats */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {/* Active Accommodation Modes */}
        <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4 hover:shadow-md transition-all duration-200">
          <div className="flex items-center space-x-2.5 pb-2 border-b border-slate-100 dark:border-slate-800">
            <Eye className="text-indigo-600 dark:text-indigo-400 w-5 h-5" />
            <h3 className="text-lg font-bold text-slate-900 dark:text-white">Active Accommodation Modes</h3>
          </div>

          <div className="space-y-3">
            <div className="flex items-center justify-between p-3 bg-slate-50 dark:bg-slate-800/60 rounded-xl border border-slate-200/60 dark:border-slate-700/60">
              <div>
                <p className="font-bold text-slate-800 dark:text-slate-200 text-sm">Contrast Enhancement</p>
                <p className="text-xs text-slate-500 dark:text-slate-400">High-visibility cobalt landmark overlays</p>
              </div>
              <span className="px-3 py-1 bg-indigo-100 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300 font-bold text-xs rounded-full">
                {data.accommodations.high_contrast_users} Users Active
              </span>
            </div>

            <div className="flex items-center justify-between p-3 bg-slate-50 dark:bg-slate-800/60 rounded-xl border border-slate-200/60 dark:border-slate-700/60">
              <div>
                <p className="font-bold text-slate-800 dark:text-slate-200 text-sm">Reduced Speed Rules (Motor Support)</p>
                <p className="text-xs text-slate-500 dark:text-slate-400">Extended hold thresholds for joint verification</p>
              </div>
              <span className="px-3 py-1 bg-indigo-100 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300 font-bold text-xs rounded-full">
                {data.accommodations.reduced_speed_motor_users} Users Active
              </span>
            </div>

            <div className="flex items-center justify-between p-3 bg-slate-50 dark:bg-slate-800/60 rounded-xl border border-slate-200/60 dark:border-slate-700/60">
              <div>
                <p className="font-bold text-slate-800 dark:text-slate-200 text-sm">Visual Caption Support</p>
                <p className="text-xs text-slate-500 dark:text-slate-400">Readable on-screen guidance for learners who prefer non-audio support</p>
              </div>
              <span className="px-3 py-1 bg-indigo-100 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300 font-bold text-xs rounded-full">
                {data.accommodations.subtitles_audio_desc_users} Users Active
              </span>
            </div>
          </div>
        </div>

        {/* Global Assistive Presets Toggle */}
        <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4 hover:shadow-md transition-all duration-200">
          <div className="flex items-center space-x-2.5 pb-2 border-b border-slate-100 dark:border-slate-800">
            <Sliders className="text-indigo-600 dark:text-indigo-400 w-5 h-5" />
            <h3 className="text-lg font-bold text-slate-900 dark:text-white">Sandbox Accommodation Controls</h3>
          </div>

          <div className="space-y-3 text-sm">
            <label className="flex items-center justify-between p-3 bg-slate-50 dark:bg-slate-800/60 rounded-xl cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 transition">
              <span className="font-semibold text-slate-700 dark:text-slate-300">Enforce High-Contrast Hand Lines</span>
              <input 
                type="checkbox"
                checked={assistiveSettings.highContrast}
                onChange={() => toggleSetting('highContrast')}
                className="w-4 h-4 accent-indigo-600 rounded"
              />
            </label>

            <label className="flex items-center justify-between p-3 bg-slate-50 dark:bg-slate-800/60 rounded-xl cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 transition">
              <span className="font-semibold text-slate-700 dark:text-slate-300">Dampened Motion Tolerance (+30% threshold)</span>
              <input 
                type="checkbox"
                checked={assistiveSettings.reducedSpeed}
                onChange={() => toggleSetting('reducedSpeed')}
                className="w-4 h-4 accent-indigo-600 rounded"
              />
            </label>

            <label className="flex items-center justify-between p-3 bg-slate-50 dark:bg-slate-800/60 rounded-xl cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 transition">
              <span className="font-semibold text-slate-700 dark:text-slate-300">Enable Visual Captions</span>
              <input 
                type="checkbox"
                checked={assistiveSettings.audioSubtitles}
                onChange={() => toggleSetting('audioSubtitles')}
                className="w-4 h-4 accent-indigo-600 rounded"
              />
            </label>
          </div>
        </div>
      </div>

      <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4 hover:shadow-md transition-all duration-200">
        <div className="flex items-center space-x-2.5 border-b border-slate-100 dark:border-slate-800 pb-3">
          <BookPlus className="text-indigo-600 dark:text-indigo-400 w-5 h-5" />
          <div>
            <h3 className="text-lg font-bold text-slate-900 dark:text-white">My Adapted Course Submissions</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">Trainer-authored courses become learner-visible only after admin approval.</p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {authoredCourses.length === 0 ? (
            <div className="md:col-span-2 p-5 bg-slate-50 dark:bg-slate-800/60 rounded-xl border border-slate-200 dark:border-slate-700 text-sm text-slate-500 dark:text-slate-400">
              No adapted courses submitted yet.
            </div>
          ) : authoredCourses.map(course => (
            <div key={course.id} className="p-4 bg-slate-50 dark:bg-slate-800/60 rounded-xl border border-slate-200 dark:border-slate-700/60 flex items-start justify-between gap-3">
              <div>
                <h4 className="font-bold text-slate-900 dark:text-white text-sm">{course.title}</h4>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 line-clamp-2">{course.description}</p>
                <div className="flex items-center gap-2 mt-2 text-xs text-slate-500 dark:text-slate-400">
                  <span>{course.level || 'Beginner'}</span>
                  <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> {course.estimated_time || '2 Hours'}</span>
                </div>
              </div>
              <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold uppercase shrink-0 ${
                course.is_approved || course.status === 'approved'
                  ? 'bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300'
                  : 'bg-amber-100 dark:bg-amber-950 text-amber-800 dark:text-amber-300'
              }`}>
                {course.is_approved || course.status === 'approved' ? 'Approved' : 'Pending Review'}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Certification Tracker */}
      <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4 hover:shadow-md transition-all duration-200">
        <div className="flex items-center space-x-2.5">
          <Award className="text-emerald-600 dark:text-emerald-400 w-5 h-5" />
          <h3 className="text-lg font-bold text-slate-900 dark:text-white">Accessibility Program Certifications</h3>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {data.certifications.map((cert, index) => (
            <div key={index} className="p-4 bg-slate-50 dark:bg-slate-800/60 rounded-xl border border-slate-200/60 dark:border-slate-700/60 space-y-2">
              <div className="flex justify-between items-center font-bold">
                <span className="text-slate-900 dark:text-white">{cert.name}</span>
                <span className="text-indigo-600 dark:text-indigo-400">{cert.progress}%</span>
              </div>
              <p className="text-xs font-medium text-slate-600 dark:text-slate-400">{cert.cert}</p>
              <div className="w-full bg-slate-200 dark:bg-slate-700 rounded-full h-1.5 overflow-hidden">
                <div className="bg-emerald-500 h-full rounded-full" style={{ width: `${cert.progress}%` }}></div>
              </div>
              <p className="text-[11px] text-slate-400 dark:text-slate-500">Target Date: {cert.target}</p>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
};
