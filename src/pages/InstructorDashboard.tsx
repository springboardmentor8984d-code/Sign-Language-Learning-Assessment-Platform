import React, { useState } from 'react';
import { 
  Users, 
  BarChart2, 
  CheckCircle2, 
  AlertTriangle, 
  Search, 
  Filter, 
  BookOpen, 
  Clock, 
  MessageSquare, 
  Send, 
  Plus, 
  Calendar, 
  Sparkles, 
  ArrowUpRight, 
  Check, 
  ChevronRight, 
  ChevronDown, 
  Flame, 
  GraduationCap, 
  Target, 
  SlidersHorizontal,
  X,
  Award,
  RefreshCw,
  Pencil,
  Trash2
} from 'lucide-react';
import { useLighting } from '../context/LightingContext';
import { useAuth } from '../context/AuthContext';
import { GlobalAssignment } from '../types';

interface Student {
  id: string;
  name: string;
  avatar: string;
  email: string;
  level: 'Beginner' | 'Intermediate' | 'Advanced';
  score: number;
  streak: number;
  lastActive: string;
  status: 'Active' | 'Needs Support' | 'Excelling';
  completedLessons: number;
  weakArea: string;
  strongArea: string;
  recentSigns: { sign: string; score: number; date: string }[];
}

interface GestureMistake {
  id: string;
  sign: string;
  category: 'Alphabet' | 'Greeting' | 'Vocabulary' | 'Number';
  avgAccuracy: number;
  commonError: string;
  impactedStudents: number;
  tip: string;
}

interface ReviewItem {
  id: string;
  studentName: string;
  sign: string;
  attemptScore: number;
  flagReason: string;
  timestamp: string;
  status: 'Pending' | 'Reviewed';
}

