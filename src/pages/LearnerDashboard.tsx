import React, { useState } from 'react';
import { 
  Sparkles, Flame, CheckCircle2, Award, ArrowRight, Play, 
  Target, TrendingUp, BookOpen, Clock, Activity, Zap, Compass, RotateCcw,
  ClipboardList, Calendar, Check, AlertCircle, Layers, CheckCircle, UserCheck
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { INITIAL_COURSES } from '../services/api';
import { Sign, GlobalAssignment } from '../types';

interface LearnerDashboardProps {
  onNavigate: (page: string, params?: any) => void;
  onSelectSign?: (sign: Sign) => void;
}

export const LearnerDashboard: React.FC<LearnerDashboardProps> = ({ onNavigate, onSelectSign }) => {
  const { 
    currentUser, 
    profile, 
    scoreBreakdown, 
    certifications, 
    masteredSignIds, 
    practiceHistory,
    assignments,
    completeAssignmentForUser
  } = useAuth();

  const [assignmentFilter, setAssignmentFilter] = useState<'all' | 'pending' | 'completed'>('all');

  // All signs across courses
  const allSigns: Sign[] = React.useMemo(() => {
    return INITIAL_COURSES.flatMap(c => 
      c.modules.flatMap(m => 
        m.lessons.flatMap(l => l.signs)
      )
    );
  }, []);

  const totalCurriculumSigns = allSigns.length || 24;
  const masteredCount = masteredSignIds.length;
  const masteryPercentage = Math.min(100, Math.round((masteredCount / totalCurriculumSigns) * 100));
  const activeCertificatesCount = certifications.filter(c => c.status === 'ACTIVE').length;

  // Filter assignments for current learner
  const isAssignmentCompleted = (asgn: GlobalAssignment) => {
    if (!currentUser) return false;
    return asgn.completedStudentIds?.includes(currentUser.id) ?? false;
  };

  const filteredAssignments = assignments.filter(asgn => {
    const isCompleted = isAssignmentCompleted(asgn);
    if (assignmentFilter === 'pending') return !isCompleted;
    if (assignmentFilter === 'completed') return isCompleted;
    return true;
  });

  const pendingAssignmentsCount = assignments.filter(a => !isAssignmentCompleted(a)).length;
  const completedAssignmentsCount = assignments.filter(a => isAssignmentCompleted(a)).length;

  const handleStartAssignment = (asgn: GlobalAssignment, targetSignName?: string) => {
    const signNameToFind = targetSignName || (asgn.targetSigns && asgn.targetSigns[0]) || 'A';
    const normalized = signNameToFind.trim().toLowerCase();

    const matchedSign = allSigns.find(s => 
      s.name.toLowerCase() === normalized ||
      s.name.toLowerCase() === `sign '${normalized}'` ||
      s.name.toLowerCase().includes(normalized)
    ) || allSigns[0];

    if (onSelectSign && matchedSign) {
      onSelectSign(matchedSign);
    }
    onNavigate('practice');
  };

  const handleToggleComplete = (asgn: GlobalAssignment, e: React.MouseEvent) => {
    e.stopPropagation();
    if (!currentUser) return;
    completeAssignmentForUser(asgn.id, 92);
  };

  // Generate dynamic AI recommendations based on user's actual progress
  const dynamicRecommendations = React.useMemo(() => {
    const unmastered = allSigns.filter(s => !masteredSignIds.includes(s.id));
    const list: Array<{ id: number; title: string; reason: string; sign: Sign; priority: number }> = [];

    if (unmastered.length > 0) {
      list.push({
        id: 101,
        title: `Master Sign '${unmastered[0].name}'`,
        reason: `Next core curriculum sign in ${unmastered[0].category}. Practice the hand shape and spatial anchor.`,
        sign: unmastered[0],
        priority: 1
      });
    }

    // Look for lowest accuracy session in practice history to recommend review
    const lowestAccuracySession = [...practiceHistory]
      .filter(p => p.accuracy < 85)
      .sort((a, b) => a.accuracy - b.accuracy)[0];

    if (lowestAccuracySession) {
      const targetSign = allSigns.find(s => s.id === lowestAccuracySession.sign_id) || allSigns[0];
      list.push({
        id: 102,
        title: `Refine Precision: ${lowestAccuracySession.sign_name}`,
        reason: `Last scored ${lowestAccuracySession.accuracy}%. Reinforce finger curl alignment to achieve >90% precision.`,
        sign: targetSign,
        priority: 2
      });
    } else if (unmastered.length > 1) {
      list.push({
        id: 102,
        title: `Advance to '${unmastered[1].name}'`,
        reason: `Expand vocabulary in ${unmastered[1].category} with real-time AI computer vision analysis.`,
        sign: unmastered[1],
        priority: 2
      });
    }

    // Add milestone recommendation
    if (activeCertificatesCount === 0 || masteryPercentage >= 50) {
      list.push({
        id: 103,
        title: 'Launch Certification Exam',
        reason: `Test your skills in an autonomous AI assessment to earn verified credentials.`,
        sign: allSigns[0],
        priority: 3
      });
    }

    return list;
  }, [allSigns, masteredSignIds, practiceHistory, activeCertificatesCount, masteryPercentage]);

  const formatTimeAgo = (isoTimestamp: string) => {
    try {
      const diffMs = Date.now() - new Date(isoTimestamp).getTime();
      const diffMins = Math.floor(diffMs / (1000 * 60));
      if (diffMins < 1) return 'Just now';
      if (diffMins < 60) return `${diffMins}m ago`;
      const diffHours = Math.floor(diffMins / 60);
      if (diffHours < 24) return `${diffHours}h ago`;
      const diffDays = Math.floor(diffHours / 24);
      return `${diffDays}d ago`;
    } catch {
      return 'Recently';
    }
  };

  const handlePracticeTargetSign = (sign: Sign) => {
    if (onSelectSign) {
      onSelectSign(sign);
    }
    onNavigate('practice');
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 animate-in fade-in">
      
      {/* Welcome Banner */}
      <div className="bg-gradient-to-r from-slate-900 via-teal-950/40 to-slate-900 border border-slate-800 rounded-3xl p-6 sm:p-8 relative overflow-hidden shadow-2xl">
        <div className="relative z-10 flex flex-col md:flex-row md:items-center justify-between gap-6">
          <div className="space-y-2">
            <div className="flex items-center space-x-2">
              <span className="px-3 py-1 rounded-full bg-teal-500/20 border border-teal-500/30 text-teal-300 text-xs font-semibold">
                Learner Portal • {profile.learning_level}
              </span>
            </div>
            <h1 className="text-2xl sm:text-4xl font-bold text-white tracking-tight">
              Welcome back, {currentUser?.full_name || 'Learner'}! 👋
            </h1>
            <p className="text-sm text-slate-300 max-w-xl">
              Your muscle memory is updating in real time. Launch AI Practice to test your hand shapes, master new signs, or earn certified credentials.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <button
              id="dashboard-start-practice-btn"
              onClick={() => onNavigate('practice')}
              className="px-6 py-3 rounded-2xl font-bold text-sm bg-teal-500 hover:bg-teal-400 text-slate-950 flex items-center space-x-2 shadow-lg shadow-teal-500/25 transition transform active:scale-95 cursor-pointer"
            >
              <Play className="w-4 h-4 fill-slate-950" />
              <span>Launch AI Practice</span>
            </button>
            <button
              id="dashboard-view-courses-btn"
              onClick={() => onNavigate('courses')}
              className="px-5 py-3 rounded-2xl font-semibold text-sm bg-slate-800/90 hover:bg-slate-700 text-slate-200 border border-slate-700 transition cursor-pointer"
            >
              Explore Course Catalog
            </button>
          </div>
        </div>
      </div>

      {/* Top Metric Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        
        {/* Overall Weighted Score */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg relative overflow-hidden transition hover:border-teal-500/30">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">Performance Score</span>
            <span className="w-8 h-8 rounded-xl bg-teal-500/10 text-teal-400 flex items-center justify-center">
              <Sparkles className="w-4 h-4" />
            </span>
          </div>
          <div className="mt-3 flex items-baseline space-x-2">
            <span className="text-3xl font-black font-mono text-white">{scoreBreakdown.final_learning_performance_score}%</span>
            <span className="text-xs font-bold text-teal-400">Grade: {scoreBreakdown.grade}</span>
          </div>
          <p className="text-[11px] text-slate-400 mt-1">Weighted across 5 performance pillars</p>
        </div>

        {/* Assigned Tasks Metric (Replaced Streak) */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg transition hover:border-amber-500/30">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">Assigned Tasks</span>
            <span className="w-8 h-8 rounded-xl bg-amber-500/10 text-amber-400 flex items-center justify-center">
              <ClipboardList className="w-4 h-4 text-amber-400" />
            </span>
          </div>
          <div className="mt-3 flex items-baseline space-x-2">
            <span className="text-3xl font-black font-mono text-white">{pendingAssignmentsCount}</span>
            <span className="text-xs text-amber-400 font-semibold">Pending / {assignments.length} Total</span>
          </div>
          <p className="text-[11px] text-slate-400 mt-1">
            {pendingAssignmentsCount === 0 ? 'All assigned tasks completed!' : `${pendingAssignmentsCount} task${pendingAssignmentsCount === 1 ? '' : 's'} waiting for practice`}
          </p>
        </div>

        {/* Total Practice Time */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg transition hover:border-sky-500/30">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">Practice Time</span>
            <span className="w-8 h-8 rounded-xl bg-sky-500/10 text-sky-400 flex items-center justify-center">
              <Clock className="w-4 h-4" />
            </span>
          </div>
          <div className="mt-3 flex items-baseline space-x-2">
            <span className="text-3xl font-black font-mono text-white">{profile.total_practice_minutes}</span>
            <span className="text-xs text-sky-400 font-semibold">Minutes Recorded</span>
          </div>
          <p className="text-[11px] text-slate-400 mt-1">Updates with every practice session</p>
        </div>

        {/* Active Certifications */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg transition hover:border-purple-500/30">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider">Certificates</span>
            <span className="w-8 h-8 rounded-xl bg-purple-500/10 text-purple-400 flex items-center justify-center">
              <Award className="w-4 h-4" />
            </span>
          </div>
          <div className="mt-3 flex items-baseline space-x-2">
            <span className="text-3xl font-black font-mono text-white">{activeCertificatesCount}</span>
            <span className="text-xs text-purple-400 font-semibold">Verified</span>
          </div>
          <p className="text-[11px] text-slate-400 mt-1">
            {activeCertificatesCount > 0 ? 'Credentials verified' : 'Ready for Level 1 Exam'}
          </p>
        </div>

      </div>

      {/* Curriculum Mastery Progress Bar */}
      <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-3">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h3 className="text-sm font-bold text-white flex items-center space-x-2">
              <BookOpen className="w-4 h-4 text-teal-400" />
              <span>Curriculum Sign Mastery</span>
            </h3>
            <p className="text-xs text-slate-400 mt-0.5">
              {masteredCount} of {totalCurriculumSigns} standardized signs mastered with passing accuracy (≥70%)
            </p>
          </div>
          <div className="flex items-center space-x-3">
            <span className="text-xl font-mono font-black text-teal-400">{masteryPercentage}%</span>
            <button
              onClick={() => onNavigate('courses')}
              className="text-xs font-semibold text-teal-400 hover:text-teal-300 flex items-center space-x-1 cursor-pointer"
            >
              <span>View All Signs</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </button>
          </div>
        </div>

        <div className="w-full bg-slate-950 h-3 rounded-full overflow-hidden border border-slate-800">
          <div 
            className="bg-gradient-to-r from-teal-500 via-emerald-400 to-sky-400 h-full rounded-full transition-all duration-500"
            style={{ width: `${masteryPercentage}%` }}
          />
        </div>
      </div>

      {/* ASSIGNED TASKS & PRACTICE MODULES (Live sync from Instructors & Trainers) */}
      <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 sm:p-7 shadow-2xl space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 border-b border-slate-800 pb-5">
          <div>
            <div className="flex items-center space-x-2.5">
              <div className="w-8 h-8 rounded-xl bg-teal-500/10 border border-teal-500/20 text-teal-400 flex items-center justify-center">
                <ClipboardList className="w-4 h-4" />
              </div>
              <h2 className="text-lg font-bold text-white tracking-tight">
                Assigned Tasks & Practice Modules
              </h2>
            </div>
            <p className="text-xs text-slate-400 mt-1">
              Curated sign practice assignments and drills published directly by your Instructors & Trainers.
            </p>
          </div>

          <div className="flex items-center bg-slate-950 p-1 rounded-2xl border border-slate-800 self-start sm:self-auto">
            <button
              onClick={() => setAssignmentFilter('all')}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition cursor-pointer ${
                assignmentFilter === 'all'
                  ? 'bg-teal-500 text-slate-950 font-bold shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              All ({assignments.length})
            </button>
            <button
              onClick={() => setAssignmentFilter('pending')}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition cursor-pointer flex items-center space-x-1 ${
                assignmentFilter === 'pending'
                  ? 'bg-amber-500 text-slate-950 font-bold shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              <span>To Do</span>
              {pendingAssignmentsCount > 0 && (
                <span className={`text-[10px] px-1.5 py-0.2 rounded-full font-mono font-bold ${
                  assignmentFilter === 'pending' ? 'bg-slate-950/20 text-slate-950' : 'bg-amber-500/20 text-amber-300'
                }`}>
                  {pendingAssignmentsCount}
                </span>
              )}
            </button>
            <button
              onClick={() => setAssignmentFilter('completed')}
              className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition cursor-pointer ${
                assignmentFilter === 'completed'
                  ? 'bg-emerald-500 text-slate-950 font-bold shadow-sm'
                  : 'text-slate-400 hover:text-slate-200'
              }`}
            >
              Completed ({completedAssignmentsCount})
            </button>
          </div>
        </div>

        {filteredAssignments.length === 0 ? (
          <div className="py-12 px-4 text-center rounded-2xl border border-dashed border-slate-800 bg-slate-950/40 space-y-3">
            <div className="w-12 h-12 rounded-2xl bg-slate-900 text-slate-500 flex items-center justify-center mx-auto">
              <CheckCircle2 className="w-6 h-6 text-teal-400" />
            </div>
            <p className="text-sm font-semibold text-slate-300">
              {assignmentFilter === 'pending' ? 'All caught up! No pending assignments.' : 'No assignments found.'}
            </p>
            <p className="text-xs text-slate-500 max-w-md mx-auto">
              {assignmentFilter === 'pending'
                ? 'Great job keeping up with your training modules. Check back soon or practice freely in the AI lab.'
                : 'Assignments created by your instructor or trainer will appear here automatically.'}
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {filteredAssignments.map((asgn) => {
              const completed = isAssignmentCompleted(asgn);
              const targetSigns = asgn.targetSigns && asgn.targetSigns.length > 0 ? asgn.targetSigns : ['A', 'B', 'C'];
              
              return (
                <div
                  key={asgn.id}
                  className={`p-5 rounded-2xl border flex flex-col justify-between space-y-4 transition relative overflow-hidden ${
                    completed
                      ? 'bg-slate-950/90 border-emerald-500/30'
                      : 'bg-slate-950/80 border-slate-800 hover:border-teal-500/40'
                  }`}
                >
                  <div className="space-y-3">
                    {/* Header badges */}
                    <div className="flex items-center justify-between gap-2">
                      <div className="flex items-center space-x-1.5">
                        <span className={`text-[10px] font-bold px-2 py-0.5 rounded uppercase tracking-wider ${
                          asgn.creatorRole === 'Accessibility Trainer'
                            ? 'bg-purple-500/15 text-purple-300 border border-purple-500/30'
                            : 'bg-sky-500/15 text-sky-300 border border-sky-500/30'
                        }`}>
                          {asgn.creatorRole || 'Instructor'}
                        </span>
                        <span className="text-[10px] font-semibold px-2 py-0.5 rounded bg-slate-800 text-slate-300">
                          {asgn.targetLevel || 'All Levels'}
                        </span>
                      </div>

                      {completed ? (
                        <span className="text-[11px] font-bold text-emerald-400 bg-emerald-500/10 border border-emerald-500/30 px-2 py-0.5 rounded-full flex items-center space-x-1">
                          <Check className="w-3 h-3" />
                          <span>Done</span>
                        </span>
                      ) : (
                        <span className="text-[11px] text-slate-400 flex items-center space-x-1 font-mono">
                          <Calendar className="w-3 h-3 text-slate-500" />
                          <span>Due {asgn.dueDate}</span>
                        </span>
                      )}
                    </div>

                    {/* Title and Creator info */}
                    <div>
                      <h4 className="font-bold text-sm text-white leading-snug group-hover:text-teal-300 transition">
                        {asgn.title}
                      </h4>
                      <p className="text-[11px] text-slate-400 mt-1 flex items-center space-x-1">
                        <span>Assigned by:</span>
                        <span className="text-slate-300 font-medium">{asgn.creatorName || (asgn.creatorRole === 'Accessibility Trainer' ? 'Elena Rostova' : 'Prof. David Vance')}</span>
                      </p>
                    </div>

                    {/* Instructions */}
                    {asgn.instructions && (
                      <p className="text-xs text-slate-400 bg-slate-900/90 p-2.5 rounded-xl border border-slate-800/80 leading-relaxed italic">
                        "{asgn.instructions}"
                      </p>
                    )}

                    {/* Target Signs Chips */}
                    <div className="space-y-1.5 pt-1">
                      <div className="flex items-center justify-between text-[11px] text-slate-400 font-semibold">
                        <span>Assigned Gestures ({targetSigns.length}):</span>
                        <span className="text-teal-400 font-mono">Target: ≥{asgn.targetAccuracy || 80}%</span>
                      </div>
                      <div className="flex flex-wrap gap-1.5">
                        {targetSigns.map((signName, idx) => (
                          <button
                            key={idx}
                            onClick={() => handleStartAssignment(asgn, signName)}
                            className="px-2.5 py-1 rounded-lg text-xs font-mono font-bold bg-slate-900 hover:bg-teal-500/20 text-teal-300 border border-slate-700 hover:border-teal-500/40 transition cursor-pointer flex items-center space-x-1"
                            title={`Practice ${signName}`}
                          >
                            <span>{signName}</span>
                          </button>
                        ))}
                      </div>
                    </div>
                  </div>

                  {/* Card Actions Footer */}
                  <div className="pt-3 border-t border-slate-800/80 flex items-center justify-between gap-2">
                    <button
                      onClick={(e) => handleToggleComplete(asgn, e)}
                      className={`px-3 py-1.5 rounded-xl text-xs font-semibold transition cursor-pointer flex items-center space-x-1.5 ${
                        completed
                          ? 'bg-slate-900 text-emerald-400 border border-emerald-500/30 hover:bg-slate-800'
                          : 'bg-slate-800 text-slate-300 hover:text-white hover:bg-slate-700'
                      }`}
                    >
                      <CheckCircle2 className={`w-3.5 h-3.5 ${completed ? 'text-emerald-400' : 'text-slate-400'}`} />
                      <span>{completed ? 'Marked Complete' : 'Mark as Done'}</span>
                    </button>

                    <button
                      onClick={() => handleStartAssignment(asgn)}
                      className={`px-3.5 py-1.5 rounded-xl text-xs font-bold transition cursor-pointer flex items-center space-x-1.5 shadow-md ${
                        completed
                          ? 'bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700'
                          : 'bg-teal-500 hover:bg-teal-400 text-slate-950 shadow-teal-500/20'
                      }`}
                    >
                      <Play className={`w-3 h-3 ${completed ? 'fill-slate-300' : 'fill-slate-950'}`} />
                      <span>{completed ? 'Retake Task' : 'Start Task'}</span>
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* Main Grid: Weighted Breakdown, Recent Activity & Recommendations */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
        
        {/* 5-Factor Weighted Score Breakdown (2 cols) */}
        <div className="lg:col-span-2 bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-6">
          <div className="flex items-center justify-between border-b border-slate-800 pb-4">
            <div>
              <h3 className="text-base font-bold text-white flex items-center space-x-2">
                <Target className="w-4 h-4 text-teal-400" />
                <span>Deterministic Weighted Scoring Formula</span>
              </h3>
              <p className="text-xs text-slate-400 mt-0.5">Calculated in real time by the SLLAP Intelligence Engine</p>
            </div>
            <span className="text-xs font-mono bg-slate-800 px-2.5 py-1 rounded-lg text-teal-300 font-bold">
              Formula: 40/25/15/10/10
            </span>
          </div>

          <div className="space-y-4">
            {/* Gesture Accuracy (40%) */}
            <div>
              <div className="flex items-center justify-between text-xs mb-1">
                <span className="font-semibold text-slate-200">1. Gesture Accuracy (40% Weight)</span>
                <span className="font-mono text-teal-400 font-bold">{scoreBreakdown.gesture_accuracy_score}%</span>
              </div>
              <div className="w-full bg-slate-950 h-2 rounded-full overflow-hidden border border-slate-800">
                <div className="bg-teal-500 h-full rounded-full transition-all duration-300" style={{ width: `${scoreBreakdown.gesture_accuracy_score}%` }} />
              </div>
            </div>

            {/* Assessment Performance (25%) */}
            <div>
              <div className="flex items-center justify-between text-xs mb-1">
                <span className="font-semibold text-slate-200">2. Assessment Performance (25% Weight)</span>
                <span className="font-mono text-sky-400 font-bold">{scoreBreakdown.assessment_performance_score}%</span>
              </div>
              <div className="w-full bg-slate-950 h-2 rounded-full overflow-hidden border border-slate-800">
                <div className="bg-sky-500 h-full rounded-full transition-all duration-300" style={{ width: `${scoreBreakdown.assessment_performance_score}%` }} />
              </div>
            </div>

            {/* Lesson Completion (15%) */}
            <div>
              <div className="flex items-center justify-between text-xs mb-1">
                <span className="font-semibold text-slate-200">3. Lesson Completion (15% Weight)</span>
                <span className="font-mono text-indigo-400 font-bold">{scoreBreakdown.lesson_completion_score}%</span>
              </div>
              <div className="w-full bg-slate-950 h-2 rounded-full overflow-hidden border border-slate-800">
                <div className="bg-indigo-500 h-full rounded-full transition-all duration-300" style={{ width: `${scoreBreakdown.lesson_completion_score}%` }} />
              </div>
            </div>

            {/* Practice Consistency (10%) */}
            <div>
              <div className="flex items-center justify-between text-xs mb-1">
                <span className="font-semibold text-slate-200">4. Practice Consistency (10% Weight)</span>
                <span className="font-mono text-amber-400 font-bold">{scoreBreakdown.practice_consistency_score}%</span>
              </div>
              <div className="w-full bg-slate-950 h-2 rounded-full overflow-hidden border border-slate-800">
                <div className="bg-amber-500 h-full rounded-full transition-all duration-300" style={{ width: `${scoreBreakdown.practice_consistency_score}%` }} />
              </div>
            </div>

            {/* Skill Improvement Rate (10%) */}
            <div>
              <div className="flex items-center justify-between text-xs mb-1">
                <span className="font-semibold text-slate-200">5. Skill Improvement Rate (10% Weight)</span>
                <span className="font-mono text-emerald-400 font-bold">{scoreBreakdown.skill_improvement_rate_score}%</span>
              </div>
              <div className="w-full bg-slate-950 h-2 rounded-full overflow-hidden border border-slate-800">
                <div className="bg-emerald-500 h-full rounded-full transition-all duration-300" style={{ width: `${scoreBreakdown.skill_improvement_rate_score}%` }} />
              </div>
            </div>
          </div>

          {/* Recent Practice History Feed */}
          <div className="pt-4 border-t border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-300 flex items-center space-x-1.5">
                <Activity className="w-3.5 h-3.5 text-teal-400" />
                <span>Recent Practice Sessions</span>
              </h4>
              <span className="text-[11px] text-slate-500">Live Recording</span>
            </div>

            <div className="space-y-2">
              {practiceHistory.slice(0, 4).map((session) => {
                const targetSign = allSigns.find(s => s.id === session.sign_id);
                return (
                  <div 
                    key={session.id}
                    className="p-3 bg-slate-950/80 rounded-2xl border border-slate-800/80 flex items-center justify-between gap-3 hover:border-slate-700 transition"
                  >
                    <div className="flex items-center space-x-3">
                      <div className={`w-8 h-8 rounded-xl flex items-center justify-center font-bold text-xs ${
                        session.passed 
                          ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30' 
                          : 'bg-amber-500/15 text-amber-400 border border-amber-500/30'
                      }`}>
                        {session.accuracy}%
                      </div>
                      <div>
                        <div className="flex items-center space-x-2">
                          <span className="text-xs font-bold text-white">{session.sign_name}</span>
                          <span className={`text-[10px] px-1.5 py-0.2 rounded font-semibold ${
                            session.passed 
                              ? 'bg-emerald-950 text-emerald-300 border border-emerald-800' 
                              : 'bg-amber-950 text-amber-300 border border-amber-800'
                          }`}>
                            {session.passed ? 'Mastered' : 'Needs Practice'}
                          </span>
                        </div>
                        <span className="text-[10px] text-slate-500 font-mono">{formatTimeAgo(session.timestamp)} • +{session.duration_minutes}m</span>
                      </div>
                    </div>

                    <button
                      onClick={() => {
                        if (targetSign) {
                          handlePracticeTargetSign(targetSign);
                        } else {
                          onNavigate('practice');
                        }
                      }}
                      className="px-3 py-1.5 rounded-xl text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-teal-300 border border-slate-700 transition cursor-pointer flex items-center space-x-1"
                    >
                      <RotateCcw className="w-3 h-3" />
                      <span>Practice</span>
                    </button>
                  </div>
                );
              })}
            </div>
          </div>

        </div>

        {/* Personalized Recommendations (1 col) */}
        <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
          <h3 className="text-base font-bold text-white flex items-center space-x-2 border-b border-slate-800 pb-3">
            <Compass className="w-4 h-4 text-amber-400" />
            <span>Learning Recommendations</span>
          </h3>

          <div className="space-y-3">
            {dynamicRecommendations.map((rec) => (
              <div key={rec.id} className="p-3.5 bg-slate-950/80 rounded-2xl border border-slate-800 hover:border-teal-500/40 transition">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-teal-300">{rec.title}</span>
                  <span className="text-[10px] bg-slate-800 px-2 py-0.5 rounded text-slate-400">Priority {rec.priority}</span>
                </div>
                <p className="text-xs text-slate-400 mt-1.5 leading-relaxed">{rec.reason}</p>
                <button
                  onClick={() => {
                    if (rec.id === 103) {
                      onNavigate('certifications');
                    } else {
                      handlePracticeTargetSign(rec.sign);
                    }
                  }}
                  className="mt-3 text-xs font-semibold text-teal-400 hover:text-teal-300 flex items-center space-x-1 cursor-pointer"
                >
                  <span>{rec.id === 103 ? 'Open Certification Exams' : `Practice Sign '${rec.sign.name}'`}</span>
                  <ArrowRight className="w-3 h-3" />
                </button>
              </div>
            ))}
          </div>
        </div>

      </div>

    </div>
  );
};
