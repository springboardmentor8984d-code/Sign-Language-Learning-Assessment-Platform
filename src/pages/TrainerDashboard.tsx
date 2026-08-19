import React, { useState } from 'react';
import { 
  Heart, 
  CheckCircle2, 
  RotateCcw, 
  Save, 
  UserCheck, 
  ArrowUpRight, 
  BookOpen, 
  Layers, 
  Calendar 
} from 'lucide-react';
import { useLighting } from '../context/LightingContext';
import { useAuth } from '../context/AuthContext';
import { Trainee, AccommodationProfile, TrainingSession, Assignment, StudentSubmission } from '../types/trainer';
import { DEFAULT_PROFILES, INITIAL_TRAINEES, INITIAL_SESSIONS, INITIAL_SUBMISSIONS } from '../data/trainerData';
import { LearnersTab } from '../components/trainer/LearnersTab';
import { AssignmentsTab } from '../components/trainer/AssignmentsTab';
import { PracticeProfilesTab } from '../components/trainer/PracticeProfilesTab';
import { SessionsTab } from '../components/trainer/SessionsTab';

export const TrainerDashboard: React.FC = () => {
  const { setCameraLighting, theme } = useLighting();
  const { assignments, createAssignment, updateAssignment, deleteAssignment } = useAuth();

  const isLight = theme === 'light';
  const isAmoled = theme === 'amoled';

  // Navigation tab state: replaced old calibration studio with assignments
  const [activeTab, setActiveTab] = useState<'trainees' | 'assignments' | 'lab' | 'sessions'>('trainees');

  // Core Data States
  const [trainees, setTrainees] = useState<Trainee[]>(INITIAL_TRAINEES);
  const [profiles, setProfiles] = useState<AccommodationProfile[]>(DEFAULT_PROFILES);
  const [sessions, setSessions] = useState<TrainingSession[]>(INITIAL_SESSIONS);
  const [submissions, setSubmissions] = useState<StudentSubmission[]>(INITIAL_SUBMISSIONS);

  // Toast Notification
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  const showToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(null), 3500);
  };

  // Trainee Profile Assignment
  const handleAssignProfile = (traineeId: string, profileId: string) => {
    setTrainees(prev => prev.map(t => {
      if (t.id === traineeId) {
        return { ...t, profileId, lastSession: 'Just now' };
      }
      return t;
    }));
    const profile = profiles.find(p => p.id === profileId);
    showToast(`Assigned ${profile?.name || 'Profile'} to ${trainees.find(t => t.id === traineeId)?.name}`);
  };

  // Apply Practice Profile Preset
  const handleApplyProfile = (p: AccommodationProfile) => {
    setCameraLighting(p.lightingPreset);
    showToast(`Loaded preset profile: ${p.name}`);
  };

  // Reset to Defaults
  const handleResetDefaults = () => {
    setTrainees(INITIAL_TRAINEES);
    setProfiles(DEFAULT_PROFILES);
    setSessions(INITIAL_SESSIONS);
    setAssignments(INITIAL_ASSIGNMENTS);
    setSubmissions(INITIAL_SUBMISSIONS);
    setCameraLighting('boost');
    showToast('Reset trainer portal to default curriculum and profiles.');
  };

  // Session Completion
  const handleCompleteSession = (sessionId: string, notes: string) => {
    setSessions(prev => prev.map(s => {
      if (s.id === sessionId) {
        return { ...s, completed: true, trainerNotes: notes || 'Session successfully completed with tailored guidance.' };
      }
      return s;
    }));
    showToast('1:1 coaching session marked as completed.');
  };

  // Submission Grading Actions
  const handleApproveSubmission = (submissionId: string, feedback: string) => {
    setSubmissions(prev => prev.map(s => {
      if (s.id === submissionId) {
        return {
          ...s,
          status: 'Approved',
          trainerFeedback: feedback || s.trainerFeedback || 'Great accuracy and smooth gesture transitions!'
        };
      }
      return s;
    }));
    showToast('Submission approved and Sign Mastery recorded!');
  };

  const handleRequestRevision = (submissionId: string, feedback: string) => {
    setSubmissions(prev => prev.map(s => {
      if (s.id === submissionId) {
        return {
          ...s,
          status: 'Needs Revision',
          trainerFeedback: feedback || 'Please review finger orientation and re-record.'
        };
      }
      return s;
    }));
    showToast('Revision request sent to student with coaching notes.');
  };

  // Create Assignment Action
  const handleCreateAssignment = (newAssignment: Omit<Assignment, 'id' | 'submittedCount' | 'status'>) => {
    const created = createAssignment({
      ...newAssignment,
      creatorRole: 'Accessibility Trainer'
    });
    showToast(`Published new assignment: "${created.title}"`);
  };

  // Update Assignment Action
  const handleUpdateAssignment = (updatedAssignment: Assignment) => {
    updateAssignment(updatedAssignment.id, updatedAssignment);
    showToast(`Updated assignment: "${updatedAssignment.title}"`);
  };

  // Delete Assignment Action
  const handleDeleteAssignment = (assignmentId: string) => {
    deleteAssignment(assignmentId);
    showToast('Assignment removed successfully.');
  };

  // Shared Theme Styling
  const cardBg = isLight 
    ? 'bg-white border-slate-200 shadow-sm' 
    : isAmoled 
      ? 'bg-black border-slate-800' 
      : 'bg-slate-900 border-slate-800';

  const subCardBg = isLight
    ? 'bg-slate-50 border-slate-200'
    : isAmoled
      ? 'bg-slate-950 border-slate-900'
      : 'bg-slate-950/70 border-slate-800/80';

  const textPrimary = isLight ? 'text-slate-900' : 'text-white';
  const textSecondary = isLight ? 'text-slate-600' : 'text-slate-400';
  const textMuted = isLight ? 'text-slate-400' : 'text-slate-500';

  const pendingGradingCount = submissions.filter(s => s.status === 'Pending Review').length;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 animate-in fade-in">
      
      {/* Toast Notification */}
      {toastMessage && (
        <div className="fixed bottom-6 right-6 z-50 bg-emerald-600 text-white px-4 py-3 rounded-2xl shadow-2xl flex items-center space-x-2.5 animate-in slide-in-from-bottom-5">
          <CheckCircle2 className="w-5 h-5 text-emerald-200 shrink-0" />
          <span className="text-sm font-medium">{toastMessage}</span>
        </div>
      )}

      {/* Header Banner */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-xs font-bold uppercase tracking-wider bg-emerald-500/15 text-emerald-400 border border-emerald-500/30 px-3 py-0.5 rounded-full inline-flex items-center space-x-1.5">
              <Heart className="w-3.5 h-3.5" />
              <span>Trainer Portal</span>
            </span>
          </div>

          <h1 className={`text-2xl sm:text-3xl font-bold mt-2 ${textPrimary}`}>
            Trainer Dashboard
          </h1>
          <p className={`text-sm mt-1 ${textSecondary}`}>
            Help learners practice comfortably with custom gesture settings, assign signing tasks, and grade student submissions.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={handleResetDefaults}
            className={`px-3.5 py-2 rounded-xl text-xs font-bold border transition flex items-center space-x-1.5 cursor-pointer ${
              isLight 
                ? 'bg-white border-slate-200 text-slate-700 hover:bg-slate-50' 
                : 'bg-slate-800 border-slate-700 text-slate-200 hover:bg-slate-700'
            }`}
          >
            <RotateCcw className="w-3.5 h-3.5 text-slate-400" />
            <span>Reset Defaults</span>
          </button>

          <button
            onClick={() => {
              showToast('Trainer settings & curriculum synchronized across all learners!');
            }}
            className="px-4 py-2 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white shadow-lg shadow-emerald-600/20 transition flex items-center space-x-2 cursor-pointer"
          >
            <Save className="w-4 h-4" />
            <span>Save All Changes</span>
          </button>
        </div>
      </div>

      {/* Interactive Quick Metrics Overview */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Metric 1: Learners */}
        <button
          onClick={() => setActiveTab('trainees')}
          className={`border rounded-2xl p-5 text-left transition-all duration-200 cursor-pointer ${cardBg} ${
            activeTab === 'trainees' ? 'ring-2 ring-emerald-500 shadow-md' : 'hover:border-emerald-500/50'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className={`text-xs font-bold uppercase tracking-wide ${textMuted}`}>Learners Assigned</span>
            <div className="w-8 h-8 rounded-xl bg-emerald-500/10 text-emerald-400 flex items-center justify-center">
              <UserCheck className="w-4 h-4" />
            </div>
          </div>
          <p className={`text-3xl font-black mt-2 font-mono ${textPrimary}`}>{trainees.length}</p>
          <div className="flex items-center space-x-1.5 mt-1.5 text-xs text-emerald-400 font-medium">
            <ArrowUpRight className="w-3.5 h-3.5" />
            <span>All students active</span>
          </div>
        </button>

        {/* Metric 2: Assignments & Grading */}
        <button
          onClick={() => setActiveTab('assignments')}
          className={`border rounded-2xl p-5 text-left transition-all duration-200 cursor-pointer ${cardBg} ${
            activeTab === 'assignments' ? 'ring-2 ring-emerald-500 shadow-md' : 'hover:border-emerald-500/50'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className={`text-xs font-bold uppercase tracking-wide ${textMuted}`}>Assignments & Grading</span>
            <div className="w-8 h-8 rounded-xl bg-emerald-500/10 text-emerald-400 flex items-center justify-center">
              <BookOpen className="w-4 h-4" />
            </div>
          </div>
          <p className="text-3xl font-black mt-2 font-mono text-emerald-400">
            {assignments.length}
          </p>
          <div className="flex items-center space-x-1.5 mt-1.5 text-xs text-amber-400 font-medium">
            <ArrowUpRight className="w-3.5 h-3.5" />
            <span>{pendingGradingCount} pending grading</span>
          </div>
        </button>

        {/* Metric 3: Practice Profiles */}
        <button
          onClick={() => setActiveTab('lab')}
          className={`border rounded-2xl p-5 text-left transition-all duration-200 cursor-pointer ${cardBg} ${
            activeTab === 'lab' ? 'ring-2 ring-indigo-500 shadow-md' : 'hover:border-indigo-500/50'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className={`text-xs font-bold uppercase tracking-wide ${textMuted}`}>Practice Profiles</span>
            <div className="w-8 h-8 rounded-xl bg-indigo-500/10 text-indigo-400 flex items-center justify-center">
              <Layers className="w-4 h-4" />
            </div>
          </div>
          <p className={`text-3xl font-black mt-2 font-mono ${textPrimary}`}>{profiles.length}</p>
          <div className={`text-xs mt-1.5 ${textSecondary}`}>
            <span>Custom setups for learners</span>
          </div>
        </button>

        {/* Metric 4: 1:1 Sessions */}
        <button
          onClick={() => setActiveTab('sessions')}
          className={`border rounded-2xl p-5 text-left transition-all duration-200 cursor-pointer ${cardBg} ${
            activeTab === 'sessions' ? 'ring-2 ring-amber-500 shadow-md' : 'hover:border-amber-500/50'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className={`text-xs font-bold uppercase tracking-wide ${textMuted}`}>1:1 Live Sessions</span>
            <div className="w-8 h-8 rounded-xl bg-amber-500/10 text-amber-400 flex items-center justify-center">
              <Calendar className="w-4 h-4" />
            </div>
          </div>
          <p className="text-3xl font-black mt-2 font-mono text-amber-400">
            {sessions.filter(s => !s.completed).length}
          </p>
          <div className={`text-xs mt-1.5 ${textSecondary}`}>
            <span>Next session: {sessions.find(s => !s.completed)?.time || 'None'}</span>
          </div>
        </button>
      </div>

      {/* Main Natural Tab Navigation Bar */}
      <div className={`p-1.5 rounded-2xl flex flex-wrap items-center gap-1.5 border shadow-sm ${
        isLight ? 'bg-slate-100/90 border-slate-200/80' : 'bg-slate-900/90 border-slate-800'
      }`}>
        <button
          onClick={() => setActiveTab('trainees')}
          className={`px-4 py-2.5 rounded-xl text-xs font-semibold transition-all duration-150 flex items-center space-x-2 cursor-pointer ${
            activeTab === 'trainees'
              ? isLight
                ? 'bg-white text-emerald-700 shadow-sm border border-slate-200/80'
                : 'bg-slate-800 text-emerald-300 shadow-sm border border-slate-700'
              : isLight
                ? 'text-slate-600 hover:text-slate-900 hover:bg-white/60'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
          }`}
        >
          <UserCheck className="w-4 h-4" />
          <span>Learners</span>
          <span className={`text-[11px] px-2 py-0.5 rounded-full ${
            activeTab === 'trainees'
              ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 font-bold'
              : isLight ? 'bg-slate-200 text-slate-600' : 'bg-slate-800 text-slate-400'
          }`}>
            {trainees.length}
          </span>
        </button>

        <button
          onClick={() => setActiveTab('lab')}
          className={`px-4 py-2.5 rounded-xl text-xs font-semibold transition-all duration-150 flex items-center space-x-2 cursor-pointer ${
            activeTab === 'lab'
              ? isLight
                ? 'bg-white text-indigo-700 shadow-sm border border-slate-200/80'
                : 'bg-slate-800 text-indigo-300 shadow-sm border border-slate-700'
              : isLight
                ? 'text-slate-600 hover:text-slate-900 hover:bg-white/60'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
          }`}
        >
          <Layers className="w-4 h-4" />
          <span>Practice Profiles</span>
          <span className={`text-[11px] px-2 py-0.5 rounded-full ${
            activeTab === 'lab'
              ? 'bg-indigo-500/15 text-indigo-600 dark:text-indigo-400 font-bold'
              : isLight ? 'bg-slate-200 text-slate-600' : 'bg-slate-800 text-slate-400'
          }`}>
            {profiles.length}
          </span>
        </button>

        {/* New Assignments & Grading Tab */}
        <button
          onClick={() => setActiveTab('assignments')}
          className={`px-4 py-2.5 rounded-xl text-xs font-semibold transition-all duration-150 flex items-center space-x-2 cursor-pointer ${
            activeTab === 'assignments'
              ? isLight
                ? 'bg-white text-emerald-700 shadow-sm border border-slate-200/80'
                : 'bg-slate-800 text-emerald-300 shadow-sm border border-slate-700'
              : isLight
                ? 'text-slate-600 hover:text-slate-900 hover:bg-white/60'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
          }`}
        >
          <BookOpen className="w-4 h-4" />
          <span>Assignments & Grading</span>
          {pendingGradingCount > 0 ? (
            <span className="text-[10px] px-2 py-0.5 rounded-full font-bold bg-amber-500/20 text-amber-500 dark:text-amber-400">
              {pendingGradingCount} to grade
            </span>
          ) : (
            <span className={`text-[11px] px-2 py-0.5 rounded-full ${
              activeTab === 'assignments'
                ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 font-bold'
                : isLight ? 'bg-slate-200 text-slate-600' : 'bg-slate-800 text-slate-400'
            }`}>
              {assignments.length}
            </span>
          )}
        </button>

        <button
          onClick={() => setActiveTab('sessions')}
          className={`px-4 py-2.5 rounded-xl text-xs font-semibold transition-all duration-150 flex items-center space-x-2 cursor-pointer ${
            activeTab === 'sessions'
              ? isLight
                ? 'bg-white text-amber-700 shadow-sm border border-slate-200/80'
                : 'bg-slate-800 text-amber-300 shadow-sm border border-slate-700'
              : isLight
                ? 'text-slate-600 hover:text-slate-900 hover:bg-white/60'
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/50'
          }`}
        >
          <Calendar className="w-4 h-4" />
          <span>1:1 Sessions</span>
          <span className={`text-[11px] px-2 py-0.5 rounded-full ${
            activeTab === 'sessions'
              ? 'bg-amber-500/15 text-amber-600 dark:text-amber-400 font-bold'
              : isLight ? 'bg-slate-200 text-slate-600' : 'bg-slate-800 text-slate-400'
          }`}>
            {sessions.filter(s => !s.completed).length}
          </span>
        </button>
      </div>

      {/* Tab 1: Learners & Accommodations */}
      {activeTab === 'trainees' && (
        <LearnersTab
          trainees={trainees}
          profiles={profiles}
          isLight={isLight}
          cardBg={cardBg}
          subCardBg={subCardBg}
          textPrimary={textPrimary}
          textSecondary={textSecondary}
          textMuted={textMuted}
          onAssignProfile={handleAssignProfile}
        />
      )}

      {/* Tab 2: Practice Profiles Library */}
      {activeTab === 'lab' && (
        <PracticeProfilesTab
          profiles={profiles}
          isLight={isLight}
          cardBg={cardBg}
          subCardBg={subCardBg}
          textPrimary={textPrimary}
          textSecondary={textSecondary}
          textMuted={textMuted}
          onApplyProfile={handleApplyProfile}
        />
      )}

      {/* Tab 3: Assignments & Grading */}
      {activeTab === 'assignments' && (
        <AssignmentsTab
          assignments={assignments}
          submissions={submissions}
          isLight={isLight}
          cardBg={cardBg}
          subCardBg={subCardBg}
          textPrimary={textPrimary}
          textSecondary={textSecondary}
          textMuted={textMuted}
          onApproveSubmission={handleApproveSubmission}
          onRequestRevision={handleRequestRevision}
          onCreateAssignment={handleCreateAssignment}
          onUpdateAssignment={handleUpdateAssignment}
          onDeleteAssignment={handleDeleteAssignment}
        />
      )}

      {/* Tab 4: 1:1 Live Training Sessions */}
      {activeTab === 'sessions' && (
        <SessionsTab
          sessions={sessions}
          isLight={isLight}
          cardBg={cardBg}
          subCardBg={subCardBg}
          textPrimary={textPrimary}
          textSecondary={textSecondary}
          textMuted={textMuted}
          onCompleteSession={handleCompleteSession}
          onScheduleSession={() => showToast('New 1:1 coaching session scheduled!')}
        />
      )}

    </div>
  );
};