export const InstructorDashboard: React.FC = () => {
  const { theme } = useLighting();
  const { assignments, createAssignment, updateAssignment, deleteAssignment } = useAuth();
  const isLight = theme === 'light';

  // Tabs
  const [activeTab, setActiveTab] = useState<'roster' | 'mistakes' | 'assignments' | 'reviews'>('roster');

  // Search & Filters for Roster
  const [searchQuery, setSearchQuery] = useState('');
  const [selectedLevel, setSelectedLevel] = useState<string>('All');
  const [selectedStatus, setSelectedStatus] = useState<string>('All');
  const [expandedStudentId, setExpandedStudentId] = useState<string | null>(null);

  // Modals state
  const [selectedStudentForMessage, setSelectedStudentForMessage] = useState<Student | null>(null);
  const [feedbackMessage, setFeedbackMessage] = useState('');
  const [showAssignmentModal, setShowAssignmentModal] = useState(false);
  const [newAssignmentTitle, setNewAssignmentTitle] = useState('');
  const [newAssignmentLevel, setNewAssignmentLevel] = useState('Beginner');
  const [newAssignmentDue, setNewAssignmentDue] = useState('2026-08-25');
  const [newAssignmentSigns, setNewAssignmentSigns] = useState('A, B, C, D, E');
  const [newAssignmentInstructions, setNewAssignmentInstructions] = useState('Practice each sign and maintain stable hand shape with ≥80% accuracy.');
  const [toastMessage, setToastMessage] = useState<string | null>(null);

  // Review status tracking
  const [reviewedItems, setReviewedItems] = useState<string[]>([]);

  const showToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => setToastMessage(null), 3500);
  };

  // Mock initial dataset
  const [students, setStudents] = useState<Student[]>([
    {
      id: 's-1',
      name: 'Maya Lin',
      avatar: 'ML',
      email: 'maya.lin@example.edu',
      level: 'Beginner',
      score: 86.5,
      streak: 6,
      lastActive: '15 mins ago',
      status: 'Active',
      completedLessons: 14,
      weakArea: "Sign 'B' thumb tuck placement",
      strongArea: "Sign 'A' and 'C' wrist posture",
      recentSigns: [
        { sign: 'HELLO', score: 94.2, date: 'Today' },
        { sign: 'THANK YOU', score: 91.0, date: 'Today' },
        { sign: 'B', score: 74.5, date: 'Yesterday' }
      ]
    },
    {
      id: 's-2',
      name: 'Jordan Brooks',
      avatar: 'JB',
      email: 'jordan.b@example.edu',
      level: 'Intermediate',
      score: 93.8,
      streak: 14,
      lastActive: '1 hour ago',
      status: 'Excelling',
      completedLessons: 28,
      weakArea: 'Fast dynamic transitions in two-word phrases',
      strongArea: 'Number signs 1-10 precision',
      recentSigns: [
        { sign: 'FAMILY', score: 96.0, date: 'Today' },
        { sign: 'FRIEND', score: 92.5, date: 'Yesterday' },
        { sign: 'HELP', score: 93.1, date: '2 days ago' }
      ]
    },
    {
      id: 's-3',
      name: 'Carlos Mendoza',
      avatar: 'CM',
      email: 'carlos.m@example.edu',
      level: 'Beginner',
      score: 68.2,
      streak: 2,
      lastActive: '3 hours ago',
      status: 'Needs Support',
      completedLessons: 8,
      weakArea: "Sign 'C' arch curvature & palm facing",
      strongArea: "Sign 'HELLO' wave rhythm",
      recentSigns: [
        { sign: 'C', score: 62.0, date: 'Today' },
        { sign: 'A', score: 71.5, date: 'Yesterday' },
        { sign: 'B', score: 66.0, date: '2 days ago' }
      ]
    },
    {
      id: 's-4',
      name: 'Aisha Patel',
      avatar: 'AP',
      email: 'aisha.p@example.edu',
      level: 'Advanced',
      score: 96.4,
      streak: 21,
      lastActive: '30 mins ago',
      status: 'Excelling',
      completedLessons: 42,
      weakArea: 'Subtle finger tension during rapid fingerspelling',
      strongArea: 'Conversational sentence flow & facial markers',
      recentSigns: [
        { sign: 'EXCUSE ME', score: 98.2, date: 'Today' },
        { sign: 'PLEASE', score: 95.7, date: 'Today' },
        { sign: 'WATER', score: 96.0, date: 'Yesterday' }
      ]
    },
    {
      id: 's-5',
      name: 'Liam Davies',
      avatar: 'LD',
      email: 'liam.d@example.edu',
      level: 'Beginner',
      score: 72.8,
      streak: 3,
      lastActive: '5 hours ago',
      status: 'Needs Support',
      completedLessons: 9,
      weakArea: 'Finger spread consistency on letter B',
      strongArea: 'Letter L thumb-index perpendicularity',
      recentSigns: [
        { sign: 'B', score: 68.4, date: 'Yesterday' },
        { sign: 'L', score: 89.2, date: 'Yesterday' },
        { sign: 'A', score: 75.0, date: '3 days ago' }
      ]
    },
    {
      id: 's-6',
      name: 'Elena Rostova',
      avatar: 'ER',
      email: 'elena.r@example.edu',
      level: 'Intermediate',
      score: 89.5,
      streak: 9,
      lastActive: '20 mins ago',
      status: 'Active',
      completedLessons: 22,
      weakArea: 'Thumb placement in letter G vs H',
      strongArea: 'Everyday greetings clarity',
      recentSigns: [
        { sign: 'WATER', score: 91.5, date: 'Today' },
        { sign: 'THANK YOU', score: 94.0, date: 'Today' },
        { sign: 'GOOD MORNING', score: 88.0, date: 'Yesterday' }
      ]
    }
  ]);

  const mistakes: GestureMistake[] = [
    {
      id: 'm-1',
      sign: 'Letter B',
      category: 'Alphabet',
      avgAccuracy: 71.4,
      commonError: 'Thumb sticking outwards rather than folded across the palm base.',
      impactedStudents: 7,
      tip: 'Remind learners to keep the thumb folded tightly across the lower palm with four fingers flat together.'
    },
    {
      id: 'm-2',
      sign: 'Letter C',
      category: 'Alphabet',
      avgAccuracy: 74.8,
      commonError: 'Hand held too flat or palm facing sideways instead of angled forward.',
      impactedStudents: 5,
      tip: 'Encourage learners to imagine holding a small ball to keep a natural round C-curve.'
    },
    {
      id: 'm-3',
      sign: 'THANK YOU',
      category: 'Greeting',
      avgAccuracy: 79.2,
      commonError: 'Movement starts too far from chin or moves sideways instead of straight forward.',
      impactedStudents: 4,
      tip: 'Start with fingertips gently near chin and move outward smoothly towards the conversation partner.'
    },
    {
      id: 'm-4',
      sign: 'FAMILY',
      category: 'Vocabulary',
      avgAccuracy: 81.0,
      commonError: 'F-handshapes separating too early during the circular motion.',
      impactedStudents: 3,
      tip: 'Maintain index-thumb touch circles as hands sweep outward and pinkies meet at the completion.'
    }
  ];

  const reviewQueue: ReviewItem[] = [
    {
      id: 'rev-1',
      studentName: 'Carlos Mendoza',
      sign: 'Letter C',
      attemptScore: 62.0,
      flagReason: 'Low arch curvature score (3 consecutive attempts under 65%)',
      timestamp: 'Today at 02:45 PM',
      status: 'Pending'
    },
    {
      id: 'rev-2',
      studentName: 'Liam Davies',
      sign: 'Letter B',
      attemptScore: 68.4,
      flagReason: 'Thumb tuck position variance flagged by detection engine',
      timestamp: 'Today at 01:15 PM',
      status: 'Pending'
    },
    {
      id: 'rev-3',
      studentName: 'Maya Lin',
      sign: 'Beginner Certification Test',
      attemptScore: 88.5,
      flagReason: 'Certification readiness review for final approval',
      timestamp: 'Yesterday at 04:30 PM',
      status: 'Pending'
    }
  ];

  // Filtering students
  const filteredStudents = students.filter(student => {
    const matchesSearch = student.name.toLowerCase().includes(searchQuery.toLowerCase()) || 
                          student.email.toLowerCase().includes(searchQuery.toLowerCase()) ||
                          student.weakArea.toLowerCase().includes(searchQuery.toLowerCase());
    const matchesLevel = selectedLevel === 'All' || student.level === selectedLevel;
    const matchesStatus = selectedStatus === 'All' || student.status === selectedStatus;
    return matchesSearch && matchesLevel && matchesStatus;
  });

  const handleSendFeedback = (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedStudentForMessage || !feedbackMessage.trim()) return;
    showToast(`Feedback message successfully sent to ${selectedStudentForMessage.name}!`);
    setFeedbackMessage('');
    setSelectedStudentForMessage(null);
  };

  const [editingInstructorAssignment, setEditingInstructorAssignment] = useState<GlobalAssignment | null>(null);
  const [editInstructorTitle, setEditInstructorTitle] = useState<string>('');
  const [editInstructorLevel, setEditInstructorLevel] = useState<string>('Beginner');
  const [editInstructorDue, setEditInstructorDue] = useState<string>('');
  const [editInstructorSignsCount, setEditInstructorSignsCount] = useState<number>(5);

  const handleOpenEditInstructorAssignment = (asgn: GlobalAssignment) => {
    setEditingInstructorAssignment(asgn);
    setEditInstructorTitle(asgn.title);
    setEditInstructorLevel(asgn.targetLevel || 'Beginner');
    setEditInstructorDue(asgn.dueDate);
    setEditInstructorSignsCount(asgn.targetSigns?.length || 5);
  };

  const handleSaveEditInstructorAssignment = (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingInstructorAssignment || !editInstructorTitle.trim()) return;

    updateAssignment(editingInstructorAssignment.id, {
      title: editInstructorTitle.trim(),
      targetLevel: editInstructorLevel,
      dueDate: editInstructorDue
    });

    showToast(`Updated assignment "${editInstructorTitle}"`);
    setEditingInstructorAssignment(null);
  };

  const handleDeleteInstructorAssignment = (id: string) => {
    deleteAssignment(id);
    showToast('Assignment removed successfully.');
    setEditingInstructorAssignment(null);
  };

  const handleCreateAssignment = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newAssignmentTitle.trim()) return;

    const targetSigns = newAssignmentSigns
      .split(',')
      .map(s => s.trim().toUpperCase())
      .filter(s => s.length > 0);

    const created = createAssignment({
      title: newAssignmentTitle.trim(),
      targetLevel: newAssignmentLevel,
      dueDate: newAssignmentDue,
      targetSigns: targetSigns.length > 0 ? targetSigns : ['A', 'B', 'C', 'D', 'E'],
      category: 'Alphabet',
      creatorRole: 'Instructor',
      instructions: newAssignmentInstructions.trim() || 'Practice the assigned signs with high hand shape fidelity and hold stability.'
    });

    setNewAssignmentTitle('');
    setShowAssignmentModal(false);
    showToast(`New assignment "${created.title}" published to student dashboards!`);
  };

  const handleApproveReview = (id: string, studentName: string) => {
    setReviewedItems(prev => [...prev, id]);
    showToast(`Review for ${studentName} approved and feedback logged!`);
  };

  // Card theme helpers
  const cardBg = isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900 border-slate-800/90 shadow-xl';
  const subCardBg = isLight ? 'bg-slate-50 border-slate-200' : 'bg-slate-950/70 border-slate-800/80';
  const textPrimary = isLight ? 'text-slate-900' : 'text-white';
  const textSecondary = isLight ? 'text-slate-600' : 'text-slate-400';
  const textMuted = isLight ? 'text-slate-500' : 'text-slate-500';

  return (
    <div className={`max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-7 animate-in fade-in ${isLight ? 'text-slate-800' : 'text-slate-100'}`}>
      
      {/* Toast Notification */}
      {toastMessage && (
        <div className="fixed bottom-6 right-6 z-50 bg-emerald-600 text-white px-4 py-3 rounded-2xl shadow-2xl flex items-center space-x-2.5 animate-in slide-in-from-bottom-5">
          <CheckCircle2 className="w-5 h-5 text-emerald-200 shrink-0" />
          <span className="text-sm font-medium">{toastMessage}</span>
        </div>
      )}

      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-xs font-bold uppercase tracking-wider bg-indigo-500/15 text-indigo-400 border border-indigo-500/30 px-3 py-0.5 rounded-full inline-flex items-center space-x-1.5">
              <GraduationCap className="w-3.5 h-3.5" />
              <span>Instructor Portal</span>
            </span>
          </div>

          <h1 className={`text-2xl sm:text-3xl font-bold mt-2 ${textPrimary}`}>
            Student Progress & Evaluation
          </h1>
          <p className={`text-sm mt-1 ${textSecondary}`}>
            Review student practice sessions, identify common gesture challenges, and assign targeted practice tasks.
          </p>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={() => setShowAssignmentModal(true)}
            className="px-4 py-2.5 rounded-xl text-xs font-bold bg-indigo-600 hover:bg-indigo-500 text-white shadow-lg shadow-indigo-600/20 transition flex items-center space-x-2"
          >
            <Plus className="w-4 h-4" />
            <span>New Assignment</span>
          </button>
        </div>
      </div>

      {/* Key Metrics Overview (Interactive Cards) */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        {/* Enrolled Students Card */}
        <button
          onClick={() => setActiveTab('roster')}
          className={`border rounded-2xl p-5 text-left transition-all duration-200 cursor-pointer ${cardBg} ${
            activeTab === 'roster'
              ? 'ring-2 ring-indigo-500 shadow-lg shadow-indigo-500/10'
              : 'hover:border-indigo-500/50 hover:shadow-md'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className={`text-xs font-bold uppercase tracking-wide ${textMuted}`}>Enrolled Students</span>
            <div className="w-8 h-8 rounded-xl bg-indigo-500/10 text-indigo-400 flex items-center justify-center">
              <Users className="w-4 h-4" />
            </div>
          </div>
          <p className={`text-3xl font-black mt-2 font-mono ${textPrimary}`}>{students.length}</p>
          <div className="flex items-center space-x-1.5 mt-1.5 text-xs text-emerald-400 font-medium">
            <ArrowUpRight className="w-3.5 h-3.5" />
            <span>Click to view Roster</span>
          </div>
        </button>

        {/* Average Sign Accuracy Card */}
        <button
          onClick={() => setActiveTab('mistakes')}
          className={`border rounded-2xl p-5 text-left transition-all duration-200 cursor-pointer ${cardBg} ${
            activeTab === 'mistakes'
              ? 'ring-2 ring-teal-500 shadow-lg shadow-teal-500/10'
              : 'hover:border-teal-500/50 hover:shadow-md'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className={`text-xs font-bold uppercase tracking-wide ${textMuted}`}>Average Sign Accuracy</span>
            <div className="w-8 h-8 rounded-xl bg-teal-500/10 text-teal-400 flex items-center justify-center">
              <Target className="w-4 h-4" />
            </div>
          </div>
          <p className="text-3xl font-black mt-2 font-mono text-teal-400">
            {(students.reduce((sum, s) => sum + s.score, 0) / students.length).toFixed(1)}%
          </p>
          <div className="flex items-center space-x-1.5 mt-1.5 text-xs text-emerald-400 font-medium">
            <ArrowUpRight className="w-3.5 h-3.5" />
            <span>Click for Mistake Analytics</span>
          </div>
        </button>

        {/* Lessons Practiced Card */}
        <button
          onClick={() => setActiveTab('assignments')}
          className={`border rounded-2xl p-5 text-left transition-all duration-200 cursor-pointer ${cardBg} ${
            activeTab === 'assignments'
              ? 'ring-2 ring-sky-500 shadow-lg shadow-sky-500/10'
              : 'hover:border-sky-500/50 hover:shadow-md'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className={`text-xs font-bold uppercase tracking-wide ${textMuted}`}>Lessons Practiced</span>
            <div className="w-8 h-8 rounded-xl bg-sky-500/10 text-sky-400 flex items-center justify-center">
              <BookOpen className="w-4 h-4" />
            </div>
          </div>
          <p className={`text-3xl font-black mt-2 font-mono ${textPrimary}`}>184</p>
          <div className="flex items-center space-x-1.5 mt-1.5 text-xs text-sky-400 font-medium">
            <span>Click for Assignments ({assignments.length})</span>
          </div>
        </button>

        {/* Review Queue Card */}
        <button
          onClick={() => setActiveTab('reviews')}
          className={`border rounded-2xl p-5 text-left transition-all duration-200 cursor-pointer ${cardBg} ${
            activeTab === 'reviews'
              ? 'ring-2 ring-amber-500 shadow-lg shadow-amber-500/10'
              : 'hover:border-amber-500/50 hover:shadow-md'
          }`}
        >
          <div className="flex items-center justify-between">
            <span className={`text-xs font-bold uppercase tracking-wide ${textMuted}`}>Review Queue</span>
            <div className="w-8 h-8 rounded-xl bg-amber-500/10 text-amber-400 flex items-center justify-center">
              <AlertTriangle className="w-4 h-4" />
            </div>
          </div>
          <p className="text-3xl font-black mt-2 font-mono text-amber-400">
            {reviewQueue.filter(r => !reviewedItems.includes(r.id)).length}
          </p>
          <div className={`text-xs mt-1.5 ${textSecondary}`}>
            <span>Click to review flagged attempts</span>
          </div>
        </button>
      </div>

      {/* Navigation Tabs */}
      <div className="flex items-center space-x-2 border-b pb-1 overflow-x-auto border-slate-700/50">
        <button
          onClick={() => setActiveTab('roster')}
          className={`px-4 py-2.5 rounded-xl text-xs font-bold flex items-center space-x-2 transition shrink-0 ${
            activeTab === 'roster'
              ? 'bg-indigo-600 text-white shadow-md'
              : isLight
              ? 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
              : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
          }`}
        >
          <Users className="w-4 h-4" />
          <span>Student Roster ({students.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('mistakes')}
          className={`px-4 py-2.5 rounded-xl text-xs font-bold flex items-center space-x-2 transition shrink-0 ${
            activeTab === 'mistakes'
              ? 'bg-indigo-600 text-white shadow-md'
              : isLight
              ? 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
              : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
          }`}
        >
          <AlertTriangle className="w-4 h-4" />
          <span>Common Mistakes & Gesture Tips</span>
        </button>

        <button
          onClick={() => setActiveTab('assignments')}
          className={`px-4 py-2.5 rounded-xl text-xs font-bold flex items-center space-x-2 transition shrink-0 ${
            activeTab === 'assignments'
              ? 'bg-indigo-600 text-white shadow-md'
              : isLight
              ? 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
              : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
          }`}
        >
          <BookOpen className="w-4 h-4" />
          <span>Class Assignments ({assignments.length})</span>
        </button>

        <button
          onClick={() => setActiveTab('reviews')}
          className={`px-4 py-2.5 rounded-xl text-xs font-bold flex items-center space-x-2 transition shrink-0 ${
            activeTab === 'reviews'
              ? 'bg-indigo-600 text-white shadow-md'
              : isLight
              ? 'text-slate-600 hover:text-slate-900 hover:bg-slate-100'
              : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800/60'
          }`}
        >
          <MessageSquare className="w-4 h-4" />
          <span>Review & Feedback Queue</span>
          {reviewQueue.filter(r => !reviewedItems.includes(r.id)).length > 0 && (
            <span className="w-2 h-2 rounded-full bg-amber-400" />
          )}
        </button>
      </div>

      {/* TAB 1: STUDENT ROSTER */}
      {activeTab === 'roster' && (
        <div className={`border rounded-3xl p-6 space-y-5 ${cardBg}`}>
          
          {/* Filter and Search Bar */}
          <div className="flex flex-col md:flex-row md:items-center justify-between gap-3">
            <div className="relative flex-1 max-w-md">
              <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
              <input
                type="text"
                placeholder="Search student name, email, or weak sign..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className={`w-full pl-10 pr-4 py-2.5 rounded-xl text-xs border outline-none transition ${
                  isLight 
                    ? 'bg-slate-50 border-slate-200 text-slate-900 focus:border-indigo-500' 
                    : 'bg-slate-950 border-slate-800 text-slate-200 focus:border-indigo-500'
                }`}
              />
            </div>

            <div className="flex flex-wrap items-center gap-2">
              <div className="flex items-center space-x-1.5 text-xs">
                <span className={textMuted}>Level:</span>
                {['All', 'Beginner', 'Intermediate', 'Advanced'].map(lvl => (
                  <button
                    key={lvl}
                    onClick={() => setSelectedLevel(lvl)}
                    className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition ${
                      selectedLevel === lvl
                        ? 'bg-indigo-600 text-white'
                        : isLight
                        ? 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                        : 'bg-slate-800 text-slate-400 hover:bg-slate-700'
                    }`}
                  >
                    {lvl}
                  </button>
                ))}
              </div>

              <div className="flex items-center space-x-1.5 text-xs ml-2">
                <span className={textMuted}>Status:</span>
                {['All', 'Active', 'Needs Support', 'Excelling'].map(st => (
                  <button
                    key={st}
                    onClick={() => setSelectedStatus(st)}
                    className={`px-2.5 py-1 rounded-lg text-xs font-semibold transition ${
                      selectedStatus === st
                        ? 'bg-indigo-600 text-white'
                        : isLight
                        ? 'bg-slate-100 text-slate-600 hover:bg-slate-200'
                        : 'bg-slate-800 text-slate-400 hover:bg-slate-700'
                    }`}
                  >
                    {st}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Roster Table */}
          <div className="overflow-x-auto rounded-2xl border border-slate-800/80">
            <table className="w-full text-left text-xs">
              <thead className={`${isLight ? 'bg-slate-100 text-slate-600' : 'bg-slate-950 text-slate-400'} uppercase font-bold tracking-wider border-b border-slate-800/60`}>
                <tr>
                  <th className="p-4">Student</th>
                  <th className="p-4">Level</th>
                  <th className="p-4">Average Accuracy</th>
                  <th className="p-4">Daily Streak</th>
                  <th className="p-4">Status</th>
                  <th className="p-4">Focus Area</th>
                  <th className="p-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className={`divide-y ${isLight ? 'divide-slate-200 text-slate-800' : 'divide-slate-800/70 text-slate-200'}`}>
                {filteredStudents.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="p-8 text-center text-slate-400">
                      No students found matching your search and filter criteria.
                    </td>
                  </tr>
                ) : (
                  filteredStudents.map((s) => {
                    const isExpanded = expandedStudentId === s.id;
                    return (
                      <React.Fragment key={s.id}>
                        <tr 
                          className={`transition ${
                            isLight ? 'hover:bg-slate-50' : 'hover:bg-slate-850/60'
                          } ${isExpanded ? (isLight ? 'bg-slate-50' : 'bg-slate-800/30') : ''}`}
                        >
                          <td className="p-4">
                            <div className="flex items-center space-x-3">
                              <div className="w-8 h-8 rounded-full bg-gradient-to-tr from-indigo-600 to-purple-500 text-white font-bold flex items-center justify-center text-xs shrink-0 shadow-sm">
                                {s.avatar}
                              </div>
                              <div>
                                <div className="font-bold text-slate-100 flex items-center space-x-1.5">
                                  <span className={textPrimary}>{s.name}</span>
                                </div>
                                <div className={`text-[11px] ${textMuted}`}>{s.email}</div>
                              </div>
                            </div>
                          </td>
                          <td className="p-4">
                            <span className={`px-2.5 py-1 rounded-md text-[11px] font-semibold ${
                              s.level === 'Beginner'
                                ? 'bg-sky-500/15 text-sky-400 border border-sky-500/20'
                                : s.level === 'Intermediate'
                                ? 'bg-indigo-500/15 text-indigo-400 border border-indigo-500/20'
                                : 'bg-purple-500/15 text-purple-400 border border-purple-500/20'
                            }`}>
                              {s.level}
                            </span>
                          </td>
                          <td className="p-4">
                            <div className="flex items-center space-x-2">
                              <span className={`font-mono font-bold text-sm ${
                                s.score >= 90 ? 'text-emerald-400' : s.score >= 75 ? 'text-teal-400' : 'text-amber-400'
                              }`}>
                                {s.score}%
                              </span>
                              <div className="w-16 h-1.5 bg-slate-800 rounded-full overflow-hidden hidden sm:block">
                                <div 
                                  className={`h-full rounded-full ${
                                    s.score >= 90 ? 'bg-emerald-400' : s.score >= 75 ? 'bg-teal-400' : 'bg-amber-400'
                                  }`} 
                                  style={{ width: `${s.score}%` }} 
                                />
                              </div>
                            </div>
                          </td>
                          <td className="p-4">
                            <div className="flex items-center space-x-1 font-semibold text-amber-400">
                              <Flame className="w-3.5 h-3.5 fill-amber-400" />
                              <span>{s.streak}d</span>
                            </div>
                          </td>
                          <td className="p-4">
                            <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${
                              s.status === 'Excelling'
                                ? 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
                                : s.status === 'Active'
                                ? 'bg-indigo-500/20 text-indigo-300 border border-indigo-500/30'
                                : 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                            }`}>
                              {s.status}
                            </span>
                          </td>
                          <td className={`p-4 max-w-xs truncate ${textSecondary}`}>
                            {s.weakArea}
                          </td>
                          <td className="p-4 text-right">
                            <div className="flex items-center justify-end space-x-2">
                              <button
                                onClick={() => setSelectedStudentForMessage(s)}
                                className="px-2.5 py-1.5 rounded-lg text-xs font-semibold bg-indigo-500/10 hover:bg-indigo-500/20 text-indigo-400 border border-indigo-500/20 transition flex items-center space-x-1"
                                title="Send feedback message"
                              >
                                <Send className="w-3 h-3" />
                                <span className="hidden sm:inline">Message</span>
                              </button>
                              <button
                                onClick={() => setExpandedStudentId(isExpanded ? null : s.id)}
                                className={`p-1.5 rounded-lg transition ${
                                  isLight ? 'hover:bg-slate-200 text-slate-600' : 'hover:bg-slate-800 text-slate-400'
                                }`}
                              >
                                {isExpanded ? <ChevronDown className="w-4 h-4" /> : <ChevronRight className="w-4 h-4" />}
                              </button>
                            </div>
                          </td>
                        </tr>

                        {/* Expanded Student Insights Drawer */}
                        {isExpanded && (
                          <tr className={isLight ? 'bg-slate-50/70' : 'bg-slate-950/70'}>
                            <td colSpan={7} className="p-5 border-t border-b border-slate-800/80">
                              <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                                <div className={`p-4 rounded-xl border ${subCardBg}`}>
                                  <div className="font-bold text-xs text-slate-200 flex items-center space-x-1.5">
                                    <Target className="w-3.5 h-3.5 text-teal-400" />
                                    <span>Strengths & Weaknesses</span>
                                  </div>
                                  <div className="mt-2 space-y-2 text-xs">
                                    <div>
                                      <span className="text-emerald-400 font-semibold">Strong: </span>
                                      <span className={textSecondary}>{s.strongArea}</span>
                                    </div>
                                    <div>
                                      <span className="text-amber-400 font-semibold">Needs Focus: </span>
                                      <span className={textSecondary}>{s.weakArea}</span>
                                    </div>
                                  </div>
                                </div>

                                <div className={`p-4 rounded-xl border ${subCardBg}`}>
                                  <div className="font-bold text-xs text-slate-200 flex items-center space-x-1.5">
                                    <Clock className="w-3.5 h-3.5 text-sky-400" />
                                    <span>Recent Practice Activity</span>
                                  </div>
                                  <div className="mt-2 space-y-1.5 text-xs">
                                    {s.recentSigns.map((rs, i) => (
                                      <div key={i} className="flex items-center justify-between text-[11px]">
                                        <span className="font-bold font-mono text-slate-300">{rs.sign}</span>
                                        <div className="flex items-center space-x-2">
                                          <span className="font-mono text-teal-400 font-bold">{rs.score}%</span>
                                          <span className="text-slate-500">{rs.date}</span>
                                        </div>
                                      </div>
                                    ))}
                                  </div>
                                </div>

                                <div className={`p-4 rounded-xl border ${subCardBg} flex flex-col justify-between`}>
                                  <div>
                                    <div className="font-bold text-xs text-slate-200 flex items-center space-x-1.5">
                                      <GraduationCap className="w-3.5 h-3.5 text-indigo-400" />
                                      <span>Curriculum Summary</span>
                                    </div>
                                    <div className={`mt-2 text-xs ${textSecondary}`}>
                                      Completed <span className="font-bold text-slate-100">{s.completedLessons} modules</span>. Active {s.lastActive}.
                                    </div>
                                  </div>
                                  <button
                                    onClick={() => setSelectedStudentForMessage(s)}
                                    className="mt-3 w-full py-2 rounded-lg text-xs font-bold bg-indigo-600 hover:bg-indigo-500 text-white transition flex items-center justify-center space-x-1.5"
                                  >
                                    <MessageSquare className="w-3.5 h-3.5" />
                                    <span>Send Feedback Notes</span>
                                  </button>
                                </div>
                              </div>
                            </td>
                          </tr>
                        )}
                      </React.Fragment>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* TAB 2: COMMON MISTAKES & GESTURE TIPS */}
      {activeTab === 'mistakes' && (
        <div className={`border rounded-3xl p-6 space-y-6 ${cardBg}`}>
          <div>
            <h3 className={`text-base font-bold flex items-center space-x-2 ${textPrimary}`}>
              <AlertTriangle className="w-4 h-4 text-amber-400" />
              <span>Common Gesture Challenges & Remediation</span>
            </h3>
            <p className={`text-xs mt-1 ${textSecondary}`}>
              Aggregated mistake analysis from live webcam detection sessions across all enrolled learners.
            </p>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {mistakes.map(m => (
              <div key={m.id} className={`p-5 rounded-2xl border space-y-3.5 ${subCardBg}`}>
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-2.5">
                    <span className="font-black text-sm px-3 py-1 rounded-lg bg-indigo-500/15 text-indigo-400 border border-indigo-500/30 font-mono">
                      {m.sign}
                    </span>
                    <span className={`text-xs font-semibold ${textMuted}`}>({m.category})</span>
                  </div>
                  <div className="text-right">
                    <div className="text-xs font-mono font-bold text-amber-400">{m.avgAccuracy}% accuracy</div>
                    <div className="text-[10px] text-rose-400 font-semibold">{m.impactedStudents} learners affected</div>
                  </div>
                </div>

                <div className="space-y-1 text-xs">
                  <div className="font-semibold text-slate-300">Observed Pattern:</div>
                  <p className={textSecondary}>{m.commonError}</p>
                </div>

                <div className="p-3 rounded-xl bg-indigo-500/10 border border-indigo-500/20 text-xs space-y-1">
                  <div className="font-bold text-indigo-300 flex items-center space-x-1.5">
                    <Sparkles className="w-3.5 h-3.5 text-indigo-400" />
                    <span>Instructor Guidance:</span>
                  </div>
                  <p className="text-slate-300 text-[11px] leading-relaxed">{m.tip}</p>
                </div>

                <button
                  onClick={() => {
                    showToast(`Targeted review for "${m.sign}" sent to ${m.impactedStudents} affected students!`);
                  }}
                  className="w-full py-2 rounded-xl text-xs font-bold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition flex items-center justify-center space-x-1.5"
                >
                  <Send className="w-3.5 h-3.5 text-teal-400" />
                  <span>Assign Remedial Practice ({m.sign})</span>
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* TAB 3: ASSIGNMENTS */}
      {activeTab === 'assignments' && (
        <div className={`border rounded-3xl p-6 space-y-6 ${cardBg}`}>
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div>
              <h3 className={`text-base font-bold flex items-center space-x-2 ${textPrimary}`}>
                <BookOpen className="w-4 h-4 text-indigo-400" />
                <span>Active Assignments & Practice Modules</span>
              </h3>
              <p className={`text-xs mt-1 ${textSecondary}`}>
                Schedule targeted sign practices and track real-time completion rates.
              </p>
            </div>
            <button
              onClick={() => setShowAssignmentModal(true)}
              className="px-3.5 py-2 rounded-xl text-xs font-bold bg-indigo-600 hover:bg-indigo-500 text-white transition flex items-center space-x-1.5 self-start sm:self-auto"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>Create Assignment</span>
            </button>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {assignments.map(a => {
              const signsCount = a.targetSigns?.length || 5;
              const totalStud = a.totalStudents || a.totalAssigned || 25;
              const completedCount = a.completedCount || 0;
              const progressPct = Math.min(100, Math.round((completedCount / totalStud) * 100));
              return (
                <div key={a.id} className={`p-5 rounded-2xl border flex flex-col justify-between space-y-4 ${subCardBg}`}>
                  <div className="space-y-2">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center space-x-1.5">
                        <span className="text-[11px] font-semibold px-2 py-0.5 rounded bg-indigo-500/15 text-indigo-400 border border-indigo-500/20">
                          {a.targetLevel || 'All Levels'}
                        </span>
                        {a.creatorRole && (
                          <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 font-medium">
                            {a.creatorRole === 'Accessibility Trainer' ? 'Trainer' : 'Instructor'}
                          </span>
                        )}
                      </div>
                      <div className="flex items-center space-x-2">
                        <span className="text-[11px] text-slate-400 flex items-center space-x-1">
                          <Calendar className="w-3 h-3" />
                          <span>Due {a.dueDate}</span>
                        </span>
                        <button
                          onClick={() => handleOpenEditInstructorAssignment(a)}
                          className="p-1 rounded-lg hover:bg-slate-700/50 text-slate-400 hover:text-indigo-400 transition cursor-pointer"
                          title="Edit Assignment"
                        >
                          <Pencil className="w-3.5 h-3.5" />
                        </button>
                      </div>
                    </div>
                    <h4 className="font-bold text-sm text-slate-100">{a.title}</h4>
                    <p className="text-xs text-slate-400">
                      {signsCount} signs {a.targetSigns && a.targetSigns.length > 0 ? `(${a.targetSigns.join(', ')})` : ''}
                    </p>
                    {a.instructions && (
                      <p className="text-[11px] text-slate-500 line-clamp-2 italic">
                        "{a.instructions}"
                      </p>
                    )}
                  </div>

                  <div className="space-y-2 pt-2 border-t border-slate-800">
                    <div className="flex items-center justify-between text-xs">
                      <span className="text-slate-400">Student Progress</span>
                      <span className="font-mono font-bold text-teal-400">{completedCount}/{totalStud} ({progressPct}%)</span>
                    </div>
                    <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-teal-400 rounded-full transition-all duration-300" style={{ width: `${progressPct}%` }} />
                    </div>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* TAB 4: REVIEW & FEEDBACK QUEUE */}
      {activeTab === 'reviews' && (
        <div className={`border rounded-3xl p-6 space-y-6 ${cardBg}`}>
          <div>
            <h3 className={`text-base font-bold flex items-center space-x-2 ${textPrimary}`}>
              <MessageSquare className="w-4 h-4 text-amber-400" />
              <span>Assessment & Accuracy Review Queue</span>
            </h3>
            <p className={`text-xs mt-1 ${textSecondary}`}>
              Manual review flags from webcam detection sessions with low confidence or certificate attempts.
            </p>
          </div>

          <div className="space-y-3">
            {reviewQueue.map(item => {
              const isReviewed = reviewedItems.includes(item.id);
              return (
                <div 
                  key={item.id} 
                  className={`p-4 rounded-2xl border transition flex flex-col md:flex-row md:items-center justify-between gap-4 ${
                    isReviewed ? (isLight ? 'bg-slate-100 opacity-60' : 'bg-slate-950/40 opacity-60') : subCardBg
                  }`}
                >
                  <div className="space-y-1">
                    <div className="flex items-center space-x-2.5">
                      <span className="font-bold text-sm text-slate-100">{item.studentName}</span>
                      <span className="font-mono text-xs px-2 py-0.5 rounded bg-indigo-500/20 text-indigo-300 font-bold">
                        {item.sign}
                      </span>
                      <span className={`text-xs font-mono font-bold ${
                        item.attemptScore >= 80 ? 'text-emerald-400' : 'text-amber-400'
                      }`}>
                        {item.attemptScore}% Score
                      </span>
                    </div>
                    <p className={`text-xs ${textSecondary}`}>{item.flagReason}</p>
                    <div className={`text-[11px] ${textMuted}`}>{item.timestamp}</div>
                  </div>

                  <div className="flex items-center space-x-2 shrink-0">
                    {isReviewed ? (
                      <span className="text-xs text-emerald-400 font-semibold flex items-center space-x-1">
                        <Check className="w-4 h-4" />
                        <span>Completed</span>
                      </span>
                    ) : (
                      <>
                        <button
                          onClick={() => handleApproveReview(item.id, item.studentName)}
                          className="px-3 py-1.5 rounded-xl text-xs font-bold bg-emerald-600 hover:bg-emerald-500 text-white transition flex items-center space-x-1.5 shadow-sm"
                        >
                          <Check className="w-3.5 h-3.5" />
                          <span>Approve & Log</span>
                        </button>
                        <button
                          onClick={() => {
                            const student = students.find(s => s.name === item.studentName);
                            if (student) setSelectedStudentForMessage(student);
                          }}
                          className="px-3 py-1.5 rounded-xl text-xs font-bold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition flex items-center space-x-1"
                        >
                          <MessageSquare className="w-3.5 h-3.5 text-indigo-400" />
                          <span>Add Note</span>
                        </button>
                      </>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* FEEDBACK MODAL */}
      {selectedStudentForMessage && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className={`w-full max-w-lg rounded-3xl border p-6 space-y-5 shadow-2xl animate-in zoom-in-95 ${
            isLight ? 'bg-white border-slate-200' : 'bg-slate-900 border-slate-800'
          }`}>
            <div className="flex items-center justify-between border-b pb-3 border-slate-700">
              <div>
                <h3 className="font-bold text-base text-slate-100 flex items-center space-x-2">
                  <MessageSquare className="w-4 h-4 text-indigo-400" />
                  <span>Send Student Feedback</span>
                </h3>
                <p className={`text-xs mt-0.5 ${textSecondary}`}>
                  Recipient: <span className="font-bold text-slate-200">{selectedStudentForMessage.name}</span> ({selectedStudentForMessage.email})
                </p>
              </div>
              <button
                onClick={() => setSelectedStudentForMessage(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSendFeedback} className="space-y-4 text-xs">
              <div>
                <label className="block font-semibold text-slate-300 mb-1.5">
                  Target Focus Note / Recommendations:
                </label>
                <textarea
                  rows={4}
                  required
                  placeholder={`Hi ${selectedStudentForMessage.name}, great job on your recent practice! Make sure to keep your thumb folded flat when forming Sign B...`}
                  value={feedbackMessage}
                  onChange={(e) => setFeedbackMessage(e.target.value)}
                  className={`w-full p-3 rounded-xl border outline-none transition resize-none ${
                    isLight
                      ? 'bg-slate-50 border-slate-200 text-slate-900 focus:border-indigo-500'
                      : 'bg-slate-950 border-slate-800 text-slate-200 focus:border-indigo-500'
                  }`}
                />
              </div>

              <div className="flex items-center justify-end space-x-3 pt-2">
                <button
                  type="button"
                  onClick={() => setSelectedStudentForMessage(null)}
                  className="px-4 py-2 rounded-xl font-semibold text-slate-400 hover:text-slate-200"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-xl font-bold bg-indigo-600 hover:bg-indigo-500 text-white transition flex items-center space-x-2 shadow-lg shadow-indigo-600/20"
                >
                  <Send className="w-3.5 h-3.5" />
                  <span>Send to Student</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* CREATE ASSIGNMENT MODAL */}
      {showAssignmentModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className={`w-full max-w-md rounded-3xl border p-6 space-y-5 shadow-2xl animate-in zoom-in-95 ${
            isLight ? 'bg-white border-slate-200' : 'bg-slate-900 border-slate-800'
          }`}>
            <div className="flex items-center justify-between border-b pb-3 border-slate-700">
              <h3 className="font-bold text-base text-slate-100 flex items-center space-x-2">
                <BookOpen className="w-4 h-4 text-indigo-400" />
                <span>Create New ASL Assignment</span>
              </h3>
              <button
                onClick={() => setShowAssignmentModal(false)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleCreateAssignment} className="space-y-4 text-xs">
              <div>
                <label className="block font-semibold text-slate-300 mb-1">Assignment Title:</label>
                <input
                  type="text"
                  required
                  placeholder="e.g., ASL Alphabet Foundations Practice"
                  value={newAssignmentTitle}
                  onChange={(e) => setNewAssignmentTitle(e.target.value)}
                  className={`w-full p-2.5 rounded-xl border outline-none ${
                    isLight ? 'bg-slate-50 border-slate-200 text-slate-900' : 'bg-slate-950 border-slate-800 text-slate-200'
                  }`}
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-300 mb-1">Target Skill Level:</label>
                  <select
                    value={newAssignmentLevel}
                    onChange={(e) => setNewAssignmentLevel(e.target.value)}
                    className={`w-full p-2.5 rounded-xl border outline-none ${
                      isLight ? 'bg-slate-50 border-slate-200 text-slate-900' : 'bg-slate-950 border-slate-800 text-slate-200'
                    }`}
                  >
                    <option value="Beginner">Beginner</option>
                    <option value="Intermediate">Intermediate</option>
                    <option value="Advanced">Advanced</option>
                    <option value="All Levels">All Levels</option>
                  </select>
                </div>

                <div>
                  <label className="block font-semibold text-slate-300 mb-1">Due Date:</label>
                  <input
                    type="date"
                    required
                    value={newAssignmentDue}
                    onChange={(e) => setNewAssignmentDue(e.target.value)}
                    className={`w-full p-2.5 rounded-xl border outline-none ${
                      isLight ? 'bg-slate-50 border-slate-200 text-slate-900' : 'bg-slate-950 border-slate-800 text-slate-200'
                    }`}
                  />
                </div>
              </div>

              <div>
                <label className="block font-semibold text-slate-300 mb-1">Target Signs (comma-separated):</label>
                <input
                  type="text"
                  required
                  placeholder="e.g. A, B, C, D, E"
                  value={newAssignmentSigns}
                  onChange={(e) => setNewAssignmentSigns(e.target.value)}
                  className={`w-full p-2.5 rounded-xl border outline-none ${
                    isLight ? 'bg-slate-50 border-slate-200 text-slate-900' : 'bg-slate-950 border-slate-800 text-slate-200'
                  }`}
                />
              </div>

              <div>
                <label className="block font-semibold text-slate-300 mb-1">Instructions / Coaching Note:</label>
                <textarea
                  rows={2}
                  placeholder="e.g., Maintain stable palm orientation and hold each sign for 2 seconds."
                  value={newAssignmentInstructions}
                  onChange={(e) => setNewAssignmentInstructions(e.target.value)}
                  className={`w-full p-2.5 rounded-xl border outline-none resize-none ${
                    isLight ? 'bg-slate-50 border-slate-200 text-slate-900' : 'bg-slate-950 border-slate-800 text-slate-200'
                  }`}
                />
              </div>

              <div className="flex items-center justify-end space-x-3 pt-2">
                <button
                  type="button"
                  onClick={() => setShowAssignmentModal(false)}
                  className="px-4 py-2 rounded-xl font-semibold text-slate-400 hover:text-slate-200"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-5 py-2 rounded-xl font-bold bg-indigo-600 hover:bg-indigo-500 text-white transition flex items-center space-x-2 shadow-lg shadow-indigo-600/20"
                >
                  <Plus className="w-3.5 h-3.5" />
                  <span>Publish Assignment</span>
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* EDIT ASSIGNMENT MODAL */}
      {editingInstructorAssignment && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className={`w-full max-w-md rounded-3xl border p-6 space-y-5 shadow-2xl animate-in zoom-in-95 ${
            isLight ? 'bg-white border-slate-200' : 'bg-slate-900 border-slate-800'
          }`}>
            <div className="flex items-center justify-between border-b pb-3 border-slate-700">
              <h3 className="font-bold text-base text-slate-100 flex items-center space-x-2">
                <Pencil className="w-4 h-4 text-indigo-400" />
                <span>Edit ASL Assignment</span>
              </h3>
              <button
                onClick={() => setEditingInstructorAssignment(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-200"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <form onSubmit={handleSaveEditInstructorAssignment} className="space-y-4 text-xs">
              <div>
                <label className="block font-semibold text-slate-300 mb-1">Assignment Title:</label>
                <input
                  type="text"
                  required
                  placeholder="e.g., ASL Alphabet Foundations Practice"
                  value={editInstructorTitle}
                  onChange={(e) => setEditInstructorTitle(e.target.value)}
                  className={`w-full p-2.5 rounded-xl border outline-none ${
                    isLight ? 'bg-slate-50 border-slate-200 text-slate-900' : 'bg-slate-950 border-slate-800 text-slate-200'
                  }`}
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-semibold text-slate-300 mb-1">Target Skill Level:</label>
                  <select
                    value={editInstructorLevel}
                    onChange={(e) => setEditInstructorLevel(e.target.value)}
                    className={`w-full p-2.5 rounded-xl border outline-none ${
                      isLight ? 'bg-slate-50 border-slate-200 text-slate-900' : 'bg-slate-950 border-slate-800 text-slate-200'
                    }`}
                  >
                    <option value="Beginner">Beginner</option>
                    <option value="Intermediate">Intermediate</option>
                    <option value="Advanced">Advanced</option>
                    <option value="All Levels">All Levels</option>
                  </select>
                </div>

                <div>
                  <label className="block font-semibold text-slate-300 mb-1">Signs Count:</label>
                  <input
                    type="number"
                    min="1"
                    max="26"
                    value={editInstructorSignsCount}
                    onChange={(e) => setEditInstructorSignsCount(parseInt(e.target.value) || 5)}
                    className={`w-full p-2.5 rounded-xl border outline-none ${
                      isLight ? 'bg-slate-50 border-slate-200 text-slate-900' : 'bg-slate-950 border-slate-800 text-slate-200'
                    }`}
                  />
                </div>
              </div>

              <div>
                <label className="block font-semibold text-slate-300 mb-1">Due Date:</label>
                <input
                  type="text"
                  required
                  placeholder="e.g., Aug 25, 2026"
                  value={editInstructorDue}
                  onChange={(e) => setEditInstructorDue(e.target.value)}
                  className={`w-full p-2.5 rounded-xl border outline-none ${
                    isLight ? 'bg-slate-50 border-slate-200 text-slate-900' : 'bg-slate-950 border-slate-800 text-slate-200'
                  }`}
                />
              </div>

              <div className="flex items-center justify-between pt-2 border-t border-slate-800">
                <button
                  type="button"
                  onClick={() => handleDeleteInstructorAssignment(editingInstructorAssignment.id)}
                  className="px-3 py-2 rounded-xl font-semibold text-rose-400 hover:bg-rose-500/10 border border-rose-500/30 flex items-center space-x-1.5 transition"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                  <span>Delete</span>
                </button>

                <div className="flex items-center space-x-2">
                  <button
                    type="button"
                    onClick={() => setEditingInstructorAssignment(null)}
                    className="px-4 py-2 rounded-xl font-semibold text-slate-400 hover:text-slate-200"
                  >
                    Cancel
                  </button>
                  <button
                    type="submit"
                    className="px-5 py-2 rounded-xl font-bold bg-indigo-600 hover:bg-indigo-500 text-white transition flex items-center space-x-2 shadow-lg shadow-indigo-600/20"
                  >
                    <Check className="w-3.5 h-3.5" />
                    <span>Save Changes</span>
                  </button>
                </div>
              </div>
            </form>
          </div>
        </div>
      )}

    </div>
  );
};
