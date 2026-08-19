import React, { useState } from 'react';
import { 
  BookOpen, 
  Plus, 
  CheckCircle2, 
  Clock, 
  AlertCircle, 
  Award, 
  ThumbsUp, 
  Target, 
  UserCheck, 
  Video, 
  ChevronRight, 
  X, 
  MessageSquare, 
  Sparkles,
  Search,
  Filter,
  Check,
  RotateCcw,
  Pencil,
  Trash2
} from 'lucide-react';
import { Assignment, StudentSubmission, SignMastery } from '../../types/trainer';
import { SIGN_MASTERY_HEATMAP } from '../../data/trainerData';

interface AssignmentsTabProps {
  assignments: Assignment[];
  submissions: StudentSubmission[];
  isLight: boolean;
  cardBg: string;
  subCardBg: string;
  textPrimary: string;
  textSecondary: string;
  textMuted: string;
  onApproveSubmission: (submissionId: string, feedback: string) => void;
  onRequestRevision: (submissionId: string, feedback: string) => void;
  onCreateAssignment: (newAssignment: Omit<Assignment, 'id' | 'submittedCount' | 'status'>) => void;
  onUpdateAssignment?: (updatedAssignment: Assignment) => void;
  onDeleteAssignment?: (assignmentId: string) => void;
}

