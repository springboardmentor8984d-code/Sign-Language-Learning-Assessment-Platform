import React, { useState } from 'react';
import { User, ShieldCheck, Eye, Users, Save, CheckCircle2 } from 'lucide-react';

export function RoleProfileSettings({ userRole = 'Learner' }) {
  const savedName = localStorage.getItem('user_name') || 'Alex Morgan';
  const nameParts = savedName.split(' ');

  const [firstName, setFirstName] = useState(nameParts[0] || 'Alex');
  const [lastName, setLastName] = useState(nameParts.slice(1).join(' ') || 'Morgan');
  const [bio, setBio] = useState('Dedicated to pursuing ASL fluency and effective communication.');
  const [skillLevel, setSkillLevel] = useState('Beginner');
  const [targetHours, setTargetHours] = useState(5);
  
  // Instructor specific states
  const [classroomName, setClassroomName] = useState('ASL 101 - Morning Track');
  const [officeHours, setOfficeHours] = useState('Mon / Wed 2:00 PM - 4:00 PM');
  const [maxCapacity, setMaxCapacity] = useState(30);

  // Accessibility Trainer specific states
  const [contrastMode, setContrastMode] = useState('Normal');
  const [enlargedCanvas, setEnlargedCanvas] = useState(true);
  const [motionTolerance, setMotionTolerance] = useState('Standard');
  const [voiceGenderPref, setVoiceGenderPref] = useState('Natural Female');

  // Admin specific states
  const [auditLogging, setAuditLogging] = useState(true);
  const [wsRateLimit, setWsRateLimit] = useState(60);

  const [savedMsg, setSavedMsg] = useState('');

  const handleSave = (e) => {
    e.preventDefault();
    localStorage.setItem('user_name', `${firstName} ${lastName}`);
    setSavedMsg(`${userRole} profile settings updated successfully!`);
    setTimeout(() => setSavedMsg(''), 3000);
  };

  return (
    <div className="space-y-6 animate-fade-in text-slate-800 dark:text-slate-100 transition-colors duration-300">
      <div>
        <div className="flex items-center space-x-3">
          <div className="p-2.5 bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 rounded-xl">
            {userRole === 'Instructor' ? <Users className="w-6 h-6" /> :
             userRole === 'Trainer' || userRole === 'Accessibility Trainer' ? <Eye className="w-6 h-6" /> :
             userRole === 'Admin' ? <ShieldCheck className="w-6 h-6" /> : <User className="w-6 h-6" />}
          </div>
          <div>
            <h2 className="text-2xl font-bold text-slate-900 dark:text-white">{userRole} Profile Settings</h2>
            <p className="text-slate-500 dark:text-slate-400 text-sm mt-0.5">Customize preferences, role authorizations, and operational parameters.</p>
          </div>
        </div>
      </div>

      {savedMsg && (
        <div className="p-4 bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300 rounded-xl text-sm font-bold flex items-center space-x-2 shadow-sm">
          <CheckCircle2 className="w-5 h-5 text-emerald-600 dark:text-emerald-400 shrink-0" />
          <span>{savedMsg}</span>
        </div>
      )}

      <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-2xl p-6 shadow-sm hover:shadow-md transition-all duration-200">
        <form onSubmit={handleSave} className="space-y-6">
          
          {/* General Basic Details */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">First Name</label>
              <input 
                type="text" 
                value={firstName} 
                onChange={(e) => setFirstName(e.target.value)}
                className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl py-2.5 px-3.5 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500 transition text-sm font-medium"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Last Name</label>
              <input 
                type="text" 
                value={lastName} 
                onChange={(e) => setLastName(e.target.value)}
                className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl py-2.5 px-3.5 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500 transition text-sm font-medium"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Bio / Profile Summary</label>
            <textarea 
              rows="2" 
              value={bio}
              onChange={(e) => setBio(e.target.value)}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl py-2.5 px-3.5 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500 transition text-sm"
            />
          </div>

          {/* DYNAMIC ROLE SPECIFIC SECTIONS */}

          {/* LEARNER ROLE */}
          {(userRole === 'Learner' || userRole === 'User') && (
            <div className="pt-4 border-t border-slate-100 dark:border-slate-800 space-y-6">
              <h4 className="font-bold text-slate-900 dark:text-white text-sm text-indigo-700 dark:text-indigo-400 uppercase tracking-wider">Learner Practice Settings</h4>
              
              <div>
                <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">Proficiency Goal Level</label>
                <div className="flex space-x-2">
                  {['Beginner', 'Intermediate', 'Advanced'].map((level) => (
                    <button
                      key={level}
                      type="button"
                      onClick={() => setSkillLevel(level)}
                      className={`px-4 py-2 text-xs font-bold rounded-xl transition ${
                        skillLevel === level 
                          ? 'bg-indigo-600 dark:bg-indigo-500 text-white shadow-sm' 
                          : 'bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 dark:hover:bg-slate-700'
                      }`}
                    >
                      {level}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <div className="flex justify-between items-center mb-1">
                  <label className="block text-sm font-medium text-slate-700 dark:text-slate-300">Target Practice Hours per Week</label>
                  <span className="text-sm font-bold text-indigo-600 dark:text-indigo-400">{targetHours} Hours</span>
                </div>
                <input 
                  type="range" 
                  min="1" 
                  max="20" 
                  value={targetHours}
                  onChange={(e) => setTargetHours(Number(e.target.value))}
                  className="w-full h-2 bg-slate-200 dark:bg-slate-700 rounded-lg appearance-none cursor-pointer accent-indigo-600 dark:accent-indigo-400"
                />
              </div>
            </div>
          )}

          {/* INSTRUCTOR ROLE */}
          {userRole === 'Instructor' && (
            <div className="pt-4 border-t border-slate-100 dark:border-slate-800 space-y-4">
              <h4 className="font-bold text-sm text-indigo-700 dark:text-indigo-400 uppercase tracking-wider">Instructor Classroom Settings</h4>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">Classroom Name</label>
                  <input 
                    type="text" 
                    value={classroomName}
                    onChange={(e) => setClassroomName(e.target.value)}
                    className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-2.5 text-slate-900 dark:text-white text-xs font-medium"
                  />
                </div>
                <div>
                  <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">Office Hours Schedule</label>
                  <input 
                    type="text" 
                    value={officeHours}
                    onChange={(e) => setOfficeHours(e.target.value)}
                    className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-2.5 text-slate-900 dark:text-white text-xs font-medium"
                  />
                </div>
              </div>
            </div>
          )}

          {/* ACCESSIBILITY TRAINER ROLE */}
          {(userRole === 'Trainer' || userRole === 'Accessibility Trainer') && (
            <div className="pt-4 border-t border-slate-100 dark:border-slate-800 space-y-4">
              <h4 className="font-bold text-sm text-indigo-700 dark:text-indigo-400 uppercase tracking-wider">Accessibility & Assistive Settings</h4>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">Contrast Mode</label>
                  <select 
                    value={contrastMode}
                    onChange={(e) => setContrastMode(e.target.value)}
                    className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-2.5 text-slate-900 dark:text-white text-xs font-medium"
                  >
                    <option value="Normal" className="dark:bg-slate-800">High-Contrast Light Mode</option>
                    <option value="Maximum" className="dark:bg-slate-800">Maximum Contrast (Black/Yellow Guidelines)</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">Voice Feedback Natural Pitch</label>
                  <select 
                    value={voiceGenderPref}
                    onChange={(e) => setVoiceGenderPref(e.target.value)}
                    className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-2.5 text-slate-900 dark:text-white text-xs font-medium"
                  >
                    <option value="Natural Female" className="dark:bg-slate-800">Natural Warm Female Voice</option>
                    <option value="Natural Male" className="dark:bg-slate-800">Natural Conversational Male Voice</option>
                  </select>
                </div>
              </div>

              <div className="flex items-center space-x-3 pt-2">
                <input 
                  type="checkbox" 
                  id="enlarged" 
                  checked={enlargedCanvas} 
                  onChange={(e) => setEnlargedCanvas(e.target.checked)}
                  className="h-4 w-4 accent-indigo-600 rounded"
                />
                <label htmlFor="enlarged" className="text-xs font-semibold text-slate-700 dark:text-slate-300">Enlarge skeleton joint canvas points by 150% for low vision accessibility</label>
              </div>
            </div>
          )}

          {/* ADMIN ROLE */}
          {userRole === 'Admin' && (
            <div className="pt-4 border-t border-slate-100 dark:border-slate-800 space-y-4">
              <h4 className="font-bold text-sm text-indigo-700 dark:text-indigo-400 uppercase tracking-wider">System Security & Audit Controls</h4>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 mb-1">WebSocket Frame Rate Limit (FPS)</label>
                  <input 
                    type="number" 
                    value={wsRateLimit}
                    onChange={(e) => setWsRateLimit(Number(e.target.value))}
                    className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl p-2.5 text-slate-900 dark:text-white text-xs font-medium"
                  />
                </div>

                <div className="flex items-center space-x-3 pt-5">
                  <input 
                    type="checkbox" 
                    id="audit" 
                    checked={auditLogging} 
                    onChange={(e) => setAuditLogging(e.target.checked)}
                    className="h-4 w-4 accent-indigo-600 rounded"
                  />
                  <label htmlFor="audit" className="text-xs font-semibold text-slate-700 dark:text-slate-300">Enable Comprehensive Audit Log Persistence</label>
                </div>
              </div>
            </div>
          )}

          {/* Save Button */}
          <div className="pt-2">
            <button 
              type="submit" 
              className="bg-indigo-600 hover:bg-indigo-700 text-white font-bold px-6 py-2.5 rounded-xl transition shadow-sm hover:shadow-md text-sm flex items-center gap-2 hover:-translate-y-0.5"
            >
              <Save className="w-4 h-4" /> Save {userRole} Settings
            </button>
          </div>

        </form>
      </div>
    </div>
  );
}
