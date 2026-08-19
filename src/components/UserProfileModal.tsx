import React, { useState, useEffect } from 'react';
import { 
  X, Mail, Flame, Clock, 
  Settings, Save, LogOut, CheckCircle2, Sparkles, BookOpen,
  GraduationCap, Users, Shield, Sliders, CheckSquare,
  Eye, Volume2, ShieldCheck, Server, AlertTriangle, Layers,
  Calendar, Award, Activity, Lock, Cpu
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLighting, CameraLightingMode as LightingPreset } from '../context/LightingContext';
import { 
  LearningLevel, 
  UserRole,
  LearnerSpecificSettings,
  InstructorSpecificSettings,
  TrainerSpecificSettings,
  AdminSpecificSettings
} from '../types';

interface UserProfileModalProps {
  isOpen: boolean;
  onClose: () => void;
}

export const UserProfileModal: React.FC<UserProfileModalProps> = ({ isOpen, onClose }) => {
  const { currentUser, profile, scoreBreakdown, updateProfile, logout } = useAuth();
  const { cameraLighting, setCameraLighting } = useLighting();

  const [activeTab, setActiveTab] = useState<'profile' | 'settings'>('profile');
  const [savedSuccess, setSavedSuccess] = useState(false);

  // Common Profile State
  const [fullName, setFullName] = useState(currentUser?.full_name || '');
  const [bio, setBio] = useState(profile?.bio || '');

  // Learner Specific State
  const [preferredLanguage, setPreferredLanguage] = useState(profile?.preferred_language || 'American Sign Language (ASL)');
  const [learningLevel, setLearningLevel] = useState<LearningLevel>(profile?.learning_level || 'Beginner');
  const [dailyGoalMinutes, setDailyGoalMinutes] = useState<number>(profile?.role_settings?.learner?.daily_goal_minutes || 15);
  const [mirrorCamera, setMirrorCamera] = useState<boolean>(profile?.role_settings?.learner?.mirror_camera ?? true);
  const [audioFeedback, setAudioFeedback] = useState<'spoken_chime' | 'chime_only' | 'silent'>(
    profile?.role_settings?.learner?.audio_feedback || 'spoken_chime'
  );
  const [overlayMode, setOverlayMode] = useState<'detailed_mesh' | 'fingertips_only' | 'minimal'>(
    profile?.role_settings?.learner?.overlay_mode || 'detailed_mesh'
  );
  const [learnerLighting, setLearnerLighting] = useState<LightingPreset>(
    (profile?.role_settings?.learner?.lighting_mode as LightingPreset) || cameraLighting || 'boost'
  );

  // Instructor Specific State
  const [department, setDepartment] = useState(
    profile?.role_settings?.instructor?.department || 'Department of Deaf Studies & Sign Linguistics'
  );
  const [officeHours, setOfficeHours] = useState(
    profile?.role_settings?.instructor?.office_hours || 'Mon / Wed 2:00 PM – 4:30 PM (Virtual Studio)'
  );
  const [gradingRigor, setGradingRigor] = useState<'standard' | 'strict' | 'gentle'>(
    profile?.role_settings?.instructor?.grading_rigor || 'standard'
  );
  const [autoFlagThreshold, setAutoFlagThreshold] = useState<number>(
    profile?.role_settings?.instructor?.auto_flag_threshold || 75
  );
  const [autoApproveHighScores, setAutoApproveHighScores] = useState<boolean>(
    profile?.role_settings?.instructor?.auto_approve_high_scores ?? true
  );
  const [notificationFrequency, setNotificationFrequency] = useState<'instant' | 'daily_digest' | 'weekly_summary'>(
    profile?.role_settings?.instructor?.notification_frequency || 'instant'
  );

  // Trainer Specific State
  const [specialization, setSpecialization] = useState(
    profile?.role_settings?.trainer?.specialization || 'Motor Adaptation & Assistive Ergonomics Specialist'
  );
  const [motionSmoothing, setMotionSmoothing] = useState<'low' | 'moderate' | 'high'>(
    profile?.role_settings?.trainer?.motion_smoothing || 'moderate'
  );
  const [holdDurationSeconds, setHoldDurationSeconds] = useState<number>(
    profile?.role_settings?.trainer?.hold_duration_seconds || 1.5
  );
  const [unilateralMirroring, setUnilateralMirroring] = useState<boolean>(
    profile?.role_settings?.trainer?.unilateral_mirroring ?? true
  );
  const [visualFatigueProtection, setVisualFatigueProtection] = useState<boolean>(
    profile?.role_settings?.trainer?.visual_fatigue_protection ?? true
  );
  const [struggleAlertEnabled, setStruggleAlertEnabled] = useState<boolean>(
    profile?.role_settings?.trainer?.struggle_alert_enabled ?? true
  );

  // Administrator Specific State
  const [securityLevel, setSecurityLevel] = useState<'standard' | 'high_2fa' | 'enterprise_strict'>(
    profile?.role_settings?.admin?.security_level || 'high_2fa'
  );
  const [sessionTimeoutMinutes, setSessionTimeoutMinutes] = useState<number>(
    profile?.role_settings?.admin?.session_timeout_minutes || 30
  );
  const [aiEngineMode, setAiEngineMode] = useState<'gemini_multipass' | 'edge_mediapipe'>(
    profile?.role_settings?.admin?.ai_engine_mode || 'gemini_multipass'
  );
  const [autoIssueCertificates, setAutoIssueCertificates] = useState<boolean>(
    profile?.role_settings?.admin?.auto_issue_certificates ?? true
  );
  const [auditLoggingLevel, setAuditLoggingLevel] = useState<'verbose' | 'security_only'>(
    profile?.role_settings?.admin?.audit_logging_level || 'verbose'
  );
  const [maintenanceMode, setMaintenanceMode] = useState<boolean>(
    profile?.role_settings?.admin?.maintenance_mode ?? false
  );

  // Sync state when currentUser / profile changes
  useEffect(() => {
    if (currentUser && profile) {
      setFullName(currentUser.full_name);
      setBio(profile.bio || '');
      setPreferredLanguage(profile.preferred_language || 'American Sign Language (ASL)');
      setLearningLevel(profile.learning_level || 'Beginner');

      if (profile.role_settings?.learner) {
        setDailyGoalMinutes(profile.role_settings.learner.daily_goal_minutes || 15);
        setMirrorCamera(profile.role_settings.learner.mirror_camera ?? true);
        setAudioFeedback(profile.role_settings.learner.audio_feedback || 'spoken_chime');
        setOverlayMode(profile.role_settings.learner.overlay_mode || 'detailed_mesh');
      }
      if (profile.role_settings?.instructor) {
        setDepartment(profile.role_settings.instructor.department || 'Department of Deaf Studies & Sign Linguistics');
        setOfficeHours(profile.role_settings.instructor.office_hours || 'Mon / Wed 2:00 PM – 4:30 PM (Virtual Studio)');
        setGradingRigor(profile.role_settings.instructor.grading_rigor || 'standard');
        setAutoFlagThreshold(profile.role_settings.instructor.auto_flag_threshold || 75);
        setAutoApproveHighScores(profile.role_settings.instructor.auto_approve_high_scores ?? true);
        setNotificationFrequency(profile.role_settings.instructor.notification_frequency || 'instant');
      }
      if (profile.role_settings?.trainer) {
        setSpecialization(profile.role_settings.trainer.specialization || 'Motor Adaptation & Assistive Ergonomics Specialist');
        setMotionSmoothing(profile.role_settings.trainer.motion_smoothing || 'moderate');
        setHoldDurationSeconds(profile.role_settings.trainer.hold_duration_seconds || 1.5);
        setUnilateralMirroring(profile.role_settings.trainer.unilateral_mirroring ?? true);
        setVisualFatigueProtection(profile.role_settings.trainer.visual_fatigue_protection ?? true);
        setStruggleAlertEnabled(profile.role_settings.trainer.struggle_alert_enabled ?? true);
      }
      if (profile.role_settings?.admin) {
        setSecurityLevel(profile.role_settings.admin.security_level || 'high_2fa');
        setSessionTimeoutMinutes(profile.role_settings.admin.session_timeout_minutes || 30);
        setAiEngineMode(profile.role_settings.admin.ai_engine_mode || 'gemini_multipass');
        setAutoIssueCertificates(profile.role_settings.admin.auto_issue_certificates ?? true);
        setAuditLoggingLevel(profile.role_settings.admin.audit_logging_level || 'verbose');
        setMaintenanceMode(profile.role_settings.admin.maintenance_mode ?? false);
      }
    }
  }, [currentUser, profile]);

  if (!isOpen || !currentUser) return null;

  const role: UserRole = currentUser.role;

  const getRoleTheme = (userRole: UserRole) => {
    switch (userRole) {
      case 'Instructor':
        return {
          gradient: 'from-slate-900 via-slate-850 to-indigo-950/60',
          badge: 'bg-indigo-500/20 text-indigo-300 border-indigo-500/30',
          avatarBg: 'bg-indigo-500/20 border-indigo-500/40 text-indigo-400',
          accentBtn: 'bg-indigo-600 hover:bg-indigo-500 text-white shadow-indigo-600/20',
          borderActive: 'focus:border-indigo-500',
          textAccent: 'text-indigo-400',
          tabActive: 'text-indigo-400 border-indigo-400'
        };
      case 'Accessibility Trainer':
        return {
          gradient: 'from-slate-900 via-slate-850 to-emerald-950/60',
          badge: 'bg-emerald-500/20 text-emerald-300 border-emerald-500/30',
          avatarBg: 'bg-emerald-500/20 border-emerald-500/40 text-emerald-400',
          accentBtn: 'bg-emerald-600 hover:bg-emerald-500 text-white shadow-emerald-600/20',
          borderActive: 'focus:border-emerald-500',
          textAccent: 'text-emerald-400',
          tabActive: 'text-emerald-400 border-emerald-400'
        };
      case 'Administrator':
        return {
          gradient: 'from-slate-900 via-slate-850 to-purple-950/60',
          badge: 'bg-purple-500/20 text-purple-300 border-purple-500/30',
          avatarBg: 'bg-purple-500/20 border-purple-500/40 text-purple-400',
          accentBtn: 'bg-purple-600 hover:bg-purple-500 text-white shadow-purple-600/20',
          borderActive: 'focus:border-purple-500',
          textAccent: 'text-purple-400',
          tabActive: 'text-purple-400 border-purple-400'
        };
      case 'Learner':
      default:
        return {
          gradient: 'from-slate-900 via-slate-850 to-teal-950/60',
          badge: 'bg-teal-500/20 text-teal-300 border-teal-500/30',
          avatarBg: 'bg-teal-500/20 border-teal-500/40 text-teal-400',
          accentBtn: 'bg-teal-500 hover:bg-teal-400 text-slate-950 shadow-teal-500/20',
          borderActive: 'focus:border-teal-500',
          textAccent: 'text-teal-400',
          tabActive: 'text-teal-400 border-teal-400'
        };
    }
  };

  const theme = getRoleTheme(role);

  const handleSave = (e: React.FormEvent) => {
    e.preventDefault();

    let updatedRoleSettings = { ...(profile?.role_settings || {}) };

    if (role === 'Learner') {
      const learnerSettings: LearnerSpecificSettings = {
        daily_goal_minutes: dailyGoalMinutes,
        mirror_camera: mirrorCamera,
        audio_feedback: audioFeedback,
        overlay_mode: overlayMode,
        lighting_mode: learnerLighting as any
      };
      updatedRoleSettings = { ...updatedRoleSettings, learner: learnerSettings };
      setCameraLighting(learnerLighting);
    } else if (role === 'Instructor') {
      const instructorSettings: InstructorSpecificSettings = {
        department,
        office_hours: officeHours,
        grading_rigor: gradingRigor,
        auto_flag_threshold: autoFlagThreshold,
        auto_approve_high_scores: autoApproveHighScores,
        notification_frequency: notificationFrequency
      };
      updatedRoleSettings = { ...updatedRoleSettings, instructor: instructorSettings };
    } else if (role === 'Accessibility Trainer') {
      const trainerSettings: TrainerSpecificSettings = {
        specialization,
        motion_smoothing: motionSmoothing,
        hold_duration_seconds: holdDurationSeconds,
        unilateral_mirroring: unilateralMirroring,
        visual_fatigue_protection: visualFatigueProtection,
        struggle_alert_enabled: struggleAlertEnabled
      };
      updatedRoleSettings = { ...updatedRoleSettings, trainer: trainerSettings };
    } else if (role === 'Administrator') {
      const adminSettings: AdminSpecificSettings = {
        security_level: securityLevel,
        session_timeout_minutes: sessionTimeoutMinutes,
        ai_engine_mode: aiEngineMode,
        auto_issue_certificates: autoIssueCertificates,
        audit_logging_level: auditLoggingLevel,
        maintenance_mode: maintenanceMode
      };
      updatedRoleSettings = { ...updatedRoleSettings, admin: adminSettings };
    }

    updateProfile({
      full_name: fullName,
      preferred_language: preferredLanguage,
      learning_level: learningLevel,
      bio,
      role_settings: updatedRoleSettings
    });

    setSavedSuccess(true);
    setTimeout(() => setSavedSuccess(false), 2500);
  };

  const handleLogout = () => {
    logout();
    onClose();
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/85 backdrop-blur-sm overflow-y-auto">
      <div className="relative w-full max-w-2xl bg-slate-900 border border-slate-800 rounded-3xl shadow-2xl overflow-hidden my-8">
        
        {/* Header */}
        <div className={`bg-gradient-to-r ${theme.gradient} p-6 border-b border-slate-800 relative`}>
          <button 
            id="close-profile-modal-btn"
            onClick={onClose}
            className="absolute top-4 right-4 p-2 text-slate-400 hover:text-white rounded-xl bg-slate-800/60 hover:bg-slate-800 transition"
          >
            <X className="w-5 h-5" />
          </button>

          <div className="flex items-center space-x-4">
            <div className={`w-14 h-14 rounded-2xl border flex items-center justify-center font-bold text-2xl shadow-inner ${theme.avatarBg}`}>
              {currentUser.full_name.charAt(0)}
            </div>
            <div>
              <div className="flex items-center space-x-2.5">
                <h3 className="text-xl font-bold text-white">{currentUser.full_name}</h3>
                <span className={`px-2.5 py-0.5 rounded-full text-xs font-semibold border ${theme.badge}`}>
                  {currentUser.role}
                </span>
              </div>
              <p className="text-xs text-slate-400 flex items-center space-x-1.5 mt-0.5">
                <Mail className="w-3.5 h-3.5" />
                <span>{currentUser.email}</span>
                <span>•</span>
                <span>Role-Specific Workspace</span>
              </p>
            </div>
          </div>
        </div>

        {/* Role-Specific Stats Grid */}
        <div className="grid grid-cols-4 gap-2 p-3 bg-slate-950/60 border-b border-slate-800 text-center">
          {role === 'Learner' && (
            <>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-teal-400 text-xs font-bold">
                  <Sparkles className="w-3.5 h-3.5" />
                  <span>{scoreBreakdown.final_learning_performance_score}%</span>
                </div>
                <span className="text-[10px] text-slate-400">Score ({scoreBreakdown.grade})</span>
              </div>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-amber-400 text-xs font-bold">
                  <Flame className="w-3.5 h-3.5 fill-amber-400" />
                  <span>{profile?.streak_days || 5}d</span>
                </div>
                <span className="text-[10px] text-slate-400">Day Streak</span>
              </div>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-indigo-400 text-xs font-bold">
                  <Clock className="w-3.5 h-3.5" />
                  <span>{profile?.total_practice_minutes || 145}m</span>
                </div>
                <span className="text-[10px] text-slate-400">Practice Time</span>
              </div>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-emerald-400 text-xs font-bold">
                  <BookOpen className="w-3.5 h-3.5" />
                  <span>{profile?.learning_level || 'Beginner'}</span>
                </div>
                <span className="text-[10px] text-slate-400">Level</span>
              </div>
            </>
          )}

          {role === 'Instructor' && (
            <>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-indigo-400 text-xs font-bold">
                  <Users className="w-3.5 h-3.5" />
                  <span>24 Enrolled</span>
                </div>
                <span className="text-[10px] text-slate-400">Active Students</span>
              </div>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-teal-400 text-xs font-bold">
                  <CheckSquare className="w-3.5 h-3.5" />
                  <span>142 Graded</span>
                </div>
                <span className="text-[10px] text-slate-400">Submissions</span>
              </div>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-emerald-400 text-xs font-bold">
                  <Award className="w-3.5 h-3.5" />
                  <span>94.8%</span>
                </div>
                <span className="text-[10px] text-slate-400">Cohort Pass Rate</span>
              </div>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-amber-400 text-xs font-bold">
                  <Calendar className="w-3.5 h-3.5" />
                  <span>3 Pending</span>
                </div>
                <span className="text-[10px] text-slate-400">Review Queue</span>
              </div>
            </>
          )}

          {role === 'Accessibility Trainer' && (
            <>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-emerald-400 text-xs font-bold">
                  <Users className="w-3.5 h-3.5" />
                  <span>18 Trainees</span>
                </div>
                <span className="text-[10px] text-slate-400">Under Guidance</span>
              </div>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-teal-400 text-xs font-bold">
                  <CheckSquare className="w-3.5 h-3.5" />
                  <span>24 Sessions</span>
                </div>
                <span className="text-[10px] text-slate-400">Completed</span>
              </div>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-indigo-400 text-xs font-bold">
                  <Activity className="w-3.5 h-3.5" />
                  <span>+14.2%</span>
                </div>
                <span className="text-[10px] text-slate-400">Accuracy Gain</span>
              </div>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-amber-400 text-xs font-bold">
                  <Clock className="w-3.5 h-3.5" />
                  <span>36 Hours</span>
                </div>
                <span className="text-[10px] text-slate-400">1:1 Coaching</span>
              </div>
            </>
          )}

          {role === 'Administrator' && (
            <>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-purple-400 text-xs font-bold">
                  <Users className="w-3.5 h-3.5" />
                  <span>1,248</span>
                </div>
                <span className="text-[10px] text-slate-400">Total Users</span>
              </div>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-emerald-400 text-xs font-bold">
                  <Cpu className="w-3.5 h-3.5" />
                  <span>99.8%</span>
                </div>
                <span className="text-[10px] text-slate-400">AI Vision Engine</span>
              </div>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-indigo-400 text-xs font-bold">
                  <ShieldCheck className="w-3.5 h-3.5" />
                  <span>312 Certs</span>
                </div>
                <span className="text-[10px] text-slate-400">Verified Hashes</span>
              </div>
              <div className="p-2 rounded-xl bg-slate-900/80 border border-slate-800/60">
                <div className="flex items-center justify-center space-x-1 text-amber-400 text-xs font-bold">
                  <Shield className="w-3.5 h-3.5" />
                  <span>100%</span>
                </div>
                <span className="text-[10px] text-slate-400">Security Score</span>
              </div>
            </>
          )}
        </div>

        {/* Tab Navigation */}
        <div className="flex border-b border-slate-800 bg-slate-900/90 px-6 pt-2">
          <button
            type="button"
            onClick={() => setActiveTab('profile')}
            className={`pb-2.5 px-3 text-xs font-semibold border-b-2 transition ${
              activeTab === 'profile'
                ? theme.tabActive
                : 'text-slate-400 border-transparent hover:text-slate-200'
            }`}
          >
            Profile & Account
          </button>
          <button
            type="button"
            onClick={() => setActiveTab('settings')}
            className={`pb-2.5 px-3 text-xs font-semibold border-b-2 flex items-center space-x-1.5 transition ${
              activeTab === 'settings'
                ? theme.tabActive
                : 'text-slate-400 border-transparent hover:text-slate-200'
            }`}
          >
            <Settings className="w-3.5 h-3.5" />
            <span>
              {role === 'Learner' && 'Practice & Camera Settings'}
              {role === 'Instructor' && 'Teaching & Review Settings'}
              {role === 'Accessibility Trainer' && 'Accessibility & Learning Settings'}
              {role === 'Administrator' && 'Platform & System Settings'}
            </span>
          </button>
        </div>

        {/* Profile / Settings Form */}
        <form onSubmit={handleSave} className="p-6 space-y-4 max-h-[60vh] overflow-y-auto">
          {savedSuccess && (
            <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 text-emerald-300 text-xs flex items-center space-x-2 animate-in fade-in">
              <CheckCircle2 className="w-4 h-4 text-emerald-400 flex-shrink-0" />
              <span>Role-specific settings and profile updated successfully!</span>
            </div>
          )}

          {activeTab === 'profile' && (
            <div className="space-y-4 text-xs">
              <div>
                <label className="block font-medium text-slate-300 mb-1">
                  Full Display Name
                </label>
                <input
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className={`w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-xs text-slate-100 focus:outline-none ${theme.borderActive} transition`}
                  required
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-medium text-slate-300 mb-1">
                    Email Address
                  </label>
                  <input
                    type="email"
                    value={currentUser.email}
                    disabled
                    className="w-full bg-slate-950/60 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-400 cursor-not-allowed"
                  />
                </div>

                <div>
                  <label className="block font-medium text-slate-300 mb-1">
                    Platform Role
                  </label>
                  <input
                    type="text"
                    value={currentUser.role}
                    disabled
                    className="w-full bg-slate-950/60 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-400 cursor-not-allowed"
                  />
                </div>
              </div>

              <div>
                <label className="block font-medium text-slate-300 mb-1">
                  {role === 'Learner' && 'Bio & Goals'}
                  {role === 'Instructor' && 'Bio & Teaching Philosophy'}
                  {role === 'Accessibility Trainer' && 'Specialization & Bio'}
                  {role === 'Administrator' && 'Admin Bio & Responsibilities'}
                </label>
                <textarea
                  rows={3}
                  value={bio}
                  onChange={(e) => setBio(e.target.value)}
                  placeholder="Describe your role focus, credentials, or learning aspirations..."
                  className={`w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-xs text-slate-100 focus:outline-none ${theme.borderActive} transition resize-none`}
                />
              </div>

              <div className="p-3 rounded-xl bg-slate-950/40 border border-slate-800/80 flex items-center justify-between text-slate-400">
                <div className="flex items-center space-x-2">
                  <ShieldCheck className="w-4 h-4 text-emerald-400" />
                  <span>Account Status: Verified Active</span>
                </div>
                <span className="text-[11px] text-slate-500">Member since Aug 2026</span>
              </div>
            </div>
          )}

          {activeTab === 'settings' && (
            <div className="space-y-4 text-xs">
              
              {/* LEARNER SETTINGS */}
              {role === 'Learner' && (
                <>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block font-medium text-slate-300 mb-1">
                        Preferred Sign Language
                      </label>
                      <select
                        value={preferredLanguage}
                        onChange={(e) => setPreferredLanguage(e.target.value)}
                        className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-teal-500"
                      >
                        <option value="American Sign Language (ASL)">ASL (American Sign Language)</option>
                        <option value="British Sign Language (BSL)">BSL (British Sign Language)</option>
                        <option value="Indian Sign Language (ISL)">ISL (Indian Sign Language)</option>
                        <option value="International Sign (IS)">International Sign (IS)</option>
                      </select>
                    </div>

                    <div>
                      <label className="block font-medium text-slate-300 mb-1">
                        Proficiency Track
                      </label>
                      <select
                        value={learningLevel}
                        onChange={(e) => setLearningLevel(e.target.value as LearningLevel)}
                        className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-teal-500"
                      >
                        <option value="Beginner">Beginner (Foundations & Alphabet)</option>
                        <option value="Intermediate">Intermediate (Sentences & Vocabulary)</option>
                        <option value="Advanced">Advanced (Expressive Fluency)</option>
                        <option value="Professional">Professional (Interpreter Track)</option>
                      </select>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block font-medium text-slate-300 mb-1">
                        Daily Practice Target
                      </label>
                      <select
                        value={dailyGoalMinutes}
                        onChange={(e) => setDailyGoalMinutes(parseInt(e.target.value, 10))}
                        className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-teal-500"
                      >
                        <option value={10}>10 minutes / day (Casual)</option>
                        <option value={15}>15 minutes / day (Standard)</option>
                        <option value={30}>30 minutes / day (Accelerated)</option>
                        <option value={45}>45 minutes / day (Intensive)</option>
                      </select>
                    </div>

                    <div>
                      <label className="block font-medium text-slate-300 mb-1">
                        Camera Lighting Mode
                      </label>
                      <select
                        value={learnerLighting}
                        onChange={(e) => setLearnerLighting(e.target.value as LightingPreset)}
                        className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-teal-500"
                      >
                        <option value="normal">Natural Lighting (Standard)</option>
                        <option value="boost">Low Light Boost (+25% Exposure)</option>
                        <option value="studio">Studio Pro Lighting</option>
                        <option value="night">Night Mode Infrared Sim</option>
                        <option value="high-contrast">High-Contrast Edge Filter</option>
                      </select>
                    </div>
                  </div>

                  <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 space-y-2.5">
                    <h4 className="font-semibold text-slate-200 flex items-center space-x-1.5">
                      <Eye className="w-3.5 h-3.5 text-teal-400" />
                      <span>Camera & Real-Time Feedback Assist</span>
                    </h4>

                    <div className="flex items-center justify-between">
                      <span className="text-slate-300">Mirror Camera View</span>
                      <input
                        type="checkbox"
                        checked={mirrorCamera}
                        onChange={(e) => setMirrorCamera(e.target.checked)}
                        className="w-4 h-4 rounded text-teal-500 bg-slate-900 border-slate-700"
                      />
                    </div>

                    <div className="flex items-center justify-between">
                      <span className="text-slate-300">Audio Feedback Voice</span>
                      <select
                        value={audioFeedback}
                        onChange={(e) => setAudioFeedback(e.target.value as any)}
                        className="bg-slate-900 border border-slate-700 rounded-lg px-2 py-1 text-slate-200"
                      >
                        <option value="spoken_chime">Spoken Letter Cues & Chime</option>
                        <option value="chime_only">Chime Only</option>
                        <option value="silent">Silent / Visual Only</option>
                      </select>
                    </div>

                    <div className="flex items-center justify-between">
                      <span className="text-slate-300">Skeletal Mesh Overlay</span>
                      <select
                        value={overlayMode}
                        onChange={(e) => setOverlayMode(e.target.value as any)}
                        className="bg-slate-900 border border-slate-700 rounded-lg px-2 py-1 text-slate-200"
                      >
                        <option value="detailed_mesh">Detailed 21-Joint Wireframe</option>
                        <option value="fingertips_only">Fingertips & Palm Only</option>
                        <option value="minimal">Minimal HUD</option>
                      </select>
                    </div>
                  </div>
                </>
              )}

              {/* INSTRUCTOR SETTINGS */}
              {role === 'Instructor' && (
                <>
                  <div>
                    <label className="block font-medium text-slate-300 mb-1">
                      Academic Department & Faculty Affiliation
                    </label>
                    <input
                      type="text"
                      value={department}
                      onChange={(e) => setDepartment(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-xs text-slate-100 focus:outline-none focus:border-indigo-500 transition"
                    />
                  </div>

                  <div>
                    <label className="block font-medium text-slate-300 mb-1">
                      Office Hours & Student Consultation Availability
                    </label>
                    <input
                      type="text"
                      value={officeHours}
                      onChange={(e) => setOfficeHours(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-xs text-slate-100 focus:outline-none focus:border-indigo-500 transition"
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block font-medium text-slate-300 mb-1">
                        Evaluation Strictness Rigor
                      </label>
                      <select
                        value={gradingRigor}
                        onChange={(e) => setGradingRigor(e.target.value as any)}
                        className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
                      >
                        <option value="standard">Standard Academic (80% Pass)</option>
                        <option value="strict">Strict Linguistic Precision (90% Pass)</option>
                        <option value="gentle">Gentle Remedial Track (70% Pass)</option>
                      </select>
                    </div>

                    <div>
                      <label className="block font-medium text-slate-300 mb-1">
                        Struggling Learner Alert Threshold
                      </label>
                      <select
                        value={autoFlagThreshold}
                        onChange={(e) => setAutoFlagThreshold(parseInt(e.target.value, 10))}
                        className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-indigo-500"
                      >
                        <option value={70}>Flag below 70% accuracy</option>
                        <option value={75}>Flag below 75% accuracy</option>
                        <option value={80}>Flag below 80% accuracy</option>
                      </select>
                    </div>
                  </div>

                  <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 space-y-2.5">
                    <h4 className="font-semibold text-slate-200 flex items-center space-x-1.5">
                      <GraduationCap className="w-3.5 h-3.5 text-indigo-400" />
                      <span>Grading & Notification Automation</span>
                    </h4>

                    <div className="flex items-center justify-between">
                      <span className="text-slate-300">Auto-Approve High Score Submissions (95%+)</span>
                      <input
                        type="checkbox"
                        checked={autoApproveHighScores}
                        onChange={(e) => setAutoApproveHighScores(e.target.checked)}
                        className="w-4 h-4 rounded text-indigo-500 bg-slate-900 border-slate-700"
                      />
                    </div>

                    <div className="flex items-center justify-between">
                      <span className="text-slate-300">Submission Alert Digest</span>
                      <select
                        value={notificationFrequency}
                        onChange={(e) => setNotificationFrequency(e.target.value as any)}
                        className="bg-slate-900 border border-slate-700 rounded-lg px-2 py-1 text-slate-200"
                      >
                        <option value="instant">Instant Real-Time Alerts</option>
                        <option value="daily_digest">Daily 5:00 PM Summary</option>
                        <option value="weekly_summary">Weekly Performance Report</option>
                      </select>
                    </div>
                  </div>
                </>
              )}

              {/* ACCESSIBILITY TRAINER SETTINGS */}
              {role === 'Accessibility Trainer' && (
                <>
                  <div>
                    <label className="block font-medium text-slate-300 mb-1">
                      Specialization & Coaching Focus
                    </label>
                    <input
                      type="text"
                      value={specialization}
                      onChange={(e) => setSpecialization(e.target.value)}
                      className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3.5 py-2 text-xs text-slate-100 focus:outline-none focus:border-emerald-500 transition"
                    />
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block font-medium text-slate-300 mb-1">
                        Motion Smoothing
                      </label>
                      <select
                        value={motionSmoothing}
                        onChange={(e) => setMotionSmoothing(e.target.value as any)}
                        className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-emerald-500"
                      >
                        <option value="low">Low (Gentle)</option>
                        <option value="moderate">Medium (Balanced)</option>
                        <option value="high">High (Maximum stability)</option>
                      </select>
                    </div>

                    <div>
                      <label className="block font-medium text-slate-300 mb-1">
                        Sign Hold Duration
                      </label>
                      <select
                        value={holdDurationSeconds}
                        onChange={(e) => setHoldDurationSeconds(parseFloat(e.target.value))}
                        className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-emerald-500"
                      >
                        <option value={0.5}>0.5s (Fast)</option>
                        <option value={1.0}>1.0s (Standard)</option>
                        <option value={1.5}>1.5s (Relaxed pace)</option>
                        <option value={2.0}>2.0s (Extended time)</option>
                      </select>
                    </div>
                  </div>

                  <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 space-y-2.5">
                    <h4 className="font-semibold text-slate-200 flex items-center space-x-1.5">
                      <Sliders className="w-3.5 h-3.5 text-emerald-400" />
                      <span>Adaptive Learning Preferences</span>
                    </h4>

                    <div className="flex items-center justify-between">
                      <span className="text-slate-300">One-Hand Practice Mode</span>
                      <input
                        type="checkbox"
                        checked={unilateralMirroring}
                        onChange={(e) => setUnilateralMirroring(e.target.checked)}
                        className="w-4 h-4 rounded text-emerald-500 bg-slate-900 border-slate-700"
                      />
                    </div>

                    <div className="flex items-center justify-between">
                      <span className="text-slate-300">High-Contrast Eye Comfort Mode</span>
                      <input
                        type="checkbox"
                        checked={visualFatigueProtection}
                        onChange={(e) => setVisualFatigueProtection(e.target.checked)}
                        className="w-4 h-4 rounded text-emerald-500 bg-slate-900 border-slate-700"
                      />
                    </div>

                    <div className="flex items-center justify-between">
                      <span className="text-slate-300">Alert when a learner needs assistance</span>
                      <input
                        type="checkbox"
                        checked={struggleAlertEnabled}
                        onChange={(e) => setStruggleAlertEnabled(e.target.checked)}
                        className="w-4 h-4 rounded text-emerald-500 bg-slate-900 border-slate-700"
                      />
                    </div>
                  </div>
                </>
              )}

              {/* ADMINISTRATOR SETTINGS */}
              {role === 'Administrator' && (
                <>
                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block font-medium text-slate-300 mb-1">
                        Camera & Recognition Speed
                      </label>
                      <select
                        value={aiEngineMode}
                        onChange={(e) => setAiEngineMode(e.target.value as any)}
                        className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-purple-500"
                      >
                        <option value="gemini_multipass">High Accuracy Mode</option>
                        <option value="edge_mediapipe">Fast Response Mode</option>
                      </select>
                    </div>

                    <div>
                      <label className="block font-medium text-slate-300 mb-1">
                        Sign-in Security
                      </label>
                      <select
                        value={securityLevel}
                        onChange={(e) => setSecurityLevel(e.target.value as any)}
                        className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-purple-500"
                      >
                        <option value="standard">Standard password login</option>
                        <option value="high_2fa">Require two-step verification for staff</option>
                        <option value="enterprise_strict">Strict single sign-on</option>
                      </select>
                    </div>
                  </div>

                  <div className="grid grid-cols-2 gap-3">
                    <div>
                      <label className="block font-medium text-slate-300 mb-1">
                        Automatic Sign-Out
                      </label>
                      <select
                        value={sessionTimeoutMinutes}
                        onChange={(e) => setSessionTimeoutMinutes(parseInt(e.target.value, 10))}
                        className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-purple-500"
                      >
                        <option value={15}>After 15 minutes of inactivity</option>
                        <option value={30}>After 30 minutes of inactivity</option>
                        <option value={60}>After 1 hour of inactivity</option>
                        <option value={120}>After 2 hours of inactivity</option>
                      </select>
                    </div>

                    <div>
                      <label className="block font-medium text-slate-300 mb-1">
                        Activity Logging
                      </label>
                      <select
                        value={auditLoggingLevel}
                        onChange={(e) => setAuditLoggingLevel(e.target.value as any)}
                        className="w-full bg-slate-950 border border-slate-800 rounded-xl px-3 py-2 text-xs text-slate-200 focus:outline-none focus:border-purple-500"
                      >
                        <option value="verbose">Log all activity</option>
                        <option value="security_only">Log security events only</option>
                      </select>
                    </div>
                  </div>

                  <div className="p-3 rounded-xl bg-slate-950/60 border border-slate-800 space-y-2.5">
                    <h4 className="font-semibold text-slate-200 flex items-center space-x-1.5">
                      <Shield className="w-3.5 h-3.5 text-purple-400" />
                      <span>System Preferences</span>
                    </h4>

                    <div className="flex items-center justify-between">
                      <span className="text-slate-300">Automatically generate completion certificates</span>
                      <input
                        type="checkbox"
                        checked={autoIssueCertificates}
                        onChange={(e) => setAutoIssueCertificates(e.target.checked)}
                        className="w-4 h-4 rounded text-purple-500 bg-slate-900 border-slate-700"
                      />
                    </div>

                    <div className="flex items-center justify-between">
                      <span className="text-slate-300">Maintenance mode (pause new sign-ins)</span>
                      <input
                        type="checkbox"
                        checked={maintenanceMode}
                        onChange={(e) => setMaintenanceMode(e.target.checked)}
                        className="w-4 h-4 rounded text-purple-500 bg-slate-900 border-slate-700"
                      />
                    </div>
                  </div>
                </>
              )}

            </div>
          )}

          {/* Action buttons */}
          <div className="flex items-center justify-between pt-4 border-t border-slate-800">
            <button
              type="button"
              onClick={handleLogout}
              className="px-4 py-2 rounded-xl bg-rose-500/10 hover:bg-rose-500/20 text-rose-300 border border-rose-500/30 text-xs font-semibold flex items-center space-x-1.5 transition"
            >
              <LogOut className="w-3.5 h-3.5" />
              <span>Sign Out</span>
            </button>

            <div className="flex items-center space-x-2">
              <button
                type="button"
                onClick={onClose}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-slate-300 text-xs font-semibold transition"
              >
                Close
              </button>
              <button
                type="submit"
                id="save-profile-settings-btn"
                className={`px-5 py-2 rounded-xl text-xs font-bold shadow-md flex items-center space-x-1.5 transition ${theme.accentBtn}`}
              >
                <Save className="w-3.5 h-3.5" />
                <span>Save {role} Settings</span>
              </button>
            </div>
          </div>
        </form>

      </div>
    </div>
  );
};
