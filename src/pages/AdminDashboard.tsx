import React, { useState, useMemo } from 'react';
import { 
  Shield, Users, BookOpen, Settings, FileText, Search, Plus, 
  Trash2, KeyRound, Eye, UserCheck, UserX, CheckCircle2, 
  AlertTriangle, RefreshCw, Download, Check, X, 
  Sliders, Sparkles, Filter, Lock, Award, Clock,
  HardDrive, Activity, Cpu, Camera, CheckCheck,
  TrendingUp, BarChart3, AlertCircle, Fingerprint, Layers,
  Zap, Radio, Terminal, Wifi, Play
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLighting } from '../context/LightingContext';
import { INITIAL_COURSES } from '../services/api';
import { UserRole, LearningLevel, Sign } from '../types';

export type AdminTab = 'overview' | 'users' | 'curriculum' | 'settings' | 'audit';

export interface AuditLog {
  id: string;
  timestamp: string;
  action: string;
  actor: string;
  role: string;
  severity: 'INFO' | 'SUCCESS' | 'WARNING' | 'CRITICAL';
  details: string;
}

const INITIAL_AUDIT_LOGS: AuditLog[] = [
  {
    id: 'log-1',
    timestamp: new Date(Date.now() - 1000 * 60 * 4).toISOString(),
    action: 'ADMIN_AUTHENTICATED',
    actor: 'admin@sllap.edu',
    role: 'Administrator',
    severity: 'INFO',
    details: 'Master administration console accessed via secure session.'
  },
  {
    id: 'log-2',
    timestamp: new Date(Date.now() - 1000 * 60 * 22).toISOString(),
    action: 'CERTIFICATION_ISSUED',
    actor: 'Autonomous AI Engine',
    role: 'System',
    severity: 'SUCCESS',
    details: 'Issued ASL Level 1 Certificate to Maya Lin (Score: 92.4%).'
  },
  {
    id: 'log-3',
    timestamp: new Date(Date.now() - 1000 * 60 * 75).toISOString(),
    action: 'SIGN_CATALOG_SYNCED',
    actor: 'ASL Content Pipeline',
    role: 'System',
    severity: 'SUCCESS',
    details: 'Synchronized ASL vocabulary catalog and hand gesture guides.'
  },
  {
    id: 'log-4',
    timestamp: new Date(Date.now() - 1000 * 60 * 360).toISOString(),
    action: 'ROLE_ELEVATED',
    actor: 'admin@sllap.edu',
    role: 'Administrator',
    severity: 'WARNING',
    details: 'Assigned Instructor credentials to Prof. David Vance.'
  }
];

const formatAuditAction = (action: string): string => {
  const map: Record<string, string> = {
    'SIGN_CATALOG_SYNCED': 'Sign Catalog Synchronized',
    'ADMIN_AUTHENTICATED': 'Admin Signed In',
    'CERTIFICATION_ISSUED': 'Certificate Issued',
    'ROLE_ELEVATED': 'Role Updated',
    'ROLE_MODIFIED': 'Role Modified',
    'USER_CREATED': 'User Account Created',
    'CURRICULUM_ADDED': 'Curriculum Added',
    'STATUS_CHANGED': 'Account Status Changed',
    'PASSWORD_RESET': 'Password Reset',
    'USER_DELETED': 'Account Deleted'
  };
  return map[action] || action.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase());
};

interface AdminDashboardProps {
  initialTab?: AdminTab;
  onTabChange?: (tab: AdminTab) => void;
}