export const AssignmentsTab: React.FC<AssignmentsTabProps> = ({
  assignments,
  submissions,
  isLight,
  cardBg,
  subCardBg,
  textPrimary,
  textSecondary,
  textMuted,
  onApproveSubmission,
  onRequestRevision,
  onCreateAssignment,
  onUpdateAssignment,
  onDeleteAssignment
}) => {
  const [selectedCategory, setSelectedCategory] = useState<string>('All');
  const [selectedSubmissionForReview, setSelectedSubmissionForReview] = useState<StudentSubmission | null>(null);
  const [trainerFeedback, setTrainerFeedback] = useState<string>('');
  const [showCreateModal, setShowCreateModal] = useState<boolean>(false);

  // New assignment form state
  const [newTitle, setNewTitle] = useState<string>('');
  const [newCategory, setNewCategory] = useState<'Alphabet' | 'Numbers' | 'Fingerspelling' | 'Custom'>('Alphabet');
  const [newAssignedTo, setNewAssignedTo] = useState<string>('All Learners (5)');
  const [newSignsInput, setNewSignsInput] = useState<string>('A, B, C, D, E');
  const [newAccuracy, setNewAccuracy] = useState<number>(85);
  const [newDueDate, setNewDueDate] = useState<string>('Next Friday, 5:00 PM');
  const [newInstructions, setNewInstructions] = useState<string>('');

  // Edit assignment state
  const [editingAssignment, setEditingAssignment] = useState<Assignment | null>(null);
  const [editTitle, setEditTitle] = useState<string>('');
  const [editCategory, setEditCategory] = useState<'Alphabet' | 'Numbers' | 'Fingerspelling' | 'Custom'>('Alphabet');
  const [editAssignedTo, setEditAssignedTo] = useState<string>('All Learners (5)');
  const [editSignsInput, setEditSignsInput] = useState<string>('');
  const [editAccuracy, setEditAccuracy] = useState<number>(85);
  const [editDueDate, setEditDueDate] = useState<string>('');
  const [editInstructions, setEditInstructions] = useState<string>('');
  const [editStatus, setEditStatus] = useState<'Active' | 'Under Review' | 'Completed'>('Active');

  const filteredAssignments = assignments.filter(a => {
    if (selectedCategory === 'All') return true;
    return a.category === selectedCategory;
  });

  const pendingSubmissions = submissions.filter(s => s.status === 'Pending Review');
  const reviewedSubmissions = submissions.filter(s => s.status !== 'Pending Review');

  const handleOpenReview = (sub: StudentSubmission) => {
    setSelectedSubmissionForReview(sub);
    setTrainerFeedback(sub.trainerFeedback || '');
  };

  const handleApprove = () => {
    if (!selectedSubmissionForReview) return;
    onApproveSubmission(selectedSubmissionForReview.id, trainerFeedback);
    setSelectedSubmissionForReview(null);
  };

  const handleRevision = () => {
    if (!selectedSubmissionForReview) return;
    onRequestRevision(selectedSubmissionForReview.id, trainerFeedback);
    setSelectedSubmissionForReview(null);
  };

  const handleCreateSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;

    const targetSigns = newSignsInput
      .split(',')
      .map(s => s.trim().toUpperCase())
      .filter(s => s.length > 0);

    onCreateAssignment({
      title: newTitle.trim(),
      category: newCategory,
      assignedTo: newAssignedTo,
      targetSigns: targetSigns.length > 0 ? targetSigns : ['A', 'B', 'C'],
      targetAccuracy: newAccuracy,
      dueDate: newDueDate,
      totalAssigned: 5,
      instructions: newInstructions.trim() || 'Perform each sign with good posture and hold for at least 2 seconds.'
    });

    // Reset and close
    setNewTitle('');
    setNewInstructions('');
    setShowCreateModal(false);
  };

  const handleOpenEdit = (asgn: Assignment) => {
    setEditingAssignment(asgn);
    setEditTitle(asgn.title);
    setEditCategory(asgn.category);
    setEditAssignedTo(asgn.assignedTo);
    setEditSignsInput(asgn.targetSigns.join(', '));
    setEditAccuracy(asgn.targetAccuracy);
    setEditDueDate(asgn.dueDate);
    setEditInstructions(asgn.instructions || '');
    setEditStatus(asgn.status);
  };

  const handleEditSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingAssignment || !editTitle.trim()) return;

    const targetSigns = editSignsInput
      .split(',')
      .map(s => s.trim().toUpperCase())
      .filter(s => s.length > 0);

    const updated: Assignment = {
      ...editingAssignment,
      title: editTitle.trim(),
      category: editCategory,
      assignedTo: editAssignedTo,
      targetSigns: targetSigns.length > 0 ? targetSigns : editingAssignment.targetSigns,
      targetAccuracy: editAccuracy,
      dueDate: editDueDate.trim() || editingAssignment.dueDate,
      instructions: editInstructions.trim() || editingAssignment.instructions,
      status: editStatus
    };

    if (onUpdateAssignment) {
      onUpdateAssignment(updated);
    }
    setEditingAssignment(null);
  };

  const handleDelete = (id: string) => {
    if (onDeleteAssignment) {
      onDeleteAssignment(id);
    }
    setEditingAssignment(null);
  };

  return (
    <div className="space-y-8 animate-in fade-in">
      
      {/* Header with Call to Action */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <h2 className={`text-xl font-bold flex items-center space-x-2 ${textPrimary}`}>
            <BookOpen className="w-5 h-5 text-emerald-500" />
            <span>Assignments & Grading</span>
          </h2>
          <p className={`text-xs mt-1 ${textSecondary}`}>
            Assign customized signing tasks, review AI evaluated student attempts, and provide targeted coaching feedback.
          </p>
        </div>

        <button
          onClick={() => setShowCreateModal(true)}
          className="px-4 py-2.5 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white shadow-lg shadow-emerald-600/20 transition flex items-center space-x-2 cursor-pointer w-fit"
        >
          <Plus className="w-4 h-4" />
          <span>Create New Assignment</span>
        </button>
      </div>

      {/* Category Filter Pills */}
      <div className="flex flex-wrap items-center gap-2 pt-1 pb-1">
        {[
          { id: 'All', label: 'All Curricula' },
          { id: 'Alphabet', label: 'Alphabet (A–Z)' },
          { id: 'Numbers', label: 'Numbers (1–20)' },
          { id: 'Fingerspelling', label: 'Fingerspelling' },
          { id: 'Custom', label: 'Custom' }
        ].map((cat) => {
          const count = cat.id === 'All' 
            ? assignments.length 
            : assignments.filter(a => a.category === cat.id).length;
          const isSelected = selectedCategory === cat.id;
          return (
            <button
              key={cat.id}
              onClick={() => setSelectedCategory(cat.id)}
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

      {/* SECTION 1: Active Assignments Grid */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h3 className={`font-bold text-sm uppercase tracking-wider ${textMuted}`}>
            Active Assignments ({filteredAssignments.length})
          </h3>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
          {filteredAssignments.map((asgn) => {
            const completionPercent = Math.round((asgn.submittedCount / asgn.totalAssigned) * 100);
            return (
              <div
                key={asgn.id}
                className={`border rounded-3xl p-5 shadow-xl flex flex-col justify-between space-y-4 transition hover:border-emerald-500/50 ${cardBg}`}
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-bold uppercase tracking-wider bg-emerald-500/10 text-emerald-500 dark:text-emerald-400 border border-emerald-500/30 px-2.5 py-0.5 rounded-full">
                      {asgn.category}
                    </span>
                    <div className="flex items-center space-x-2">
                      <span className={`text-xs font-semibold ${
                        asgn.status === 'Completed' ? 'text-emerald-400' : 'text-amber-400'
                      }`}>
                        {asgn.status}
                      </span>
                      <button
                        onClick={() => handleOpenEdit(asgn)}
                        className={`p-1.5 rounded-lg transition flex items-center space-x-1 text-xs border ${
                          isLight 
                            ? 'bg-slate-100 hover:bg-emerald-50 border-slate-200 hover:border-emerald-300 text-slate-700 hover:text-emerald-700' 
                            : 'bg-slate-800 hover:bg-emerald-950/40 border-slate-700 hover:border-emerald-500/40 text-slate-300 hover:text-emerald-400'
                        }`}
                        title="Edit Assignment"
                      >
                        <Pencil className="w-3 h-3" />
                        <span className="font-semibold text-[11px]">Edit</span>
                      </button>
                    </div>
                  </div>

                  <h4 className={`font-bold text-base mt-2 ${textPrimary}`}>{asgn.title}</h4>
                  <p className={`text-xs mt-1 ${textSecondary}`}>{asgn.instructions}</p>

                  {/* Target signs chips */}
                  <div className="mt-3 space-y-1.5">
                    <span className={`text-[11px] font-medium ${textMuted}`}>Target Signs ({asgn.targetSigns.length}):</span>
                    <div className="flex flex-wrap gap-1.5">
                      {asgn.targetSigns.map((sign, idx) => (
                        <span
                          key={idx}
                          className={`text-[11px] font-mono font-bold px-2 py-0.5 rounded-lg border ${
                            isLight 
                              ? 'bg-slate-100 border-slate-200 text-slate-800' 
                              : 'bg-slate-800 border-slate-700 text-slate-200'
                          }`}
                        >
                          {sign}
                        </span>
                      ))}
                    </div>
                  </div>

                  {/* Target Accuracy & Assigned Cohort */}
                  <div className="mt-3 pt-3 border-t border-slate-200 dark:border-slate-800 flex items-center justify-between text-xs">
                    <span className={textSecondary}>Cohort: <strong className={textPrimary}>{asgn.assignedTo}</strong></span>
                    <span className="text-teal-400 font-bold font-mono">Target: {asgn.targetAccuracy}% Acc</span>
                  </div>
                </div>

                {/* Progress bar and due date */}
                <div className="space-y-2 pt-2 border-t border-slate-200 dark:border-slate-800">
                  <div className="flex items-center justify-between text-xs">
                    <span className={textMuted}>Submissions: {asgn.submittedCount} of {asgn.totalAssigned} submitted</span>
                    <span className="font-bold text-emerald-400 font-mono">{completionPercent}%</span>
                  </div>
                  <div className="w-full bg-slate-200 dark:bg-slate-800 h-2 rounded-full overflow-hidden">
                    <div 
                      className="bg-emerald-500 h-full rounded-full transition-all duration-500" 
                      style={{ width: `${completionPercent}%` }}
                    />
                  </div>
                  <div className="flex items-center justify-between text-[11px]">
                    <span className={textMuted}>Due: {asgn.dueDate}</span>
                    <span className={textMuted}>{asgn.totalAssigned - asgn.submittedCount} pending submission</span>
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* SECTION 2: Student Submissions Review Queue */}
      <div className="space-y-4">
        <div className="flex items-center justify-between border-b pb-2 border-slate-200 dark:border-slate-800">
          <div className="flex items-center space-x-2">
            <h3 className={`font-bold text-base ${textPrimary}`}>Student Submissions & Grading Queue</h3>
            {pendingSubmissions.length > 0 && (
              <span className="text-xs bg-amber-500/15 text-amber-400 font-bold px-2 py-0.5 rounded-full border border-amber-500/30">
                {pendingSubmissions.length} Pending Review
              </span>
            )}
          </div>
          <span className={`text-xs ${textMuted}`}>{submissions.length} Total Submissions</span>
        </div>

        <div className="grid grid-cols-1 gap-4">
          {submissions.map((sub) => {
            const isPending = sub.status === 'Pending Review';
            const isApproved = sub.status === 'Approved';
            return (
              <div
                key={sub.id}
                className={`border rounded-3xl p-5 shadow-lg transition flex flex-col md:flex-row md:items-center justify-between gap-4 ${cardBg} ${
                  isPending ? 'border-amber-500/40' : 'hover:border-slate-700'
                }`}
              >
                {/* Student info and submission meta */}
                <div className="space-y-2 max-w-xl">
                  <div className="flex items-center space-x-3">
                    <div className="w-10 h-10 rounded-2xl bg-emerald-500/15 text-emerald-400 font-bold font-mono flex items-center justify-center text-sm border border-emerald-500/30">
                      {sub.avatar}
                    </div>
                    <div>
                      <div className="flex items-center space-x-2">
                        <h4 className={`font-bold text-sm ${textPrimary}`}>{sub.traineeName}</h4>
                        <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase ${
                          isPending 
                            ? 'bg-amber-500/15 text-amber-400 border border-amber-500/30' 
                            : isApproved 
                              ? 'bg-emerald-500/15 text-emerald-400 border border-emerald-500/30' 
                              : 'bg-rose-500/15 text-rose-400 border border-rose-500/30'
                        }`}>
                          {sub.status}
                        </span>
                      </div>
                      <p className={`text-xs ${textSecondary}`}>{sub.assignmentTitle} • {sub.submittedAt}</p>
                    </div>
                  </div>

                  {/* Sign accuracy badges */}
                  <div className="flex flex-wrap items-center gap-1.5 pt-1">
                    {sub.signsBreakdown.map((s, idx) => (
                      <span
                        key={idx}
                        className={`text-[10px] font-mono px-2 py-0.5 rounded-md border flex items-center space-x-1 ${
                          s.accuracy >= 90 
                            ? 'bg-emerald-500/10 text-emerald-400 border-emerald-500/20' 
                            : s.accuracy >= 80 
                              ? 'bg-sky-500/10 text-sky-400 border-sky-500/20' 
                              : 'bg-amber-500/10 text-amber-400 border-amber-500/20'
                        }`}
                      >
                        <span className="font-bold">{s.sign}:</span>
                        <span>{s.accuracy}%</span>
                      </span>
                    ))}
                  </div>

                  {/* Feedback or growth area preview */}
                  <div className={`p-2.5 rounded-xl border text-xs ${subCardBg} flex items-start space-x-2`}>
                    <Sparkles className="w-3.5 h-3.5 text-emerald-400 shrink-0 mt-0.5" />
                    <div>
                      <span className="font-bold text-slate-300">Observation: </span>
                      <span className={textSecondary}>{sub.growthArea}</span>
                    </div>
                  </div>
                </div>

                {/* AI Score & Review Button */}
                <div className="flex sm:flex-col items-center sm:items-end justify-between gap-3 shrink-0 border-t sm:border-t-0 pt-3 sm:pt-0">
                  <div className="text-left sm:text-right">
                    <div className={`text-[10px] uppercase font-bold ${textMuted}`}>AI Accuracy Score</div>
                    <div className="text-2xl font-black font-mono text-emerald-400">{sub.aiScore}%</div>
                    <div className="text-[10px] text-slate-400 font-mono">Video: {sub.videoDuration}</div>
                  </div>

                  <button
                    onClick={() => handleOpenReview(sub)}
                    className={`px-4 py-2 rounded-xl text-xs font-bold transition flex items-center space-x-1.5 cursor-pointer shadow-sm ${
                      isPending 
                        ? 'bg-emerald-600 hover:bg-emerald-500 text-white shadow-emerald-600/20' 
                        : isLight 
                          ? 'bg-slate-100 hover:bg-slate-200 text-slate-700' 
                          : 'bg-slate-800 hover:bg-slate-700 text-slate-200'
                    }`}
                  >
                    <span>{isPending ? 'Review & Grade' : 'View Feedback'}</span>
                    <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* SECTION 3: Class Sign Mastery Heatmap */}
      <div className={`border rounded-3xl p-6 shadow-xl space-y-4 ${cardBg}`}>
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b pb-3 border-slate-200 dark:border-slate-800">
          <div>
            <h3 className={`font-bold text-base flex items-center space-x-2 ${textPrimary}`}>
              <Target className="w-4 h-4 text-teal-400" />
              <span>Cohort Sign Mastery Heatmap</span>
            </h3>
            <p className={`text-xs mt-0.5 ${textSecondary}`}>
              Aggregated retention and recognition accuracy across all assigned student practice sessions.
            </p>
          </div>
          <span className="text-[11px] font-mono text-emerald-400 font-bold bg-emerald-500/10 px-2.5 py-1 rounded-full border border-emerald-500/20">
            Cohort Average: 86.8%
          </span>
        </div>

        <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5 gap-3">
          {SIGN_MASTERY_HEATMAP.map((item, idx) => (
            <div 
              key={idx} 
              className={`p-3 rounded-2xl border ${subCardBg} space-y-1.5 transition hover:scale-[1.02]`}
            >
              <div className="flex items-center justify-between">
                <span className={`text-xs font-bold ${textPrimary}`}>{item.sign}</span>
                <span className={`text-[10px] font-bold px-1.5 py-0.5 rounded-full ${
                  item.status === 'Mastered' 
                    ? 'bg-emerald-500/15 text-emerald-400' 
                    : item.status === 'Good' 
                      ? 'bg-sky-500/15 text-sky-400' 
                      : 'bg-amber-500/15 text-amber-400'
                }`}>
                  {item.mastery}%
                </span>
              </div>
              <div className="w-full bg-slate-700/50 h-1.5 rounded-full overflow-hidden">
                <div 
                  className={`h-full rounded-full ${
                    item.status === 'Mastered' ? 'bg-emerald-400' : item.status === 'Good' ? 'bg-sky-400' : 'bg-amber-400'
                  }`}
                  style={{ width: `${item.mastery}%` }}
                />
              </div>
              <div className="flex items-center justify-between text-[10px] text-slate-400 font-mono">
                <span>{item.category}</span>
                <span>{item.attempts} attempts</span>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* MODAL 1: Review & Grade Submission Modal */}
      {selectedSubmissionForReview && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className={`max-w-2xl w-full rounded-3xl p-6 border shadow-2xl space-y-5 animate-in zoom-in-95 max-h-[90vh] overflow-y-auto ${cardBg}`}>
            
            {/* Modal Header */}
            <div className="flex items-center justify-between border-b pb-3 border-slate-200 dark:border-slate-800">
              <div className="flex items-center space-x-3">
                <div className="w-10 h-10 rounded-2xl bg-emerald-500/15 text-emerald-400 font-bold font-mono flex items-center justify-center text-sm border border-emerald-500/30">
                  {selectedSubmissionForReview.avatar}
                </div>
                <div>
                  <h3 className={`font-bold text-base ${textPrimary}`}>
                    Grading Review: {selectedSubmissionForReview.traineeName}
                  </h3>
                  <p className={`text-xs ${textSecondary}`}>
                    {selectedSubmissionForReview.assignmentTitle} • Recorded Duration: {selectedSubmissionForReview.videoDuration}
                  </p>
                </div>
              </div>

              <button
                onClick={() => setSelectedSubmissionForReview(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Score & Summary Banner */}
            <div className={`p-4 rounded-2xl border ${subCardBg} flex items-center justify-between`}>
              <div>
                <div className={`text-xs font-bold ${textMuted}`}>AI Confidence Evaluation</div>
                <div className="text-3xl font-black font-mono text-emerald-400">
                  {selectedSubmissionForReview.aiScore}% Match
                </div>
              </div>
              <div className="text-right space-y-1">
                <span className={`px-3 py-1 rounded-full text-xs font-bold uppercase ${
                  selectedSubmissionForReview.status === 'Approved' 
                    ? 'bg-emerald-500/15 text-emerald-400' 
                    : 'bg-amber-500/15 text-amber-400'
                }`}>
                  {selectedSubmissionForReview.status}
                </span>
                <div className={`text-[11px] ${textMuted}`}>Submitted: {selectedSubmissionForReview.submittedAt}</div>
              </div>
            </div>

            {/* Sign Breakdown Matrix */}
            <div className="space-y-2">
              <label className={`text-xs font-bold ${textPrimary}`}>Sign Performance Matrix:</label>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2.5">
                {selectedSubmissionForReview.signsBreakdown.map((item, idx) => (
                  <div key={idx} className={`p-3 rounded-xl border ${subCardBg} space-y-1`}>
                    <div className="flex items-center justify-between">
                      <span className={`font-bold text-xs ${textPrimary}`}>{item.sign}</span>
                      <span className="text-xs font-mono font-bold text-teal-400">{item.accuracy}%</span>
                    </div>
                    <div className="w-full bg-slate-700/60 h-1.5 rounded-full overflow-hidden">
                      <div 
                        className={`h-full rounded-full ${item.accuracy >= 90 ? 'bg-emerald-400' : 'bg-amber-400'}`} 
                        style={{ width: `${item.accuracy}%` }} 
                      />
                    </div>
                    <span className="text-[10px] text-slate-400">{item.status}</span>
                  </div>
                ))}
              </div>
            </div>

            {/* Strengths & Growth Areas */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div className="p-3.5 rounded-xl bg-emerald-500/10 border border-emerald-500/20 space-y-1">
                <div className="text-xs font-bold text-emerald-400 flex items-center space-x-1.5">
                  <ThumbsUp className="w-3.5 h-3.5" />
                  <span>Observed Strengths:</span>
                </div>
                <ul className="text-xs text-slate-300 list-disc list-inside space-y-0.5">
                  {selectedSubmissionForReview.strengths.map((s, idx) => (
                    <li key={idx}>{s}</li>
                  ))}
                </ul>
              </div>

              <div className="p-3.5 rounded-xl bg-amber-500/10 border border-amber-500/20 space-y-1">
                <div className="text-xs font-bold text-amber-400 flex items-center space-x-1.5">
                  <AlertCircle className="w-3.5 h-3.5" />
                  <span>Growth Opportunity:</span>
                </div>
                <p className="text-xs text-slate-300">{selectedSubmissionForReview.growthArea}</p>
              </div>
            </div>

            {/* Trainer Coaching Feedback Input */}
            <div className="space-y-2">
              <label className={`text-xs font-bold ${textPrimary}`}>Trainer Feedback & Next Steps:</label>
              <textarea
                rows={3}
                value={trainerFeedback}
                onChange={(e) => setTrainerFeedback(e.target.value)}
                placeholder="Add personalized praise, wrist positioning guidance, or next practice milestones..."
                className={`w-full p-3 rounded-xl text-xs border outline-none transition ${
                  isLight ? 'bg-white border-slate-200 text-slate-900 focus:border-emerald-500' : 'bg-slate-950 border-slate-800 text-slate-100 focus:border-emerald-500'
                }`}
              />
            </div>

            {/* Action Buttons */}
            <div className="flex flex-col sm:flex-row items-center justify-between gap-3 pt-2 border-t border-slate-200 dark:border-slate-800">
              <button
                onClick={() => setSelectedSubmissionForReview(null)}
                className="w-full sm:w-auto px-4 py-2 rounded-xl text-xs font-bold bg-slate-800 hover:bg-slate-700 text-slate-200 cursor-pointer"
              >
                Close
              </button>

              <div className="flex items-center space-x-2 w-full sm:w-auto">
                <button
                  onClick={handleRevision}
                  className="flex-1 sm:flex-initial px-4 py-2 rounded-xl text-xs font-bold bg-amber-600 hover:bg-amber-500 text-white transition flex items-center justify-center space-x-1.5 cursor-pointer"
                >
                  <RotateCcw className="w-3.5 h-3.5" />
                  <span>Request Revision</span>
                </button>

                <button
                  onClick={handleApprove}
                  className="flex-1 sm:flex-initial px-4 py-2 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white shadow-md shadow-emerald-600/20 transition flex items-center justify-center space-x-1.5 cursor-pointer"
                >
                  <CheckCircle2 className="w-4 h-4" />
                  <span>Approve & Award Sign Mastery</span>
                </button>
              </div>
            </div>

          </div>
        </div>
      )}

      {/* MODAL 2: Create New Assignment Modal */}
      {showCreateModal && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <form onSubmit={handleCreateSubmit} className={`max-w-lg w-full rounded-3xl p-6 border shadow-2xl space-y-4 animate-in zoom-in-95 ${cardBg}`}>
            
            <div className="flex items-center justify-between border-b pb-3 border-slate-200 dark:border-slate-800">
              <h3 className={`font-bold text-base ${textPrimary}`}>Create New Signing Assignment</h3>
              <button
                type="button"
                onClick={() => setShowCreateModal(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-3">
              <div>
                <label className={`text-xs font-bold ${textPrimary}`}>Assignment Title *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g., ASL Alphabet Vowels Practice (A, E, I, O, U)"
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  className={`w-full mt-1 px-3 py-2 rounded-xl text-xs border outline-none transition ${
                    isLight ? 'bg-white border-slate-200 text-slate-900 focus:border-emerald-500' : 'bg-slate-950 border-slate-800 text-slate-100 focus:border-emerald-500'
                  }`}
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className={`text-xs font-bold ${textPrimary}`}>Curriculum Category</label>
                  <select
                    value={newCategory}
                    onChange={(e) => setNewCategory(e.target.value as any)}
                    className={`w-full mt-1 px-3 py-2 rounded-xl text-xs border outline-none transition ${
                      isLight ? 'bg-white border-slate-200 text-slate-900' : 'bg-slate-950 border-slate-800 text-slate-100'
                    }`}
                  >
                    <option value="Alphabet">Alphabet (A–Z)</option>
                    <option value="Numbers">Numbers (1–20)</option>
                    <option value="Fingerspelling">Fingerspelling</option>
                    <option value="Custom">Custom</option>
                  </select>
                </div>

                <div>
                  <label className={`text-xs font-bold ${textPrimary}`}>Assigned Group</label>
                  <select
                    value={newAssignedTo}
                    onChange={(e) => setNewAssignedTo(e.target.value)}
                    className={`w-full mt-1 px-3 py-2 rounded-xl text-xs border outline-none transition ${
                      isLight ? 'bg-white border-slate-200 text-slate-900' : 'bg-slate-950 border-slate-800 text-slate-100'
                    }`}
                  >
                    <option value="All Learners (5)">All Learners (5)</option>
                    <option value="Standard Practice (2)">Standard Practice</option>
                    <option value="Gentle Pace (1)">Gentle Pace</option>
                    <option value="Single-Hand (1)">Single-Hand</option>
                    <option value="Beginners & Kids (1)">Beginners & Kids</option>
                  </select>
                </div>
              </div>

              <div>
                <label className={`text-xs font-bold ${textPrimary}`}>Target Signs (Comma Separated) *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g., A, B, C, D, E"
                  value={newSignsInput}
                  onChange={(e) => setNewSignsInput(e.target.value)}
                  className={`w-full mt-1 px-3 py-2 rounded-xl text-xs border outline-none transition ${
                    isLight ? 'bg-white border-slate-200 text-slate-900 focus:border-emerald-500' : 'bg-slate-950 border-slate-800 text-slate-100 focus:border-emerald-500'
                  }`}
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className={`text-xs font-bold ${textPrimary}`}>Target Accuracy: {newAccuracy}%</label>
                  <input
                    type="range"
                    min="70"
                    max="95"
                    step="1"
                    value={newAccuracy}
                    onChange={(e) => setNewAccuracy(parseInt(e.target.value))}
                    className="w-full mt-2 h-2 bg-slate-700 rounded-lg appearance-none cursor-pointer accent-emerald-500"
                  />
                </div>

                <div>
                  <label className={`text-xs font-bold ${textPrimary}`}>Due Date</label>
                  <input
                    type="text"
                    value={newDueDate}
                    onChange={(e) => setNewDueDate(e.target.value)}
                    placeholder="e.g., Next Friday, 5:00 PM"
                    className={`w-full mt-1 px-3 py-2 rounded-xl text-xs border outline-none transition ${
                      isLight ? 'bg-white border-slate-200 text-slate-900 focus:border-emerald-500' : 'bg-slate-950 border-slate-800 text-slate-100 focus:border-emerald-500'
                    }`}
                  />
                </div>
              </div>

              <div>
                <label className={`text-xs font-bold ${textPrimary}`}>Student Instructions</label>
                <textarea
                  rows={2}
                  placeholder="Explain special pacing, camera angle suggestions, or wrist posture..."
                  value={newInstructions}
                  onChange={(e) => setNewInstructions(e.target.value)}
                  className={`w-full mt-1 p-3 rounded-xl text-xs border outline-none transition ${
                    isLight ? 'bg-white border-slate-200 text-slate-900 focus:border-emerald-500' : 'bg-slate-950 border-slate-800 text-slate-100 focus:border-emerald-500'
                  }`}
                />
              </div>
            </div>

            <div className="flex justify-end space-x-2 pt-2 border-t border-slate-200 dark:border-slate-800">
              <button
                type="button"
                onClick={() => setShowCreateModal(false)}
                className="px-4 py-2 rounded-xl text-xs font-bold bg-slate-800 hover:bg-slate-700 text-slate-200 cursor-pointer"
              >
                Cancel
              </button>

              <button
                type="submit"
                className="px-4 py-2 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white cursor-pointer shadow-md shadow-emerald-600/20"
              >
                Publish Assignment
              </button>
            </div>

          </form>
        </div>
      )}

      {/* MODAL 3: Edit Existing Assignment Modal */}
      {editingAssignment && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <form onSubmit={handleEditSubmit} className={`max-w-lg w-full rounded-3xl p-6 border shadow-2xl space-y-4 animate-in zoom-in-95 ${cardBg}`}>
            
            <div className="flex items-center justify-between border-b pb-3 border-slate-200 dark:border-slate-800">
              <div className="flex items-center space-x-2">
                <div className="w-7 h-7 rounded-lg bg-emerald-500/10 text-emerald-400 flex items-center justify-center">
                  <Pencil className="w-4 h-4" />
                </div>
                <h3 className={`font-bold text-base ${textPrimary}`}>Edit Signing Assignment</h3>
              </div>
              <button
                type="button"
                onClick={() => setEditingAssignment(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 cursor-pointer"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="space-y-3">
              <div>
                <label className={`text-xs font-bold ${textPrimary}`}>Assignment Title *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g., ASL Alphabet Foundations Practice"
                  value={editTitle}
                  onChange={(e) => setEditTitle(e.target.value)}
                  className={`w-full mt-1 px-3 py-2 rounded-xl text-xs border outline-none transition ${
                    isLight ? 'bg-white border-slate-200 text-slate-900 focus:border-emerald-500' : 'bg-slate-950 border-slate-800 text-slate-100 focus:border-emerald-500'
                  }`}
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className={`text-xs font-bold ${textPrimary}`}>Curriculum Category</label>
                  <select
                    value={editCategory}
                    onChange={(e) => setEditCategory(e.target.value as any)}
                    className={`w-full mt-1 px-3 py-2 rounded-xl text-xs border outline-none transition ${
                      isLight ? 'bg-white border-slate-200 text-slate-900' : 'bg-slate-950 border-slate-800 text-slate-100'
                    }`}
                  >
                    <option value="Alphabet">Alphabet (A–Z)</option>
                    <option value="Numbers">Numbers (1–20)</option>
                    <option value="Fingerspelling">Fingerspelling</option>
                    <option value="Custom">Custom</option>
                  </select>
                </div>

                <div>
                  <label className={`text-xs font-bold ${textPrimary}`}>Assigned Group</label>
                  <select
                    value={editAssignedTo}
                    onChange={(e) => setEditAssignedTo(e.target.value)}
                    className={`w-full mt-1 px-3 py-2 rounded-xl text-xs border outline-none transition ${
                      isLight ? 'bg-white border-slate-200 text-slate-900' : 'bg-slate-950 border-slate-800 text-slate-100'
                    }`}
                  >
                    <option value="All Learners (5)">All Learners (5)</option>
                    <option value="Standard & Gentle Pace (4)">Standard & Gentle Pace (4)</option>
                    <option value="Standard Practice (2)">Standard Practice (2)</option>
                    <option value="Gentle Pace (1)">Gentle Pace (1)</option>
                    <option value="Single-Hand (1)">Single-Hand (1)</option>
                    <option value="Beginners & Kids (1)">Beginners & Kids (1)</option>
                    <option value="Marcus & Chloe (2)">Marcus & Chloe (2)</option>
                  </select>
                </div>
              </div>

              <div>
                <label className={`text-xs font-bold ${textPrimary}`}>Target Signs (Comma Separated) *</label>
                <input
                  type="text"
                  required
                  placeholder="e.g., A, B, C, D, E"
                  value={editSignsInput}
                  onChange={(e) => setEditSignsInput(e.target.value)}
                  className={`w-full mt-1 px-3 py-2 rounded-xl text-xs border outline-none transition ${
                    isLight ? 'bg-white border-slate-200 text-slate-900 focus:border-emerald-500' : 'bg-slate-950 border-slate-800 text-slate-100 focus:border-emerald-500'
                  }`}
                />
              </div>

              <div className="grid grid-cols-3 gap-3">
                <div>
                  <label className={`text-xs font-bold ${textPrimary}`}>Target: {editAccuracy}%</label>
                  <input
                    type="range"
                    min="70"
                    max="98"
                    step="1"
                    value={editAccuracy}
                    onChange={(e) => setEditAccuracy(parseInt(e.target.value))}
                    className="w-full mt-2 h-2 bg-slate-700 rounded-lg appearance-none cursor-pointer accent-emerald-500"
                  />
                </div>

                <div>
                  <label className={`text-xs font-bold ${textPrimary}`}>Due Date</label>
                  <input
                    type="text"
                    value={editDueDate}
                    onChange={(e) => setEditDueDate(e.target.value)}
                    placeholder="e.g., May 25, 2026"
                    className={`w-full mt-1 px-3 py-2 rounded-xl text-xs border outline-none transition ${
                      isLight ? 'bg-white border-slate-200 text-slate-900 focus:border-emerald-500' : 'bg-slate-950 border-slate-800 text-slate-100 focus:border-emerald-500'
                    }`}
                  />
                </div>

                <div>
                  <label className={`text-xs font-bold ${textPrimary}`}>Status</label>
                  <select
                    value={editStatus}
                    onChange={(e) => setEditStatus(e.target.value as any)}
                    className={`w-full mt-1 px-3 py-2 rounded-xl text-xs border outline-none transition ${
                      isLight ? 'bg-white border-slate-200 text-slate-900' : 'bg-slate-950 border-slate-800 text-slate-100'
                    }`}
                  >
                    <option value="Active">Active</option>
                    <option value="Under Review">Under Review</option>
                    <option value="Completed">Completed</option>
                  </select>
                </div>
              </div>

              <div>
                <label className={`text-xs font-bold ${textPrimary}`}>Student Instructions</label>
                <textarea
                  rows={2}
                  placeholder="Explain special pacing, camera angle suggestions, or wrist posture..."
                  value={editInstructions}
                  onChange={(e) => setEditInstructions(e.target.value)}
                  className={`w-full mt-1 p-3 rounded-xl text-xs border outline-none transition ${
                    isLight ? 'bg-white border-slate-200 text-slate-900 focus:border-emerald-500' : 'bg-slate-950 border-slate-800 text-slate-100 focus:border-emerald-500'
                  }`}
                />
              </div>
            </div>

            <div className="flex items-center justify-between pt-3 border-t border-slate-200 dark:border-slate-800">
              <button
                type="button"
                onClick={() => handleDelete(editingAssignment.id)}
                className="px-3 py-2 rounded-xl text-xs font-bold bg-rose-500/10 hover:bg-rose-500/20 text-rose-400 border border-rose-500/30 flex items-center space-x-1.5 transition cursor-pointer"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Delete Assignment</span>
              </button>

              <div className="flex items-center space-x-2">
                <button
                  type="button"
                  onClick={() => setEditingAssignment(null)}
                  className="px-4 py-2 rounded-xl text-xs font-bold bg-slate-800 hover:bg-slate-700 text-slate-200 cursor-pointer"
                >
                  Cancel
                </button>

                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white cursor-pointer shadow-md shadow-emerald-600/20 flex items-center space-x-1.5"
                >
                  <Check className="w-4 h-4" />
                  <span>Save Changes</span>
                </button>
              </div>
            </div>

          </form>
        </div>
      )}

    </div>
  );
};