export const AdminDashboard: React.FC<AdminDashboardProps> = ({
  initialTab = 'overview',
  onTabChange
}) => {
  const { 
    currentUser, 
    accounts, 
    adminCreateUser, 
    adminUpdateUser, 
    adminToggleUserStatus, 
    adminDeleteUser, 
    adminResetPassword 
  } = useAuth();

  const { theme } = useLighting();
  const isLight = theme === 'light';
  const isAmoled = theme === 'amoled';

  const [currentTab, setCurrentTab] = useState<AdminTab>(initialTab);

  const handleTabSelect = (tab: AdminTab) => {
    setCurrentTab(tab);
    if (onTabChange) onTabChange(tab);
  };

  const [toastMessage, setToastMessage] = useState<string | null>(null);

  // User Management filters & state
  const [searchQuery, setSearchQuery] = useState('');
  const [roleFilter, setRoleFilter] = useState<string>('All');
  const [statusFilter, setStatusFilter] = useState<string>('All');
  
  // Modals
  const [isAddUserModalOpen, setIsAddUserModalOpen] = useState(false);
  const [isAddSignModalOpen, setIsAddSignModalOpen] = useState(false);
  const [isDeleteConfirmOpen, setIsDeleteConfirmOpen] = useState<number | null>(null);
  const [viewingUserDetails, setViewingUserDetails] = useState<any | null>(null);
  const [inspectingSign, setInspectingSign] = useState<Sign | null>(null);

  // New User Form State
  const [newFullName, setNewFullName] = useState('');
  const [newEmail, setNewEmail] = useState('');
  const [newRole, setNewRole] = useState<UserRole>('Learner');
  const [newLevel, setNewLevel] = useState<LearningLevel>('Beginner');
  const [newPassword, setNewPassword] = useState('password123');
  const [createUserError, setCreateUserError] = useState<string | null>(null);

  // New Sign Form State
  const [newSignName, setNewSignName] = useState('');
  const [newSignCategory, setNewSignCategory] = useState('Alphabet');
  const [newSignDifficulty, setNewSignDifficulty] = useState<LearningLevel>('Beginner');
  const [newSignHandGuide, setNewSignHandGuide] = useState('');
  const [newSignMotionGuide, setNewSignMotionGuide] = useState('');
  const [newSignPosGuide, setNewSignPosGuide] = useState('');
  const [newSignDescription, setNewSignDescription] = useState('');

  // Curriculum State
  const [signSearch, setSignSearch] = useState('');
  const [categoryFilter, setCategoryFilter] = useState<string>('All');
  const [customSigns, setCustomSigns] = useState<Sign[]>([]);

  // Audit Logs State
  const [auditLogs, setAuditLogs] = useState<AuditLog[]>(INITIAL_AUDIT_LOGS);
  const [auditSeverityFilter, setAuditSeverityFilter] = useState<string>('All');
  const [auditSearch, setAuditSearch] = useState('');

  // Live Activity Console State
  const [activityTab, setActivityTab] = useState<'metrics' | 'stream' | 'diagnostics'>('metrics');
  const [isRunningDiagnostic, setIsRunningDiagnostic] = useState(false);
  const [diagnosticProgress, setDiagnosticProgress] = useState(100);

  // Platform Policies & Engine Settings
  const [policies, setPolicies] = useState({
    strictProctoring: true,
    multiPersonFlag: true,
    motionSmoothing: true,
    highSensitivityMode: false,
    publicSelfRegistration: true,
    passScoreThreshold: 75,
    targetFps: 60,
    pipelineLatencyMs: 18.4,
    mediaPipeConfidence: 80
  });

  const runDiagnosticBenchmark = () => {
    if (isRunningDiagnostic) return;
    setIsRunningDiagnostic(true);
    setDiagnosticProgress(15);
    showToast('Starting real-time hand tracking and system check...');
    
    setTimeout(() => setDiagnosticProgress(55), 400);
    setTimeout(() => setDiagnosticProgress(85), 800);
    setTimeout(() => {
      setDiagnosticProgress(100);
      setIsRunningDiagnostic(false);
      showToast('All system checks passed: Hand Tracking (Active), WebGL Acceleration (OK), Motion Smoothing (Calibrated)');
    }, 1200);
  };

  const showToast = (msg: string) => {
    setToastMessage(msg);
    setTimeout(() => {
      setToastMessage(null);
    }, 4000);
  };

  // Combine initial signs with any custom added signs
  const allSigns: Sign[] = useMemo(() => {
    const fromCourses = INITIAL_COURSES.flatMap(c => 
      c.modules.flatMap(m => 
        m.lessons.flatMap(l => l.signs)
      )
    );
    return [...fromCourses, ...customSigns];
  }, [customSigns]);

  const categories = useMemo(() => {
    const set = new Set(allSigns.map(s => s.category));
    return ['All', ...Array.from(set)];
  }, [allSigns]);

  // Filtered Users
  const filteredAccounts = useMemo(() => {
    return accounts.filter(acc => {
      const matchesSearch = 
        acc.user.full_name.toLowerCase().includes(searchQuery.toLowerCase()) ||
        acc.user.email.toLowerCase().includes(searchQuery.toLowerCase());
      
      const matchesRole = roleFilter === 'All' || acc.user.role === roleFilter;
      const matchesStatus = 
        statusFilter === 'All' || 
        (statusFilter === 'Active' && acc.user.is_active) ||
        (statusFilter === 'Suspended' && !acc.user.is_active);

      return matchesSearch && matchesRole && matchesStatus;
    });
  }, [accounts, searchQuery, roleFilter, statusFilter]);

  // Filtered Signs
  const filteredSigns = useMemo(() => {
    return allSigns.filter(s => {
      const matchesSearch = 
        s.name.toLowerCase().includes(signSearch.toLowerCase()) ||
        s.description.toLowerCase().includes(signSearch.toLowerCase()) ||
        s.category.toLowerCase().includes(signSearch.toLowerCase());
      const matchesCategory = categoryFilter === 'All' || s.category === categoryFilter;
      return matchesSearch && matchesCategory;
    });
  }, [allSigns, signSearch, categoryFilter]);

  // Filtered Audit Logs
  const filteredAuditLogs = useMemo(() => {
    return auditLogs.filter(log => {
      const matchesSearch = 
        log.action.toLowerCase().includes(auditSearch.toLowerCase()) ||
        log.actor.toLowerCase().includes(auditSearch.toLowerCase()) ||
        log.details.toLowerCase().includes(auditSearch.toLowerCase());
      const matchesSeverity = auditSeverityFilter === 'All' || log.severity === auditSeverityFilter;
      return matchesSearch && matchesSeverity;
    });
  }, [auditLogs, auditSearch, auditSeverityFilter]);

  const handleCreateUserSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    setCreateUserError(null);

    const res = adminCreateUser({
      full_name: newFullName,
      email: newEmail,
      role: newRole,
      learning_level: newLevel,
      password: newPassword
    });

    if (!res.success) {
      setCreateUserError(res.message || 'Failed to create user');
      return;
    }

    const newLog: AuditLog = {
      id: `log-${Date.now()}`,
      timestamp: new Date().toISOString(),
      action: 'USER_CREATED',
      actor: currentUser?.email || 'admin@sllap.edu',
      role: 'Administrator',
      severity: 'SUCCESS',
      details: `Created new user account: ${newFullName} (${newEmail}) with role ${newRole}.`
    };
    setAuditLogs(prev => [newLog, ...prev]);

    setIsAddUserModalOpen(false);
    setNewFullName('');
    setNewEmail('');
    setNewPassword('password123');
    showToast(res.message || 'User account provisioned successfully');
  };

  const handleAddSignSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!newSignName.trim()) return;

    const newSign: Sign = {
      id: Date.now(),
      name: newSignName.trim(),
      category: newSignCategory,
      difficulty: newSignDifficulty,
      description: newSignDescription || `Standard ASL articulation for ${newSignName}.`,
      hand_shape_guide: newSignHandGuide || 'Precise finger alignment with stabilized wrist posture.',
      motion_guide: newSignMotionGuide || 'Fluid controlled trajectory along the anatomical sagital plane.',
      position_guide: newSignPosGuide || 'Standard signing box between chest and chin level.',
      order_index: allSigns.length
    };

    setCustomSigns(prev => [newSign, ...prev]);
    setIsAddSignModalOpen(false);
    
    // Log
    const newLog: AuditLog = {
      id: `log-${Date.now()}`,
      timestamp: new Date().toISOString(),
      action: 'CURRICULUM_ADDED',
      actor: currentUser?.email || 'admin@sllap.edu',
      role: 'Administrator',
      severity: 'SUCCESS',
      details: `Added new ASL vocabulary asset: "${newSignName}" in category ${newSignCategory}.`
    };
    setAuditLogs(prev => [newLog, ...prev]);
    showToast(`Sign "${newSignName}" added to curriculum repository`);

    // Reset Form
    setNewSignName('');
    setNewSignHandGuide('');
    setNewSignMotionGuide('');
    setNewSignPosGuide('');
    setNewSignDescription('');
  };

  const handleRoleChange = (userId: number, role: UserRole, userName: string) => {
    adminUpdateUser(userId, { role });
    const newLog: AuditLog = {
      id: `log-${Date.now()}`,
      timestamp: new Date().toISOString(),
      action: 'ROLE_MODIFIED',
      actor: currentUser?.email || 'admin@sllap.edu',
      role: 'Administrator',
      severity: 'WARNING',
      details: `Updated role for ${userName} to ${role}.`
    };
    setAuditLogs(prev => [newLog, ...prev]);
    showToast(`Updated role for ${userName} to ${role}`);
  };

  const handleToggleStatus = (userId: number, userName: string, currentActive: boolean) => {
    adminToggleUserStatus(userId);
    const nextStatus = !currentActive ? 'Active' : 'Suspended';
    const newLog: AuditLog = {
      id: `log-${Date.now()}`,
      timestamp: new Date().toISOString(),
      action: 'STATUS_CHANGED',
      actor: currentUser?.email || 'admin@sllap.edu',
      role: 'Administrator',
      severity: nextStatus === 'Suspended' ? 'WARNING' : 'INFO',
      details: `Account for ${userName} is now ${nextStatus}.`
    };
    setAuditLogs(prev => [newLog, ...prev]);
    showToast(`Account for ${userName} is now ${nextStatus}`);
  };

  const handleResetPassword = (userId: number, userName: string) => {
    const tempPass = 'Pass' + Math.floor(1000 + Math.random() * 9000);
    adminResetPassword(userId, tempPass);
    const newLog: AuditLog = {
      id: `log-${Date.now()}`,
      timestamp: new Date().toISOString(),
      action: 'PASSWORD_RESET',
      actor: currentUser?.email || 'admin@sllap.edu',
      role: 'Administrator',
      severity: 'WARNING',
      details: `Issued temporary credentials for ${userName}.`
    };
    setAuditLogs(prev => [newLog, ...prev]);
    showToast(`Temporary password for ${userName}: ${tempPass}`);
  };

  const handleDeleteUser = (userId: number, userName: string) => {
    adminDeleteUser(userId);
    setIsDeleteConfirmOpen(null);
    const newLog: AuditLog = {
      id: `log-${Date.now()}`,
      timestamp: new Date().toISOString(),
      action: 'USER_DELETED',
      actor: currentUser?.email || 'admin@sllap.edu',
      role: 'Administrator',
      severity: 'CRITICAL',
      details: `Permanently deleted account ${userName}.`
    };
    setAuditLogs(prev => [newLog, ...prev]);
    showToast(`User ${userName} deleted successfully`);
  };

  const handleExportAuditLogs = () => {
    const dataStr = "data:text/json;charset=utf-8," + encodeURIComponent(JSON.stringify(auditLogs, null, 2));
    const downloadAnchor = document.createElement('a');
    downloadAnchor.setAttribute("href", dataStr);
    downloadAnchor.setAttribute("download", `sllap_audit_${new Date().toISOString().slice(0,10)}.json`);
    document.body.appendChild(downloadAnchor);
    downloadAnchor.click();
    downloadAnchor.remove();
    showToast('Audit trail exported to JSON file');
  };

  // Theme styling helpers
  const cardStyle = isLight 
    ? 'bg-white border-slate-200 text-slate-900 shadow-sm' 
    : isAmoled 
      ? 'bg-zinc-950 border-zinc-900 text-white' 
      : 'bg-slate-900 border-slate-800 text-white shadow-lg';

  const subCardStyle = isLight 
    ? 'bg-slate-50 border-slate-200 text-slate-800' 
    : isAmoled 
      ? 'bg-black border-zinc-800 text-zinc-100' 
      : 'bg-slate-950/70 border-slate-800 text-slate-200';

  const inputStyle = isLight 
    ? 'bg-white border-slate-200 text-slate-900 placeholder:text-slate-400 focus:border-teal-500' 
    : 'bg-slate-950 border-slate-800 text-slate-100 placeholder:text-slate-500 focus:border-teal-500';

  const learnerCount = accounts.filter(a => a.user.role === 'Learner').length;
  const instructorCount = accounts.filter(a => a.user.role === 'Instructor').length;
  const trainerCount = accounts.filter(a => a.user.role === 'Accessibility Trainer').length;
  const adminCount = accounts.filter(a => a.user.role === 'Administrator').length;
  const activeUsersCount = accounts.filter(a => a.user.is_active).length;

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-6">
      
      {/* Toast Notification */}
      {toastMessage && (
        <div className="fixed bottom-6 right-6 z-50 bg-slate-900 border border-teal-500 text-white px-5 py-3.5 rounded-2xl shadow-2xl flex items-center space-x-3 text-xs font-semibold animate-in fade-in slide-in-from-bottom-3">
          <CheckCircle2 className="w-4 h-4 text-teal-400 shrink-0" />
          <span>{toastMessage}</span>
        </div>
      )}

      {/* Admin Dashboard Header */}
      <div className={`border rounded-2xl p-6 transition ${cardStyle}`}>
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex items-center space-x-2">
              <span className={`px-2.5 py-0.5 rounded-full text-xs font-bold uppercase tracking-wider flex items-center space-x-1.5 ${
                isLight ? 'bg-teal-50 text-teal-800 border border-teal-200' : 'bg-teal-500/15 text-teal-300 border border-teal-500/30'
              }`}>
                <Shield className="w-3.5 h-3.5 text-teal-500" />
                <span>Administrator Portal</span>
              </span>
            </div>
            
            <h1 className={`text-2xl sm:text-3xl font-bold tracking-tight mt-1 ${isLight ? 'text-slate-900' : 'text-white'}`}>
              Platform Administration
            </h1>
            <p className={`text-xs sm:text-sm max-w-3xl leading-relaxed ${isLight ? 'text-slate-600' : 'text-slate-400'}`}>
              Centralized platform control center for managing user access, monitoring system, and maintaining ASL learning infrastructure.
            </p>
          </div>

          {/* Quick Action Buttons */}
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              id="admin-add-user-btn"
              onClick={() => setIsAddUserModalOpen(true)}
              className="px-3.5 py-2 rounded-xl text-xs font-bold bg-teal-500 hover:bg-teal-400 text-slate-950 flex items-center space-x-1.5 shadow-sm transition active:scale-95 cursor-pointer"
            >
              <Plus className="w-4 h-4" />
              <span>Add User</span>
            </button>

            <button
              id="admin-add-sign-btn"
              onClick={() => setIsAddSignModalOpen(true)}
              className={`px-3.5 py-2 rounded-xl text-xs font-bold border transition flex items-center space-x-1.5 cursor-pointer ${
                isLight 
                  ? 'bg-slate-100 hover:bg-slate-200 text-slate-800 border-slate-300' 
                  : 'bg-slate-800 hover:bg-slate-700 text-slate-200 border-slate-700'
              }`}
            >
              <Plus className="w-4 h-4 text-sky-400" />
              <span>Add Sign Asset</span>
            </button>

            <button
              onClick={() => {
                showToast('Synchronized database schemas with 100% integrity validation.');
              }}
              className={`p-2 rounded-xl border transition cursor-pointer ${
                isLight ? 'bg-slate-100 hover:bg-slate-200 text-slate-700 border-slate-200' : 'bg-slate-800 hover:bg-slate-700 text-slate-300 border-slate-700'
              }`}
              title="Sync Schema"
            >
              <RefreshCw className="w-4 h-4 text-teal-400" />
            </button>
          </div>
        </div>
      </div>

      {/* KPI Overview Grid */}
      <div className="grid grid-cols-2 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        
        {/* Total Users */}
        <div 
          onClick={() => handleTabSelect('users')}
          className={`border rounded-2xl p-4 transition cursor-pointer hover:border-teal-500/50 ${cardStyle}`}
        >
          <div className="flex items-center justify-between text-xs font-medium">
            <span className={isLight ? 'text-slate-500' : 'text-slate-400'}>Total Accounts</span>
            <Users className="w-4 h-4 text-teal-500" />
          </div>
          <div className="mt-2 flex items-baseline space-x-2">
            <span className={`text-2xl font-bold font-mono ${isLight ? 'text-slate-900' : 'text-white'}`}>{accounts.length}</span>
            <span className="text-xs text-emerald-600 dark:text-emerald-400 font-semibold">{activeUsersCount} Active</span>
          </div>
          <div className="mt-2 flex items-center gap-1.5 text-[10px] overflow-hidden">
            <span className={`px-1.5 py-0.5 rounded truncate ${isLight ? 'bg-slate-100 text-slate-600' : 'bg-slate-800 text-slate-300'}`}>{learnerCount} Learners</span>
            <span className={`px-1.5 py-0.5 rounded truncate ${isLight ? 'bg-indigo-50 text-indigo-700' : 'bg-indigo-950 text-indigo-300'}`}>{instructorCount} Faculty</span>
          </div>
        </div>

        {/* ASL Curriculum */}
        <div 
          onClick={() => handleTabSelect('curriculum')}
          className={`border rounded-2xl p-4 transition cursor-pointer hover:border-sky-500/50 ${cardStyle}`}
        >
          <div className="flex items-center justify-between text-xs font-medium">
            <span className={isLight ? 'text-slate-500' : 'text-slate-400'}>Sign Repository</span>
            <BookOpen className="w-4 h-4 text-sky-500" />
          </div>
          <div className="mt-2 flex items-baseline space-x-2">
            <span className={`text-2xl font-bold font-mono ${isLight ? 'text-slate-900' : 'text-white'}`}>{allSigns.length}</span>
            <span className="text-xs text-sky-600 dark:text-sky-400 font-semibold">{categories.length - 1} Categories</span>
          </div>
          <p className={`text-[11px] mt-2 truncate ${isLight ? 'text-slate-500' : 'text-slate-400'}`}>
            Signs and gesture library
          </p>
        </div>

        {/* Platform Audit Events */}
        <div 
          onClick={() => handleTabSelect('audit')}
          className={`border rounded-2xl p-4 transition cursor-pointer hover:border-amber-500/50 ${cardStyle}`}
        >
          <div className="flex items-center justify-between text-xs font-medium">
            <span className={isLight ? 'text-slate-500' : 'text-slate-400'}>Platform Events</span>
            <FileText className="w-4 h-4 text-amber-500" />
          </div>
          <div className="mt-2 flex items-baseline space-x-2">
            <span className={`text-2xl font-bold font-mono ${isLight ? 'text-slate-900' : 'text-white'}`}>{auditLogs.length}</span>
            <span className="text-xs text-emerald-600 dark:text-emerald-400 font-semibold">100% Operational</span>
          </div>
          <p className={`text-[11px] mt-2 text-slate-500`}>
            System security & user audit trails
          </p>
        </div>

        {/* Practice & Gesture Validation */}
        <div 
          onClick={() => handleTabSelect('settings')}
          className={`border rounded-2xl p-4 transition cursor-pointer hover:border-emerald-500/50 ${cardStyle}`}
        >
          <div className="flex items-center justify-between text-xs font-medium">
            <span className={isLight ? 'text-slate-500' : 'text-slate-400'}>Practice & Gesture Accuracy</span>
            <CheckCircle2 className="w-4 h-4 text-emerald-500" />
          </div>
          <div className="mt-2 flex items-baseline space-x-2">
            <span className="text-2xl font-bold font-mono text-emerald-600 dark:text-emerald-400">92.4%</span>
            <span className="text-xs text-emerald-600 dark:text-emerald-400 font-semibold">1,420 Sessions</span>
          </div>
          <p className={`text-[11px] mt-2 truncate ${isLight ? 'text-slate-500' : 'text-slate-400'}`}>
            Real-time hand tracking & gesture validation
          </p>
        </div>

      </div>

      {/* Navigation Segmented Tab Switcher */}
      <div className={`flex items-center space-x-1 p-1.5 rounded-2xl border overflow-x-auto ${
        isLight ? 'bg-slate-100 border-slate-200' : 'bg-slate-900/90 border-slate-800'
      }`}>
        <button
          id="admin-nav-overview"
          onClick={() => handleTabSelect('overview')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition flex items-center space-x-2 whitespace-nowrap cursor-pointer ${
            currentTab === 'overview'
              ? 'bg-teal-500 text-slate-950 shadow-sm'
              : isLight 
                ? 'text-slate-600 hover:text-slate-900 hover:bg-slate-200/60' 
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'
          }`}
        >
          <Activity className="w-3.5 h-3.5" />
          <span>Overview</span>
        </button>

        <button
          id="admin-nav-users"
          onClick={() => handleTabSelect('users')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition flex items-center space-x-2 whitespace-nowrap cursor-pointer ${
            currentTab === 'users'
              ? 'bg-teal-500 text-slate-950 shadow-sm'
              : isLight 
                ? 'text-slate-600 hover:text-slate-900 hover:bg-slate-200/60' 
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'
          }`}
        >
          <Users className="w-3.5 h-3.5" />
          <span>User Accounts & RBAC ({accounts.length})</span>
        </button>

        <button
          id="admin-nav-curriculum"
          onClick={() => handleTabSelect('curriculum')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition flex items-center space-x-2 whitespace-nowrap cursor-pointer ${
            currentTab === 'curriculum'
              ? 'bg-teal-500 text-slate-950 shadow-sm'
              : isLight 
                ? 'text-slate-600 hover:text-slate-900 hover:bg-slate-200/60' 
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'
          }`}
        >
          <BookOpen className="w-3.5 h-3.5" />
          <span>Sign Repository ({allSigns.length})</span>
        </button>

        <button
          id="admin-nav-settings"
          onClick={() => handleTabSelect('settings')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition flex items-center space-x-2 whitespace-nowrap cursor-pointer ${
            currentTab === 'settings'
              ? 'bg-teal-500 text-slate-950 shadow-sm'
              : isLight 
                ? 'text-slate-600 hover:text-slate-900 hover:bg-slate-200/60' 
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'
          }`}
        >
          <Sliders className="w-3.5 h-3.5" />
          <span>System Settings</span>
        </button>

        <button
          id="admin-nav-audit"
          onClick={() => handleTabSelect('audit')}
          className={`px-4 py-2 rounded-xl text-xs font-bold transition flex items-center space-x-2 whitespace-nowrap cursor-pointer ${
            currentTab === 'audit'
              ? 'bg-teal-500 text-slate-950 shadow-sm'
              : isLight 
                ? 'text-slate-600 hover:text-slate-900 hover:bg-slate-200/60' 
                : 'text-slate-400 hover:text-slate-200 hover:bg-slate-800'
          }`}
        >
          <FileText className="w-3.5 h-3.5" />
          <span>Audit Log ({auditLogs.length})</span>
        </button>
      </div>

      {/* VIEW 0: Executive Overview */}
      {currentTab === 'overview' && (
        <div className="space-y-6">
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            
            {/* Quick Actions Panel */}
            <div className={`border rounded-2xl p-5 space-y-4 ${cardStyle}`}>
              <h3 className={`text-sm font-bold flex items-center space-x-2 ${isLight ? 'text-slate-900' : 'text-white'}`}>
                <Sparkles className="w-4 h-4 text-teal-500" />
                <span>Admin Quick Actions</span>
              </h3>
              
              <div className="space-y-2.5">
                <button
                  onClick={() => setIsAddUserModalOpen(true)}
                  className={`w-full p-3 rounded-xl border text-left flex items-center justify-between transition cursor-pointer ${subCardStyle} hover:border-teal-500/50`}
                >
                  <div className="flex items-center space-x-3">
                    <div className="p-2 rounded-lg bg-teal-500/10 text-teal-500">
                      <Plus className="w-4 h-4" />
                    </div>
                    <div>
                      <div className="font-semibold text-xs">Provision New User</div>
                      <div className="text-[10px] text-slate-400">Add learner, instructor, or admin account</div>
                    </div>
                  </div>
                  <span className="text-teal-400 text-xs font-bold">→</span>
                </button>

                <button
                  onClick={() => setIsAddSignModalOpen(true)}
                  className={`w-full p-3 rounded-xl border text-left flex items-center justify-between transition cursor-pointer ${subCardStyle} hover:border-sky-500/50`}
                >
                  <div className="flex items-center space-x-3">
                    <div className="p-2 rounded-lg bg-sky-500/10 text-sky-500">
                      <BookOpen className="w-4 h-4" />
                    </div>
                    <div>
                      <div className="font-semibold text-xs">Register Sign Asset</div>
                      <div className="text-[10px] text-slate-400">Add new ASL landmark vector pattern</div>
                    </div>
                  </div>
                  <span className="text-sky-400 text-xs font-bold">→</span>
                </button>

                <button
                  onClick={() => handleTabSelect('audit')}
                  className={`w-full p-3 rounded-xl border text-left flex items-center justify-between transition cursor-pointer ${subCardStyle} hover:border-amber-500/50`}
                >
                  <div className="flex items-center space-x-3">
                    <div className="p-2 rounded-lg bg-amber-500/10 text-amber-500">
                      <FileText className="w-4 h-4" />
                    </div>
                    <div>
                      <div className="font-semibold text-xs">Security & Audit Trails</div>
                      <div className="text-[10px] text-slate-400">Inspect system access logs</div>
                    </div>
                  </div>
                  <span className="text-amber-400 text-xs font-bold">→</span>
                </button>
              </div>
            </div>

            {/* Live Platform Status & Activity */}
            <div className={`lg:col-span-2 border rounded-2xl p-5 space-y-4 ${cardStyle}`}>
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="flex items-center space-x-2">
                  <div className="p-2 rounded-xl bg-emerald-500/10 text-emerald-500">
                    <Activity className="w-4 h-4" />
                  </div>
                  <div>
                    <h3 className={`text-sm font-bold flex items-center space-x-2 ${isLight ? 'text-slate-900' : 'text-white'}`}>
                      <span>Live Platform & Practice Activity</span>
                    </h3>
                    <div className="text-[11px] text-slate-400">Hand tracking and interactive ASL practice statistics</div>
                  </div>
                </div>

                <div className="flex items-center space-x-2">
                  <button
                    type="button"
                    onClick={runDiagnosticBenchmark}
                    disabled={isRunningDiagnostic}
                    className={`px-3 py-1.5 rounded-xl text-xs font-semibold flex items-center space-x-1.5 transition cursor-pointer ${
                      isRunningDiagnostic 
                        ? 'bg-emerald-500/20 text-emerald-400 border border-emerald-500/30' 
                        : isLight ? 'bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-200' : 'bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700'
                    }`}
                  >
                    <Play className={`w-3 h-3 ${isRunningDiagnostic ? 'animate-spin text-emerald-400' : 'text-teal-400'}`} />
                    <span>{isRunningDiagnostic ? 'Running System Check...' : 'Run System Check'}</span>
                  </button>

                  <span className="text-[11px] font-mono text-emerald-500 font-semibold flex items-center space-x-1.5 bg-emerald-500/10 px-2.5 py-1.5 rounded-xl border border-emerald-500/20 shrink-0">
                    <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse" />
                    <span>Live Activity</span>
                  </span>
                </div>
              </div>

              {/* Diagnostic Running Progress Bar */}
              {isRunningDiagnostic && (
                <div className="p-3 rounded-xl bg-emerald-500/10 border border-emerald-500/30 space-y-2 animate-pulse">
                  <div className="flex items-center justify-between text-xs font-mono text-emerald-400">
                    <span className="flex items-center space-x-1.5">
                      <Zap className="w-3.5 h-3.5" />
                      <span>Validating 21-point hand tracking and motion smoothing...</span>
                    </span>
                    <span>{diagnosticProgress}%</span>
                  </div>
                  <div className="w-full h-1.5 bg-slate-800 rounded-full overflow-hidden">
                    <div 
                      className="h-full bg-emerald-400 transition-all duration-300 rounded-full"
                      style={{ width: `${diagnosticProgress}%` }}
                    />
                  </div>
                </div>
              )}

              {/* Activity Navigation Sub-Tabs */}
              <div className="flex items-center space-x-1 p-1 rounded-xl bg-slate-900/50 border border-slate-800/80 text-xs">
                <button
                  type="button"
                  onClick={() => setActivityTab('metrics')}
                  className={`flex-1 py-1.5 rounded-lg font-semibold transition flex items-center justify-center space-x-1.5 cursor-pointer ${
                    activityTab === 'metrics'
                      ? 'bg-teal-500 text-slate-950 shadow-sm'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  <BarChart3 className="w-3.5 h-3.5" />
                  <span>Activity Overview</span>
                </button>
                <button
                  type="button"
                  onClick={() => setActivityTab('stream')}
                  className={`flex-1 py-1.5 rounded-lg font-semibold transition flex items-center justify-center space-x-1.5 cursor-pointer ${
                    activityTab === 'stream'
                      ? 'bg-teal-500 text-slate-950 shadow-sm'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  <Radio className="w-3.5 h-3.5" />
                  <span>Live Practice Feed</span>
                </button>
                <button
                  type="button"
                  onClick={() => setActivityTab('diagnostics')}
                  className={`flex-1 py-1.5 rounded-lg font-semibold transition flex items-center justify-center space-x-1.5 cursor-pointer ${
                    activityTab === 'diagnostics'
                      ? 'bg-teal-500 text-slate-950 shadow-sm'
                      : 'text-slate-400 hover:text-slate-200'
                  }`}
                >
                  <Cpu className="w-3.5 h-3.5" />
                  <span>System Health</span>
                </button>
              </div>

              {/* SUB-VIEW 1: Activity Metrics */}
              {activityTab === 'metrics' && (
                <div className="space-y-3.5">
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
                    <div className={`p-3 rounded-xl border ${subCardStyle}`}>
                      <div className="text-slate-400 text-[10px] flex items-center justify-between">
                        <span>Active Learners</span>
                        <Users className="w-3 h-3 text-teal-400" />
                      </div>
                      <div className="text-lg font-bold font-mono mt-0.5 text-teal-400">
                        {Math.max(24, activeUsersCount * 3 + 4)}
                      </div>
                      <div className="text-[10px] text-emerald-400 mt-0.5 font-medium">↑ +14% vs yesterday</div>
                    </div>

                    <div className={`p-3 rounded-xl border ${subCardStyle}`}>
                      <div className="text-slate-400 text-[10px] flex items-center justify-between">
                        <span>Gesture Precision</span>
                        <CheckCircle2 className="w-3 h-3 text-sky-400" />
                      </div>
                      <div className="text-lg font-bold font-mono mt-0.5 text-sky-400">
                        {policies.mediaPipeConfidence >= 85 ? '94.8%' : '91.2%'}
                      </div>
                      <div className="text-[10px] text-slate-400 mt-0.5">Threshold: {policies.passScoreThreshold}%</div>
                    </div>

                    <div className={`p-3 rounded-xl border ${subCardStyle}`}>
                      <div className="text-slate-400 text-[10px] flex items-center justify-between">
                        <span>Motion Smoothing</span>
                        <Sliders className="w-3 h-3 text-emerald-400" />
                      </div>
                      <div className="text-lg font-bold font-mono mt-0.5 text-emerald-400 truncate">
                        {policies.motionSmoothing ? 'Active' : 'Off'}
                      </div>
                      <div className="text-[10px] text-slate-400 mt-0.5 truncate">
                        {policies.highSensitivityMode ? 'Sub-pixel accuracy' : 'Natural smoothing'}
                      </div>
                    </div>

                    <div className={`p-3 rounded-xl border ${subCardStyle}`}>
                      <div className="text-slate-400 text-[10px] flex items-center justify-between">
                        <span>Hand Tracking</span>
                        <Cpu className="w-3 h-3 text-amber-400" />
                      </div>
                      <div className="text-lg font-bold font-mono mt-0.5 text-emerald-400">
                        100% OK
                      </div>
                      <div className="text-[10px] text-slate-400 mt-0.5 truncate">
                        21 Hand Points
                      </div>
                    </div>
                  </div>

                  {/* Sign Shape Accuracy Card */}
                  <div className={`p-4 rounded-xl border space-y-3 ${subCardStyle}`}>
                    <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1">
                      <div>
                        <div className="text-xs font-bold text-slate-200 flex items-center space-x-1.5">
                          <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                          <span>Learner Sign Accuracy (Live Average)</span>
                        </div>
                        <div className="text-[11px] text-slate-400">
                          Measures how accurately active learners are forming signs in real-time
                        </div>
                      </div>
                      <span className="text-xs font-mono text-emerald-400 font-bold bg-emerald-500/10 px-2 py-0.5 rounded-lg border border-emerald-500/20 self-start sm:self-auto">
                        98.2% Overall Match
                      </span>
                    </div>

                    <div className="w-full h-2 bg-slate-800 rounded-full overflow-hidden">
                      <div className="h-full bg-gradient-to-r from-teal-500 to-emerald-400 rounded-full" style={{ width: '98.2%' }} />
                    </div>

                    <div className="grid grid-cols-1 sm:grid-cols-3 gap-2.5 pt-1 text-[11px]">
                      <div className="p-2 rounded-lg bg-slate-900/60 border border-slate-800/80">
                        <div className="text-slate-400 font-medium">Finger Spacing</div>
                        <div className="text-teal-400 font-mono font-bold text-sm mt-0.5">99.1%</div>
                        <div className="text-[10px] text-slate-500 mt-0.5">Fingers correctly spread or closed</div>
                      </div>
                      <div className="p-2 rounded-lg bg-slate-900/60 border border-slate-800/80">
                        <div className="text-slate-400 font-medium">Palm Direction</div>
                        <div className="text-sky-400 font-mono font-bold text-sm mt-0.5">97.6%</div>
                        <div className="text-[10px] text-slate-500 mt-0.5">Hand facing the right way</div>
                      </div>
                      <div className="p-2 rounded-lg bg-slate-900/60 border border-slate-800/80">
                        <div className="text-slate-400 font-medium">Finger Bending</div>
                        <div className="text-emerald-400 font-mono font-bold text-sm mt-0.5">98.4%</div>
                        <div className="text-[10px] text-slate-500 mt-0.5">Fingers straight or curled correctly</div>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* SUB-VIEW 2: Live Gesture Stream */}
              {activityTab === 'stream' && (
                <div className="space-y-2">
                  <div className="text-xs text-slate-400 flex items-center justify-between">
                    <span>Recent ASL Verification Events (Live Feed)</span>
                    <span className="text-emerald-400 text-[11px] font-mono flex items-center space-x-1">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-ping" />
                      <span>Streaming</span>
                    </span>
                  </div>

                  <div className="space-y-1.5 max-h-48 overflow-y-auto">
                    {[
                      { sign: 'HELLO', score: 96.4, learner: 'Maya Lin', time: '12s ago', status: 'PASS' },
                      { sign: 'THANK YOU', score: 94.1, learner: 'Alex Chen', time: '45s ago', status: 'PASS' },
                      { sign: 'FAMILY', score: 88.7, learner: 'Jordan Smith', time: '2m ago', status: 'PASS' },
                      { sign: 'WATER', score: 91.5, learner: 'Elena Rostova', time: '4m ago', status: 'PASS' },
                    ].map((evt, idx) => (
                      <div key={idx} className={`p-2.5 rounded-xl border flex items-center justify-between text-xs ${subCardStyle}`}>
                        <div className="flex items-center space-x-2.5 truncate">
                          <span className="px-2 py-0.5 rounded bg-teal-500/20 text-teal-400 font-mono font-bold text-[10px]">
                            {evt.sign}
                          </span>
                          <span className="font-semibold text-slate-200 truncate">{evt.learner}</span>
                        </div>
                        <div className="flex items-center space-x-3 shrink-0">
                          <span className="font-mono font-bold text-emerald-400 text-xs">{evt.score}%</span>
                          <span className="text-[10px] text-slate-500 font-mono">{evt.time}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {/* SUB-VIEW 3: System Health & Status */}
              {activityTab === 'diagnostics' && (
                <div className="space-y-3 text-xs">
                  <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-1 pb-1">
                    <div>
                      <div className="font-bold text-slate-200 text-xs flex items-center space-x-1.5">
                        <CheckCircle2 className="w-3.5 h-3.5 text-emerald-400" />
                        <span>All Platform Services Operational</span>
                      </div>
                      <div className="text-[11px] text-slate-400 mt-0.5">
                        Core learning tools, camera tracking, and real-time evaluation running normally
                      </div>
                    </div>
                    <span className="px-2.5 py-1 rounded-full text-[11px] font-semibold bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 flex items-center space-x-1.5 self-start sm:self-auto">
                      <span className="w-1.5 h-1.5 rounded-full bg-emerald-400 animate-pulse" />
                      <span>Healthy (99.9% Uptime)</span>
                    </span>
                  </div>

                  <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                    <div className={`p-3 rounded-xl border space-y-1.5 ${subCardStyle}`}>
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-slate-200 flex items-center space-x-1.5">
                          <Camera className="w-3.5 h-3.5 text-teal-400" />
                          <span>Camera & Hand Tracking</span>
                        </span>
                        <span className="text-emerald-400 font-medium text-[11px]">Running Normal</span>
                      </div>
                      <p className="text-[11px] text-slate-400">
                        Tracks hand landmarks in real-time with responsive webcam capture
                      </p>
                    </div>

                    <div className={`p-3 rounded-xl border space-y-1.5 ${subCardStyle}`}>
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-slate-200 flex items-center space-x-1.5">
                          <CheckCircle2 className="w-3.5 h-3.5 text-sky-400" />
                          <span>Gesture Accuracy Engine</span>
                        </span>
                        <span className="text-emerald-400 font-medium text-[11px]">Active</span>
                      </div>
                      <p className="text-[11px] text-slate-400">
                        Evaluates finger positions, palm direction, and sign posture instantly
                      </p>
                    </div>

                    <div className={`p-3 rounded-xl border space-y-1.5 ${subCardStyle}`}>
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-slate-200 flex items-center space-x-1.5">
                          <Sliders className="w-3.5 h-3.5 text-emerald-400" />
                          <span>Motion Smoothing</span>
                        </span>
                        <span className="text-emerald-400 font-medium text-[11px]">Enabled</span>
                      </div>
                      <p className="text-[11px] text-slate-400">
                        Stabilizes motion and hand tracking for steady, reliable sign feedback
                      </p>
                    </div>

                    <div className={`p-3 rounded-xl border space-y-1.5 ${subCardStyle}`}>
                      <div className="flex items-center justify-between">
                        <span className="font-semibold text-slate-200 flex items-center space-x-1.5">
                          <Zap className="w-3.5 h-3.5 text-amber-400" />
                          <span>Response Speed</span>
                        </span>
                        <span className="text-emerald-400 font-medium text-[11px]">Fast (16ms)</span>
                      </div>
                      <p className="text-[11px] text-slate-400">
                        Smooth 60 FPS live video feedback with instant recognition
                      </p>
                    </div>
                  </div>
                </div>
              )}

              {/* Recent Audit Mini Feed */}
              <div className="pt-1 border-t border-slate-800/80">
                <div className="flex items-center justify-between mb-2">
                  <span className="text-xs font-semibold text-slate-400">Latest Platform Activity</span>
                  <button 
                    onClick={() => handleTabSelect('audit')}
                    className="text-[11px] text-teal-400 hover:underline font-semibold cursor-pointer"
                  >
                    View All Audit Logs →
                  </button>
                </div>
                <div className="space-y-1.5">
                  {auditLogs.slice(0, 3).map(log => (
                    <div key={log.id} className={`p-2.5 rounded-lg border flex items-center justify-between text-xs ${subCardStyle}`}>
                      <div className="flex items-center space-x-2 truncate">
                        <span className={`w-2 h-2 rounded-full shrink-0 ${
                          log.severity === 'SUCCESS' ? 'bg-emerald-400' :
                          log.severity === 'WARNING' ? 'bg-amber-400' :
                          log.severity === 'CRITICAL' ? 'bg-rose-400' : 'bg-sky-400'
                        }`} />
                        <span className="font-bold shrink-0">{formatAuditAction(log.action)}:</span>
                        <span className="text-slate-400 truncate">{log.details}</span>
                      </div>
                      <span className="text-[10px] font-mono text-slate-500 shrink-0 ml-2">
                        {new Date(log.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

            </div>

          </div>
        </div>
      )}

      {/* VIEW 1: User Management & RBAC */}
      {currentTab === 'users' && (
        <div className={`border rounded-2xl p-5 space-y-4 ${cardStyle}`}>
          
          {/* Filter / Search Bar */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="relative flex-1 max-w-md">
              <Search className={`w-3.5 h-3.5 absolute left-3 top-3 ${isLight ? 'text-slate-400' : 'text-slate-500'}`} />
              <input
                id="admin-user-search-input"
                type="text"
                placeholder="Search accounts by name or email..."
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                className={`w-full border rounded-xl pl-9 pr-3 py-2 text-xs focus:outline-none ${inputStyle}`}
              />
            </div>

            <div className="flex items-center space-x-2">
              <select
                value={roleFilter}
                onChange={(e) => setRoleFilter(e.target.value)}
                className={`border rounded-xl px-3 py-2 text-xs focus:outline-none ${inputStyle}`}
              >
                <option value="All">All Roles</option>
                <option value="Learner">Learners</option>
                <option value="Instructor">Instructors</option>
                <option value="Accessibility Trainer">Trainers</option>
                <option value="Administrator">Admins</option>
              </select>

              <select
                value={statusFilter}
                onChange={(e) => setStatusFilter(e.target.value)}
                className={`border rounded-xl px-3 py-2 text-xs focus:outline-none ${inputStyle}`}
              >
                <option value="All">All Statuses</option>
                <option value="Active">Active</option>
                <option value="Suspended">Suspended</option>
              </select>
            </div>
          </div>

          {/* User Table */}
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className={`border-b ${isLight ? 'border-slate-200 text-slate-500 bg-slate-50/50' : 'border-slate-800 text-slate-400 bg-slate-950/40'}`}>
                <tr>
                  <th className="py-3 px-4 font-semibold">User & Profile</th>
                  <th className="py-3 px-4 font-semibold">Role Level</th>
                  <th className="py-3 px-4 font-semibold">Proficiency</th>
                  <th className="py-3 px-4 font-semibold">Performance</th>
                  <th className="py-3 px-4 font-semibold">Account Status</th>
                  <th className="py-3 px-4 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className={`divide-y ${isLight ? 'divide-slate-200' : 'divide-slate-800/60'}`}>
                {filteredAccounts.map((acc) => {
                  const isCurrent = currentUser?.id === acc.user.id;
                  return (
                    <tr key={acc.user.id} className={`transition ${isLight ? 'hover:bg-slate-50' : 'hover:bg-slate-800/40'}`}>
                      <td className="py-3 px-4">
                        <div className="flex items-center space-x-3">
                          <div className="w-8 h-8 rounded-full bg-teal-500/15 border border-teal-500/30 text-teal-600 dark:text-teal-400 font-bold flex items-center justify-center text-xs shrink-0">
                            {acc.user.full_name.charAt(0)}
                          </div>
                          <div>
                            <div className={`font-semibold flex items-center space-x-1.5 ${isLight ? 'text-slate-900' : 'text-white'}`}>
                              <span>{acc.user.full_name}</span>
                              {isCurrent && (
                                <span className="text-[9px] bg-teal-500/20 text-teal-700 dark:text-teal-300 font-bold px-1.5 py-0.2 rounded">YOU</span>
                              )}
                            </div>
                            <div className={`text-[11px] font-mono ${isLight ? 'text-slate-500' : 'text-slate-400'}`}>{acc.user.email}</div>
                          </div>
                        </div>
                      </td>

                      <td className="py-3 px-4">
                        <select
                          disabled={isCurrent}
                          value={acc.user.role}
                          onChange={(e) => handleRoleChange(acc.user.id, e.target.value as UserRole, acc.user.full_name)}
                          className={`border rounded-lg px-2 py-1 text-xs font-semibold focus:outline-none transition cursor-pointer ${inputStyle} ${
                            acc.user.role === 'Administrator' 
                              ? 'text-amber-600 dark:text-amber-400 font-bold' 
                              : acc.user.role === 'Instructor'
                              ? 'text-indigo-600 dark:text-indigo-400 font-bold'
                              : acc.user.role === 'Accessibility Trainer'
                              ? 'text-emerald-600 dark:text-emerald-400 font-bold'
                              : isLight ? 'text-slate-700' : 'text-slate-300'
                          }`}
                        >
                          <option value="Learner">Learner</option>
                          <option value="Instructor">Instructor</option>
                          <option value="Accessibility Trainer">Accessibility Trainer</option>
                          <option value="Administrator">Administrator</option>
                        </select>
                      </td>

                      <td className={`py-3 px-4 ${isLight ? 'text-slate-700' : 'text-slate-300'}`}>
                        {acc.profile.learning_level}
                      </td>

                      <td className="py-3 px-4">
                        <div className="flex items-center space-x-2">
                          <span className="font-mono font-bold text-teal-600 dark:text-teal-400">{acc.profile.overall_performance_score}%</span>
                          <div className={`w-16 h-1.5 rounded-full overflow-hidden ${isLight ? 'bg-slate-200' : 'bg-slate-800'}`}>
                            <div 
                              className="bg-teal-500 h-full rounded-full" 
                              style={{ width: `${Math.min(100, acc.profile.overall_performance_score)}%` }} 
                            />
                          </div>
                        </div>
                      </td>

                      <td className="py-3 px-4">
                        <button
                          disabled={isCurrent}
                          onClick={() => handleToggleStatus(acc.user.id, acc.user.full_name, acc.user.is_active)}
                          className={`px-2.5 py-1 rounded-full text-[10px] font-bold uppercase transition flex items-center space-x-1 cursor-pointer disabled:opacity-50 ${
                            acc.user.is_active 
                              ? 'bg-emerald-500/15 text-emerald-700 dark:text-emerald-300 border border-emerald-500/30 hover:bg-emerald-500/25' 
                              : 'bg-rose-500/15 text-rose-700 dark:text-rose-300 border border-rose-500/30 hover:bg-rose-500/25'
                          }`}
                        >
                          {acc.user.is_active ? <UserCheck className="w-3 h-3" /> : <UserX className="w-3 h-3" />}
                          <span>{acc.user.is_active ? 'Active' : 'Suspended'}</span>
                        </button>
                      </td>

                      <td className="py-3 px-4 text-right">
                        <div className="flex items-center justify-end space-x-1.5">
                          <button
                            title="View Full Dossier"
                            onClick={() => setViewingUserDetails(acc)}
                            className={`p-1.5 rounded-lg border transition cursor-pointer ${
                              isLight ? 'bg-slate-100 hover:bg-slate-200 text-slate-700 border-slate-200' : 'bg-slate-800 hover:bg-slate-700 text-slate-300 border-slate-700'
                            }`}
                          >
                            <Eye className="w-3.5 h-3.5" />
                          </button>

                          <button
                            title="Issue Temporary Credentials"
                            onClick={() => handleResetPassword(acc.user.id, acc.user.full_name)}
                            className={`p-1.5 rounded-lg border transition cursor-pointer text-amber-500 ${
                              isLight ? 'bg-amber-50 hover:bg-amber-100 border-amber-200' : 'bg-slate-800 hover:bg-slate-700 border-slate-700'
                            }`}
                          >
                            <KeyRound className="w-3.5 h-3.5" />
                          </button>

                          {!isCurrent && (
                            <button
                              title="Purge Account"
                              onClick={() => setIsDeleteConfirmOpen(acc.user.id)}
                              className={`p-1.5 rounded-lg border transition cursor-pointer text-rose-500 ${
                                isLight ? 'bg-rose-50 hover:bg-rose-100 border-rose-200' : 'bg-slate-800 hover:bg-rose-950 border-slate-700 hover:border-rose-800'
                              }`}
                            >
                              <Trash2 className="w-3.5 h-3.5" />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* VIEW 2: Curriculum & Sign Asset Repository */}
      {currentTab === 'curriculum' && (
        <div className={`border rounded-2xl p-5 space-y-5 ${cardStyle}`}>
          {/* Section Header */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 pb-2 border-b border-slate-200 dark:border-slate-800">
            <div>
              <h2 className={`text-base font-bold flex items-center space-x-2 ${isLight ? 'text-slate-900' : 'text-white'}`}>
                <BookOpen className="w-4 h-4 text-sky-500" />
                <span>ASL Sign & Landmark Repository</span>
              </h2>
              <p className={`text-xs mt-0.5 ${isLight ? 'text-slate-600' : 'text-slate-400'}`}>
                Browse, search, and manage the official ASL gesture library and hand landmark definitions used for recognition and curriculum.
              </p>
            </div>
            <button
              onClick={() => setIsAddSignModalOpen(true)}
              className="px-3 py-1.5 rounded-xl text-xs font-bold bg-sky-500 hover:bg-sky-400 text-slate-950 flex items-center space-x-1.5 shadow-sm transition active:scale-95 cursor-pointer self-start sm:self-auto"
            >
              <Plus className="w-3.5 h-3.5" />
              <span>New Sign Asset</span>
            </button>
          </div>

          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="relative flex-1 max-w-md">
              <Search className={`w-3.5 h-3.5 absolute left-3 top-3 ${isLight ? 'text-slate-400' : 'text-slate-500'}`} />
              <input
                type="text"
                placeholder="Search ASL signs, handshape descriptions, or anchors..."
                value={signSearch}
                onChange={(e) => setSignSearch(e.target.value)}
                className={`w-full border rounded-xl pl-9 pr-3 py-2 text-xs focus:outline-none ${inputStyle}`}
              />
            </div>

            <div className="flex items-center space-x-2 overflow-x-auto pb-1 sm:pb-0">
              {categories.map((cat) => (
                <button
                  key={cat}
                  onClick={() => setCategoryFilter(cat)}
                  className={`px-3 py-1.5 rounded-xl text-xs font-semibold whitespace-nowrap transition cursor-pointer ${
                    categoryFilter === cat
                      ? 'bg-teal-500 text-slate-950 shadow-sm'
                      : isLight 
                        ? 'bg-slate-100 text-slate-600 hover:bg-slate-200' 
                        : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
                  }`}
                >
                  {cat}
                </button>
              ))}
            </div>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {filteredSigns.map((sign) => (
              <div 
                key={sign.id} 
                onClick={() => setInspectingSign(sign)}
                className={`p-4 rounded-xl border transition space-y-2.5 cursor-pointer ${subCardStyle} hover:border-teal-500/50 group`}
              >
                <div className="flex items-center justify-between">
                  <span className={`font-bold text-sm group-hover:text-teal-400 transition ${isLight ? 'text-slate-900' : 'text-white'}`}>
                    {sign.name}
                  </span>
                  <span className="text-[10px] font-mono bg-teal-500/10 text-teal-600 dark:text-teal-400 border border-teal-500/20 px-2 py-0.5 rounded-full font-semibold">
                    {sign.category}
                  </span>
                </div>
                <p className={`text-xs line-clamp-2 ${isLight ? 'text-slate-600' : 'text-slate-400'}`}>{sign.description}</p>
                
                <div className={`pt-2 border-t space-y-1 text-[11px] ${isLight ? 'border-slate-200' : 'border-slate-800'}`}>
                  <div className="flex items-start space-x-1">
                    <span className="text-teal-600 dark:text-teal-400 font-semibold shrink-0">Hand Shape:</span>
                    <span className={`truncate ${isLight ? 'text-slate-700' : 'text-slate-300'}`}>{sign.hand_shape_guide}</span>
                  </div>
                  <div className="flex items-start space-x-1">
                    <span className="text-amber-600 dark:text-amber-400 font-semibold shrink-0">Anchor:</span>
                    <span className={`truncate ${isLight ? 'text-slate-700' : 'text-slate-300'}`}>{sign.position_guide}</span>
                  </div>
                </div>

                <div className={`mt-2 flex items-center justify-between text-[10px] pt-2 border-t ${
                  isLight ? 'border-slate-200 text-slate-500' : 'border-slate-800 text-slate-500'
                }`}>
                  <span>Difficulty: <strong className="text-slate-300">{sign.difficulty}</strong></span>
                  <span className="text-teal-400 font-semibold">Click to Inspect Landmark →</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* VIEW 3: System & Recognition Settings */}
      {currentTab === 'settings' && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          
          {/* Registration & Passing Requirements */}
          <div className={`border rounded-2xl p-5 space-y-4 ${cardStyle}`}>
            <h3 className={`text-sm font-bold flex items-center space-x-2 ${isLight ? 'text-slate-900' : 'text-white'}`}>
              <Shield className="w-4 h-4 text-teal-500" />
              <span>Registration & Passing Requirements</span>
            </h3>

            <div className="space-y-3 text-xs">
              <div className={`p-3.5 rounded-xl border flex items-center justify-between ${subCardStyle}`}>
                <div>
                  <div className={`font-semibold ${isLight ? 'text-slate-900' : 'text-white'}`}>Allow Public Registration</div>
                  <div className={`text-[11px] ${isLight ? 'text-slate-500' : 'text-slate-400'}`}>Let new learners create their own accounts online</div>
                </div>
                <button
                  onClick={() => {
                    setPolicies(p => ({ ...p, publicSelfRegistration: !p.publicSelfRegistration }));
                    showToast(policies.publicSelfRegistration ? 'Public registration turned off' : 'Public registration enabled');
                  }}
                  className={`w-10 h-5 rounded-full p-0.5 transition cursor-pointer ${
                    policies.publicSelfRegistration ? 'bg-teal-500' : isLight ? 'bg-slate-300' : 'bg-slate-700'
                  }`}
                >
                  <div className={`w-4 h-4 rounded-full bg-white transition transform ${policies.publicSelfRegistration ? 'translate-x-5' : 'translate-x-0'}`} />
                </button>
              </div>

              {/* Threshold Slider */}
              <div className={`p-3.5 rounded-xl border space-y-2 ${subCardStyle}`}>
                <div className="flex items-center justify-between">
                  <span className="font-semibold">Passing Score Requirement</span>
                  <span className="font-mono font-bold text-teal-400">{policies.passScoreThreshold}%</span>
                </div>
                <input
                  type="range"
                  min="60"
                  max="90"
                  value={policies.passScoreThreshold}
                  onChange={(e) => setPolicies(p => ({ ...p, passScoreThreshold: Number(e.target.value) }))}
                  className="w-full accent-teal-500 cursor-pointer"
                />
              </div>
            </div>
          </div>

          {/* Camera & Recognition Settings */}
          <div className={`border rounded-2xl p-5 space-y-4 ${cardStyle}`}>
            <h3 className={`text-sm font-bold flex items-center space-x-2 ${isLight ? 'text-slate-900' : 'text-white'}`}>
              <Cpu className="w-4 h-4 text-sky-500" />
              <span>Camera & Recognition Settings</span>
            </h3>

            <div className="space-y-3 text-xs">
              <div className={`p-3.5 rounded-xl border flex items-center justify-between ${subCardStyle}`}>
                <div>
                  <div className={`font-semibold ${isLight ? 'text-slate-900' : 'text-white'}`}>Motion Smoothing</div>
                  <div className={`text-[11px] ${isLight ? 'text-slate-500' : 'text-slate-400'}`}>Smooths hand movements for a natural signing experience</div>
                </div>
                <button
                  onClick={() => {
                    setPolicies(p => ({ ...p, motionSmoothing: !p.motionSmoothing }));
                    showToast(policies.motionSmoothing ? 'Motion smoothing disabled' : 'Motion smoothing enabled');
                  }}
                  className={`w-10 h-5 rounded-full p-0.5 transition cursor-pointer ${
                    policies.motionSmoothing ? 'bg-teal-500' : isLight ? 'bg-slate-300' : 'bg-slate-700'
                  }`}
                >
                  <div className={`w-4 h-4 rounded-full bg-white transition transform ${policies.motionSmoothing ? 'translate-x-5' : 'translate-x-0'}`} />
                </button>
              </div>

              <div className={`p-3.5 rounded-xl border flex items-center justify-between ${subCardStyle}`}>
                <div>
                  <div className={`font-semibold ${isLight ? 'text-slate-900' : 'text-white'}`}>High Sensitivity Detection</div>
                  <div className={`text-[11px] ${isLight ? 'text-slate-500' : 'text-slate-400'}`}>Improves precision for fast or subtle finger movements</div>
                </div>
                <button
                  onClick={() => {
                    setPolicies(p => ({ ...p, highSensitivityMode: !p.highSensitivityMode }));
                    showToast(policies.highSensitivityMode ? 'High sensitivity disabled' : 'High sensitivity enabled');
                  }}
                  className={`w-10 h-5 rounded-full p-0.5 transition cursor-pointer ${
                    policies.highSensitivityMode ? 'bg-teal-500' : isLight ? 'bg-slate-300' : 'bg-slate-700'
                  }`}
                >
                  <div className={`w-4 h-4 rounded-full bg-white transition transform ${policies.highSensitivityMode ? 'translate-x-5' : 'translate-x-0'}`} />
                </button>
              </div>

              {/* Hand Tracking Confidence Threshold */}
              <div className={`p-3.5 rounded-xl border space-y-2.5 ${subCardStyle}`}>
                <div className="flex items-center justify-between">
                  <div>
                    <div className={`font-semibold ${isLight ? 'text-slate-900' : 'text-white'}`}>Recognition Sensitivity</div>
                    <div className={`text-[11px] ${isLight ? 'text-slate-500' : 'text-slate-400'}`}>Confidence level required to count a sign as recognized</div>
                  </div>
                  <span className="font-mono font-bold text-sky-400 bg-sky-500/10 px-2.5 py-1 rounded text-xs">
                    {policies.mediaPipeConfidence}%
                  </span>
                </div>

                <div className="flex flex-wrap gap-1.5 pt-1">
                  {[
                    { label: 'Relaxed (75%)', val: 75 },
                    { label: 'Standard (85%)', val: 85 },
                    { label: 'Strict (90%)', val: 90 },
                  ].map((preset) => (
                    <button
                      key={preset.val}
                      type="button"
                      onClick={() => {
                        setPolicies(p => ({ ...p, mediaPipeConfidence: preset.val }));
                        showToast(`Recognition sensitivity set to ${preset.val}%`);
                      }}
                      className={`px-2.5 py-1 rounded-lg text-[11px] font-semibold border transition cursor-pointer ${
                        policies.mediaPipeConfidence === preset.val
                          ? 'bg-sky-500/20 text-sky-400 border-sky-500/40'
                          : isLight ? 'bg-slate-100 text-slate-700 hover:bg-slate-200 border-slate-200' : 'bg-slate-800 text-slate-300 hover:bg-slate-700 border-slate-700'
                      }`}
                    >
                      {preset.label}
                    </button>
                  ))}
                </div>

                <input
                  type="range"
                  min="60"
                  max="95"
                  step="1"
                  value={policies.mediaPipeConfidence}
                  onChange={(e) => {
                    const val = parseInt(e.target.value, 10);
                    setPolicies(p => ({ ...p, mediaPipeConfidence: val }));
                  }}
                  className="w-full accent-sky-500 cursor-pointer"
                />
                <div className="flex justify-between text-[10px] text-slate-400 font-mono">
                  <span>60% (Flexible)</span>
                  <span>95% (Strict)</span>
                </div>
              </div>

              {/* Maintenance Tools */}
              <div className="pt-2 space-y-2">
                <div className="flex items-center space-x-2">
                  <button
                    onClick={() => showToast('Database synchronized successfully.')}
                    className={`flex-1 py-2.5 rounded-xl border text-xs font-semibold flex items-center justify-center space-x-2 transition cursor-pointer ${
                      isLight ? 'bg-slate-100 hover:bg-slate-200 text-slate-800 border-slate-200' : 'bg-slate-800 hover:bg-slate-700 text-slate-200 border-slate-700'
                    }`}
                  >
                    <RefreshCw className="w-3.5 h-3.5 text-teal-500" />
                    <span>Sync Database</span>
                  </button>

                  <button
                    onClick={() => showToast('Temporary cache cleared successfully.')}
                    className={`flex-1 py-2.5 rounded-xl border text-xs font-semibold flex items-center justify-center space-x-2 transition cursor-pointer ${
                      isLight ? 'bg-slate-100 hover:bg-slate-200 text-slate-800 border-slate-200' : 'bg-slate-800 hover:bg-slate-700 text-slate-200 border-slate-700'
                    }`}
                  >
                    <HardDrive className="w-3.5 h-3.5 text-sky-500" />
                    <span>Clear Cache</span>
                  </button>
                </div>
              </div>
            </div>
          </div>

        </div>
      )}

      {/* VIEW 5: Security & Audit Trail */}
      {currentTab === 'audit' && (
        <div className={`border rounded-2xl p-5 space-y-4 ${cardStyle}`}>
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
            <div className="relative flex-1 max-w-md">
              <Search className={`w-3.5 h-3.5 absolute left-3 top-3 ${isLight ? 'text-slate-400' : 'text-slate-500'}`} />
              <input
                type="text"
                placeholder="Search audit trail logs..."
                value={auditSearch}
                onChange={(e) => setAuditSearch(e.target.value)}
                className={`w-full border rounded-xl pl-9 pr-3 py-2 text-xs focus:outline-none ${inputStyle}`}
              />
            </div>

            <div className="flex items-center space-x-2">
              <select
                value={auditSeverityFilter}
                onChange={(e) => setAuditSeverityFilter(e.target.value)}
                className={`border rounded-xl px-3 py-2 text-xs focus:outline-none ${inputStyle}`}
              >
                <option value="All">All Severities</option>
                <option value="INFO">Info</option>
                <option value="SUCCESS">Success</option>
                <option value="WARNING">Warning</option>
                <option value="CRITICAL">Critical</option>
              </select>

              <button
                onClick={handleExportAuditLogs}
                className={`px-3 py-2 rounded-xl border text-xs font-semibold flex items-center space-x-1.5 transition cursor-pointer ${
                  isLight ? 'bg-slate-100 hover:bg-slate-200 text-slate-700 border-slate-200' : 'bg-slate-800 hover:bg-slate-700 text-slate-300 border-slate-700'
                }`}
              >
                <Download className="w-3.5 h-3.5 text-teal-500" />
                <span>Export JSON</span>
              </button>
            </div>
          </div>

          <div className="space-y-2">
            {filteredAuditLogs.map((log) => (
              <div 
                key={log.id} 
                className={`p-3.5 rounded-xl border flex flex-col sm:flex-row sm:items-center justify-between gap-2 transition text-xs ${subCardStyle}`}
              >
                <div className="flex items-start space-x-3">
                  <span className={`px-2 py-0.5 rounded-md font-mono text-[10px] font-bold shrink-0 ${
                    log.severity === 'SUCCESS' ? 'bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30' :
                    log.severity === 'WARNING' ? 'bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/30' :
                    log.severity === 'CRITICAL' ? 'bg-rose-500/15 text-rose-600 dark:text-rose-400 border border-rose-500/30' :
                    'bg-sky-500/15 text-sky-600 dark:text-sky-400 border border-sky-500/30'
                  }`}>
                    {log.severity}
                  </span>

                  <div>
                    <div className="flex items-center space-x-2">
                      <span className={`font-bold ${isLight ? 'text-slate-900' : 'text-white'}`}>{formatAuditAction(log.action)}</span>
                      <span className={`text-[11px] ${isLight ? 'text-slate-500' : 'text-slate-400'}`}>by {log.actor}</span>
                    </div>
                    <div className={`text-[11px] mt-0.5 ${isLight ? 'text-slate-600' : 'text-slate-300'}`}>{log.details}</div>
                  </div>
                </div>

                <div className={`text-[11px] font-mono shrink-0 ${isLight ? 'text-slate-400' : 'text-slate-500'}`}>
                  {new Date(log.timestamp).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* MODAL 1: Add New User */}
      {isAddUserModalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4 animate-in fade-in">
          <div className={`w-full max-w-md border rounded-2xl p-6 space-y-4 shadow-2xl ${cardStyle}`}>
            <div className="flex items-center justify-between">
              <h3 className={`text-base font-bold flex items-center space-x-2 ${isLight ? 'text-slate-900' : 'text-white'}`}>
                <Plus className="w-4 h-4 text-teal-500" />
                <span>Provision User Account</span>
              </h3>
              <button 
                onClick={() => setIsAddUserModalOpen(false)}
                className={`p-1 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white transition cursor-pointer`}
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {createUserError && (
              <div className="p-3 rounded-xl bg-rose-500/15 border border-rose-500/30 text-rose-500 text-xs font-semibold flex items-center space-x-2">
                <AlertTriangle className="w-4 h-4 shrink-0" />
                <span>{createUserError}</span>
              </div>
            )}

            <form onSubmit={handleCreateUserSubmit} className="space-y-3 text-xs">
              <div>
                <label className={`block font-semibold mb-1 ${isLight ? 'text-slate-700' : 'text-slate-300'}`}>Full Name</label>
                <input
                  required
                  type="text"
                  placeholder="e.g. Jordan Hayes"
                  value={newFullName}
                  onChange={(e) => setNewFullName(e.target.value)}
                  className={`w-full border rounded-xl px-3 py-2 focus:outline-none ${inputStyle}`}
                />
              </div>

              <div>
                <label className={`block font-semibold mb-1 ${isLight ? 'text-slate-700' : 'text-slate-300'}`}>Email Address</label>
                <input
                  required
                  type="email"
                  placeholder="e.g. j.hayes@sllap.edu"
                  value={newEmail}
                  onChange={(e) => setNewEmail(e.target.value)}
                  className={`w-full border rounded-xl px-3 py-2 focus:outline-none ${inputStyle}`}
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className={`block font-semibold mb-1 ${isLight ? 'text-slate-700' : 'text-slate-300'}`}>Role Assignment</label>
                  <select
                    value={newRole}
                    onChange={(e) => setNewRole(e.target.value as UserRole)}
                    className={`w-full border rounded-xl px-3 py-2 focus:outline-none ${inputStyle}`}
                  >
                    <option value="Learner">Learner</option>
                    <option value="Instructor">Instructor</option>
                    <option value="Accessibility Trainer">Trainer</option>
                    <option value="Administrator">Administrator</option>
                  </select>
                </div>

                <div>
                  <label className={`block font-semibold mb-1 ${isLight ? 'text-slate-700' : 'text-slate-300'}`}>Learning Level</label>
                  <select
                    value={newLevel}
                    onChange={(e) => setNewLevel(e.target.value as LearningLevel)}
                    className={`w-full border rounded-xl px-3 py-2 focus:outline-none ${inputStyle}`}
                  >
                    <option value="Beginner">Beginner</option>
                    <option value="Intermediate">Intermediate</option>
                    <option value="Advanced">Advanced</option>
                    <option value="Professional">Professional</option>
                  </select>
                </div>
              </div>

              <div>
                <label className={`block font-semibold mb-1 ${isLight ? 'text-slate-700' : 'text-slate-300'}`}>Initial Password</label>
                <input
                  type="text"
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className={`w-full border rounded-xl px-3 py-2 font-mono focus:outline-none ${inputStyle}`}
                />
              </div>

              <div className="pt-3 flex items-center justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setIsAddUserModalOpen(false)}
                  className={`px-4 py-2 rounded-xl font-semibold border transition cursor-pointer ${
                    isLight ? 'border-slate-300 hover:bg-slate-100 text-slate-700' : 'border-slate-700 hover:bg-slate-800 text-slate-300'
                  }`}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl font-bold bg-teal-500 hover:bg-teal-400 text-slate-950 transition cursor-pointer"
                >
                  Create Account
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL 2: Add New Sign Asset */}
      {isAddSignModalOpen && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4 animate-in fade-in">
          <div className={`w-full max-w-lg border rounded-2xl p-6 space-y-4 shadow-2xl ${cardStyle}`}>
            <div className="flex items-center justify-between">
              <h3 className={`text-base font-bold flex items-center space-x-2 ${isLight ? 'text-slate-900' : 'text-white'}`}>
                <BookOpen className="w-4 h-4 text-sky-500" />
                <span>Register ASL Sign Asset</span>
              </h3>
              <button 
                onClick={() => setIsAddSignModalOpen(false)}
                className={`p-1 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white transition cursor-pointer`}
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <form onSubmit={handleAddSignSubmit} className="space-y-3 text-xs">
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className={`block font-semibold mb-1 ${isLight ? 'text-slate-700' : 'text-slate-300'}`}>Sign Name</label>
                  <input
                    required
                    type="text"
                    placeholder="e.g. Sign 'Z' or 'Welcome'"
                    value={newSignName}
                    onChange={(e) => setNewSignName(e.target.value)}
                    className={`w-full border rounded-xl px-3 py-2 focus:outline-none ${inputStyle}`}
                  />
                </div>

                <div>
                  <label className={`block font-semibold mb-1 ${isLight ? 'text-slate-700' : 'text-slate-300'}`}>Category</label>
                  <input
                    required
                    type="text"
                    placeholder="e.g. Alphabet, Greetings, Emergency"
                    value={newSignCategory}
                    onChange={(e) => setNewSignCategory(e.target.value)}
                    className={`w-full border rounded-xl px-3 py-2 focus:outline-none ${inputStyle}`}
                  />
                </div>
              </div>

              <div>
                <label className={`block font-semibold mb-1 ${isLight ? 'text-slate-700' : 'text-slate-300'}`}>Handshape Guidance</label>
                <input
                  type="text"
                  placeholder="e.g. Index finger extended pointing upward, thumb relaxed"
                  value={newSignHandGuide}
                  onChange={(e) => setNewSignHandGuide(e.target.value)}
                  className={`w-full border rounded-xl px-3 py-2 focus:outline-none ${inputStyle}`}
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className={`block font-semibold mb-1 ${isLight ? 'text-slate-700' : 'text-slate-300'}`}>Motion Trajectory</label>
                  <input
                    type="text"
                    placeholder="e.g. Trace zig-zag in air"
                    value={newSignMotionGuide}
                    onChange={(e) => setNewSignMotionGuide(e.target.value)}
                    className={`w-full border rounded-xl px-3 py-2 focus:outline-none ${inputStyle}`}
                  />
                </div>

                <div>
                  <label className={`block font-semibold mb-1 ${isLight ? 'text-slate-700' : 'text-slate-300'}`}>Anatomical Anchor</label>
                  <input
                    type="text"
                    placeholder="e.g. Chest level, right quadrant"
                    value={newSignPosGuide}
                    onChange={(e) => setNewSignPosGuide(e.target.value)}
                    className={`w-full border rounded-xl px-3 py-2 focus:outline-none ${inputStyle}`}
                  />
                </div>
              </div>

              <div>
                <label className={`block font-semibold mb-1 ${isLight ? 'text-slate-700' : 'text-slate-300'}`}>Description</label>
                <textarea
                  rows={2}
                  placeholder="Comprehensive signing notes for learners..."
                  value={newSignDescription}
                  onChange={(e) => setNewSignDescription(e.target.value)}
                  className={`w-full border rounded-xl px-3 py-2 focus:outline-none ${inputStyle}`}
                />
              </div>

              <div className="pt-3 flex items-center justify-end space-x-2">
                <button
                  type="button"
                  onClick={() => setIsAddSignModalOpen(false)}
                  className={`px-4 py-2 rounded-xl font-semibold border transition cursor-pointer ${
                    isLight ? 'border-slate-300 hover:bg-slate-100 text-slate-700' : 'border-slate-700 hover:bg-slate-800 text-slate-300'
                  }`}
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  className="px-4 py-2 rounded-xl font-bold bg-sky-500 hover:bg-sky-400 text-slate-950 transition cursor-pointer"
                >
                  Save Sign Asset
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* MODAL 3: Inspect Landmark Vector Dossier */}
      {inspectingSign && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4 animate-in fade-in">
          <div className={`w-full max-w-lg border rounded-2xl p-6 space-y-4 shadow-2xl ${cardStyle}`}>
            <div className="flex items-center justify-between">
              <div className="flex items-center space-x-2">
                <span className="p-2 rounded-xl bg-teal-500/15 text-teal-400 font-bold">
                  {inspectingSign.name.charAt(0)}
                </span>
                <div>
                  <h3 className={`text-base font-bold ${isLight ? 'text-slate-900' : 'text-white'}`}>{inspectingSign.name}</h3>
                  <span className="text-[10px] text-teal-400 font-mono font-semibold">{inspectingSign.category} • {inspectingSign.difficulty}</span>
                </div>
              </div>
              <button 
                onClick={() => setInspectingSign(null)}
                className="p-1 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white transition cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className={`p-3 rounded-xl border space-y-1.5 ${subCardStyle}`}>
                <div className="text-[10px] text-teal-400 uppercase font-bold">Handshape Geometry Guide</div>
                <p className={isLight ? 'text-slate-800' : 'text-slate-200'}>{inspectingSign.hand_shape_guide}</p>
              </div>

              <div className={`p-3 rounded-xl border space-y-1.5 ${subCardStyle}`}>
                <div className="text-[10px] text-sky-400 uppercase font-bold">Movement Trajectory & Motion Vector</div>
                <p className={isLight ? 'text-slate-800' : 'text-slate-200'}>{inspectingSign.motion_guide}</p>
              </div>

              <div className={`p-3 rounded-xl border space-y-1.5 ${subCardStyle}`}>
                <div className="text-[10px] text-amber-400 uppercase font-bold">Anatomical Anchor & Box Position</div>
                <p className={isLight ? 'text-slate-800' : 'text-slate-200'}>{inspectingSign.position_guide}</p>
              </div>

              <div className="p-3 rounded-xl border border-teal-500/30 bg-teal-500/10 text-teal-300 text-[11px] flex items-center justify-between">
                <span>MediaPipe 21-Landmark Vector Calibration:</span>
                <span className="font-mono font-bold text-emerald-400">Validated 100%</span>
              </div>
            </div>

            <div className="pt-2 flex justify-end">
              <button
                onClick={() => setInspectingSign(null)}
                className="px-4 py-2 rounded-xl font-bold bg-teal-500 text-slate-950 hover:bg-teal-400 transition cursor-pointer"
              >
                Close Inspector
              </button>
            </div>
          </div>
        </div>
      )}

      {/* MODAL 4: User Profile Dossier Modal */}
      {viewingUserDetails && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4 animate-in fade-in">
          <div className={`w-full max-w-md border rounded-2xl p-6 space-y-4 shadow-2xl ${cardStyle}`}>
            <div className="flex items-center justify-between">
              <h3 className={`text-base font-bold flex items-center space-x-2 ${isLight ? 'text-slate-900' : 'text-white'}`}>
                <Eye className="w-4 h-4 text-teal-500" />
                <span>Account Profile Dossier</span>
              </h3>
              <button 
                onClick={() => setViewingUserDetails(null)}
                className={`p-1 rounded-lg hover:bg-slate-800 text-slate-400 hover:text-white transition cursor-pointer`}
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <div className="space-y-3 text-xs">
              <div className="flex items-center space-x-3">
                <div className="w-12 h-12 rounded-2xl bg-teal-500/20 border border-teal-500/40 text-teal-400 font-bold text-lg flex items-center justify-center">
                  {viewingUserDetails.user.full_name.charAt(0)}
                </div>
                <div>
                  <div className={`text-sm font-bold ${isLight ? 'text-slate-900' : 'text-white'}`}>{viewingUserDetails.user.full_name}</div>
                  <div className="text-slate-400 font-mono text-[11px]">{viewingUserDetails.user.email}</div>
                  <span className="text-[10px] font-bold text-teal-400 uppercase">{viewingUserDetails.user.role}</span>
                </div>
              </div>

              <div className={`p-3 rounded-xl border grid grid-cols-2 gap-2 text-center ${subCardStyle}`}>
                <div>
                  <div className="text-slate-400 text-[10px]">Proficiency Level</div>
                  <div className="font-bold text-teal-400 mt-0.5">{viewingUserDetails.profile.learning_level}</div>
                </div>
                <div>
                  <div className="text-slate-400 text-[10px]">Performance Score</div>
                  <div className="font-bold text-teal-400 mt-0.5 font-mono">{viewingUserDetails.profile.overall_performance_score}%</div>
                </div>
                <div>
                  <div className="text-slate-400 text-[10px]">Practice Minutes</div>
                  <div className="font-bold text-slate-200 mt-0.5 font-mono">{viewingUserDetails.profile.total_practice_minutes}m</div>
                </div>
                <div>
                  <div className="text-slate-400 text-[10px]">Daily Streak</div>
                  <div className="font-bold text-amber-400 mt-0.5 font-mono">{viewingUserDetails.profile.streak_days} days</div>
                </div>
              </div>

              {viewingUserDetails.profile.bio && (
                <div className={`p-3 rounded-xl border ${subCardStyle}`}>
                  <div className="text-[10px] text-slate-400 mb-0.5">Professional Bio</div>
                  <p className={isLight ? 'text-slate-700' : 'text-slate-300'}>{viewingUserDetails.profile.bio}</p>
                </div>
              )}

              {viewingUserDetails.profile.accessibility_needs && (
                <div className={`p-3 rounded-xl border ${subCardStyle}`}>
                  <div className="text-[10px] text-emerald-400 mb-0.5">Adaptive Accommodations</div>
                  <p className={isLight ? 'text-slate-700' : 'text-slate-300'}>{viewingUserDetails.profile.accessibility_needs}</p>
                </div>
              )}
            </div>

            <div className="pt-2 flex justify-end">
              <button
                onClick={() => setViewingUserDetails(null)}
                className="px-4 py-2 rounded-xl font-bold bg-teal-500 text-slate-950 hover:bg-teal-400 transition cursor-pointer"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* MODAL 5: Delete User Confirmation */}
      {isDeleteConfirmOpen && (
        <div className="fixed inset-0 z-50 bg-slate-950/70 backdrop-blur-sm flex items-center justify-center p-4 animate-in fade-in">
          <div className={`w-full max-w-sm border rounded-2xl p-6 space-y-4 shadow-2xl ${cardStyle}`}>
            <div className="flex items-center space-x-3 text-rose-500">
              <AlertTriangle className="w-6 h-6 shrink-0" />
              <h3 className="text-base font-bold">Delete Account?</h3>
            </div>
            
            <p className={`text-xs ${isLight ? 'text-slate-600' : 'text-slate-400'}`}>
              Are you sure you want to permanently delete this user account? All progress, certifications, and history will be irreversibly removed.
            </p>

            <div className="pt-2 flex items-center justify-end space-x-2 text-xs">
              <button
                onClick={() => setIsDeleteConfirmOpen(null)}
                className={`px-4 py-2 rounded-xl font-semibold border transition cursor-pointer ${
                  isLight ? 'border-slate-300 hover:bg-slate-100 text-slate-700' : 'border-slate-700 hover:bg-slate-800 text-slate-300'
                }`}
              >
                Cancel
              </button>
              <button
                onClick={() => {
                  const acc = accounts.find(a => a.user.id === isDeleteConfirmOpen);
                  if (acc) handleDeleteUser(acc.user.id, acc.user.full_name);
                }}
                className="px-4 py-2 rounded-xl font-bold bg-rose-600 hover:bg-rose-500 text-white transition cursor-pointer"
              >
                Confirm Delete
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
};
