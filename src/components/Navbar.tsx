import React, { useState, useRef, useEffect } from 'react';
import { 
  Hand, Flame, Award, Bell, User as UserIcon, 
  ChevronDown, CheckCircle, Sparkles, BookOpen, 
  BarChart2, FileText, Settings, Shield, Users, Heart,
  LogIn, UserPlus, LogOut, Sun, Moon, Zap, X, CheckCheck,
  Trash2, ExternalLink, Clock, AlertCircle, ChevronRight, MessageSquare,
  Activity, Sliders, Server, GraduationCap
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLighting } from '../context/LightingContext';
import { UserRole, Notification } from '../types';
import { UserProfileModal } from './UserProfileModal';

interface NavbarProps {
  currentPage: string;
  adminTab?: string;
  onNavigate: (page: string) => void;
}

export const Navbar: React.FC<NavbarProps> = ({ currentPage, adminTab = 'users', onNavigate }) => {
  const { 
    currentUser, 
    isAuthenticated,
    profile, 
    scoreBreakdown, 
    notifications, 
    markNotificationRead,
    markAllNotificationsRead,
    toggleNotificationRead,
    deleteNotification,
    openAuthModal,
    logout
  } = useAuth();

  const { theme, toggleTheme } = useLighting();

  const [showNotifications, setShowNotifications] = useState(false);
  const [showUserDropdown, setShowUserDropdown] = useState(false);
  const [showProfileModal, setShowProfileModal] = useState(false);
  const [selectedNotification, setSelectedNotification] = useState<Notification | null>(null);

  const notificationsRef = useRef<HTMLDivElement>(null);
  const userMenuRef = useRef<HTMLDivElement>(null);

  const unreadCount = notifications.filter(n => !n.is_read).length;
  const isLight = theme === 'light';

  // Handle click outside to close dropdowns
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (notificationsRef.current && !notificationsRef.current.contains(event.target as Node)) {
        setShowNotifications(false);
      }
      if (userMenuRef.current && !userMenuRef.current.contains(event.target as Node)) {
        setShowUserDropdown(false);
      }
    };

    document.addEventListener('mousedown', handleClickOutside);
    return () => {
      document.removeEventListener('mousedown', handleClickOutside);
    };
  }, []);

  const getNotificationIcon = (type: Notification['type']) => {
    switch (type) {
      case 'PRACTICE_REMINDER':
        return <Flame className="w-4 h-4 text-amber-400" />;
      case 'COURSE_COMPLETION':
        return <BookOpen className="w-4 h-4 text-indigo-400" />;
      case 'ACHIEVEMENT':
        return <Award className="w-4 h-4 text-emerald-400" />;
      case 'ASSESSMENT_ALERT':
        return <BarChart2 className="w-4 h-4 text-rose-400" />;
      case 'STUDENT_SUBMISSION':
        return <CheckCircle className="w-4 h-4 text-sky-400" />;
      case 'ACCURACY_WARNING':
        return <AlertCircle className="w-4 h-4 text-amber-400" />;
      case 'COACHING_REQUEST':
        return <Users className="w-4 h-4 text-teal-400" />;
      case 'ADAPTATION_ALERT':
        return <Sliders className="w-4 h-4 text-indigo-400" />;
      case 'SYSTEM_AUDIT':
        return <Server className="w-4 h-4 text-purple-400" />;
      case 'SECURITY_EVENT':
        return <Shield className="w-4 h-4 text-amber-400" />;
      case 'USER_REGISTRATION':
        return <UserPlus className="w-4 h-4 text-emerald-400" />;
      case 'ANNOUNCEMENT':
      default:
        return <Sparkles className="w-4 h-4 text-teal-400" />;
    }
  };

  const getNotificationBadgeColor = (type: Notification['type']) => {
    switch (type) {
      case 'PRACTICE_REMINDER':
        return 'bg-amber-500/10 text-amber-400 border-amber-500/30';
      case 'COURSE_COMPLETION':
        return 'bg-indigo-500/10 text-indigo-400 border-indigo-500/30';
      case 'ACHIEVEMENT':
        return 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30';
      case 'ASSESSMENT_ALERT':
        return 'bg-rose-500/10 text-rose-400 border-rose-500/30';
      case 'STUDENT_SUBMISSION':
        return 'bg-sky-500/10 text-sky-400 border-sky-500/30';
      case 'ACCURACY_WARNING':
        return 'bg-amber-500/10 text-amber-400 border-amber-500/30';
      case 'COACHING_REQUEST':
        return 'bg-teal-500/10 text-teal-300 border-teal-500/30';
      case 'ADAPTATION_ALERT':
        return 'bg-indigo-500/10 text-indigo-400 border-indigo-500/30';
      case 'SYSTEM_AUDIT':
        return 'bg-purple-500/10 text-purple-400 border-purple-500/30';
      case 'SECURITY_EVENT':
        return 'bg-amber-500/10 text-amber-400 border-amber-500/30';
      case 'USER_REGISTRATION':
        return 'bg-emerald-500/10 text-emerald-400 border-emerald-500/30';
      case 'ANNOUNCEMENT':
      default:
        return 'bg-teal-500/10 text-teal-300 border-teal-500/30';
    }
  };

  const getNotificationAction = (notification: Notification): { page: string; label: string } => {
    if (notification.action_link && notification.action_label) {
      return { page: notification.action_link, label: notification.action_label };
    }

    const currentRole = currentUser?.role;

    switch (notification.type) {
      case 'PRACTICE_REMINDER':
        return { page: 'practice', label: 'Start Practice Studio' };
      case 'COURSE_COMPLETION':
        if (currentRole === 'Instructor') return { page: 'certifications', label: 'Verify Certificate' };
        return { page: 'courses', label: 'Explore Courses & Signs' };
      case 'ACHIEVEMENT':
        if (currentRole === 'Accessibility Trainer') return { page: 'trainer', label: 'View Mastery Heatmap' };
        return { page: 'reports', label: 'View Analytics & Reports' };
      case 'ASSESSMENT_ALERT':
        return { page: 'reports', label: 'View Performance Breakdown' };
      case 'STUDENT_SUBMISSION':
        if (currentRole === 'Accessibility Trainer') return { page: 'trainer', label: 'Grade Trainee Submissions' };
        return { page: 'instructor', label: 'Review Submissions' };
      case 'ACCURACY_WARNING':
        return { page: 'instructor', label: 'View Cohort Analytics' };
      case 'COACHING_REQUEST':
        return { page: 'trainer', label: 'Start Live Coaching' };
      case 'ADAPTATION_ALERT':
        return { page: 'trainer', label: 'Open Gesture Tuner' };
      case 'SYSTEM_AUDIT':
      case 'SECURITY_EVENT':
      case 'USER_REGISTRATION':
        return { page: 'admin', label: 'Open Admin Console' };
      case 'ANNOUNCEMENT':
      default:
        return { page: 'dashboard', label: 'Go to Dashboard' };
    }
  };

  const handleOpenNotification = (notif: Notification) => {
    markNotificationRead(notif.id);
    setSelectedNotification(notif);
    setShowNotifications(false);
  };

  const handleActionClick = (targetPage: string) => {
    setSelectedNotification(null);
    onNavigate(targetPage);
  };

  return (
    <>
      <header 
        id="main-navbar" 
        className={`sticky top-0 z-40 backdrop-blur border-b transition-colors duration-200 ${
          isLight 
            ? 'bg-white/95 border-slate-200 text-slate-800 shadow-sm' 
            : 'bg-slate-900/95 border-slate-800 text-slate-100'
        }`}
      >
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 h-16 flex items-center justify-between">
          
          {/* Brand */}
          <div 
            className="flex items-center space-x-3 cursor-pointer" 
            onClick={() => onNavigate(isAuthenticated ? 'dashboard' : 'home')}
          >
            <div className="w-10 h-10 rounded-xl bg-teal-500 flex items-center justify-center text-slate-950 font-bold shadow-md shadow-teal-500/20">
              <Hand className="w-6 h-6" />
            </div>
            <div>
              <div className="flex items-center space-x-2">
                <span className={`font-bold text-lg tracking-tight ${isLight ? 'text-slate-900' : 'text-white'}`}>SLLAP</span>
              </div>
              <p className={`text-[10px] -mt-0.5 ${isLight ? 'text-slate-500' : 'text-slate-400'}`}>Sign Language Learning & Assessment</p>
            </div>
          </div>

          {/* Primary Navigation Links */}
          <nav className="hidden md:flex items-center space-x-1">
            {!isAuthenticated ? null : currentUser?.role === 'Learner' ? (
              <>
                <button 
                  id="nav-btn-dashboard"
                  onClick={() => onNavigate('dashboard')} 
                  className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition ${
                    currentPage === 'dashboard' 
                      ? 'bg-teal-500/15 text-teal-700 dark:text-teal-300 border border-teal-500/30' 
                      : isLight 
                        ? 'text-slate-600 hover:text-slate-900 hover:bg-slate-100' 
                        : 'text-slate-300 hover:text-white hover:bg-slate-800'
                  }`}
                >
                  Dashboard
                </button>
                <button 
                  id="nav-btn-courses"
                  onClick={() => onNavigate('courses')} 
                  className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition ${
                    currentPage === 'courses' || currentPage === 'lesson' 
                      ? 'bg-teal-500/15 text-teal-700 dark:text-teal-300 border border-teal-500/30' 
                      : isLight 
                        ? 'text-slate-600 hover:text-slate-900 hover:bg-slate-100' 
                        : 'text-slate-300 hover:text-white hover:bg-slate-800'
                  }`}
                >
                  Courses & Signs
                </button>
                <button 
                  id="nav-btn-practice"
                  onClick={() => onNavigate('practice')} 
                  className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition ${
                    currentPage === 'practice' 
                      ? 'bg-teal-500/15 text-teal-700 dark:text-teal-300 border border-teal-500/30' 
                      : isLight 
                        ? 'text-slate-600 hover:text-slate-900 hover:bg-slate-100' 
                        : 'text-slate-300 hover:text-white hover:bg-slate-800'
                  }`}
                >
                  Practice
                </button>
                <button 
                  id="nav-btn-certifications"
                  onClick={() => onNavigate('certifications')} 
                  className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition ${
                    currentPage === 'certifications' 
                      ? 'bg-teal-500/15 text-teal-700 dark:text-teal-300 border border-teal-500/30' 
                      : isLight 
                        ? 'text-slate-600 hover:text-slate-900 hover:bg-slate-100' 
                        : 'text-slate-300 hover:text-white hover:bg-slate-800'
                  }`}
                >
                  Certifications
                </button>
                <button 
                  id="nav-btn-reports"
                  onClick={() => onNavigate('reports')} 
                  className={`px-3.5 py-1.5 rounded-lg text-sm font-medium transition ${
                    currentPage === 'reports' 
                      ? 'bg-teal-500/15 text-teal-700 dark:text-teal-300 border border-teal-500/30' 
                      : isLight 
                        ? 'text-slate-600 hover:text-slate-900 hover:bg-slate-100' 
                        : 'text-slate-300 hover:text-white hover:bg-slate-800'
                  }`}
                >
                  Analytics & Reports
                </button>
              </>
            ) : null}

          </nav>

          {/* Right Status / Lighting / Auth Controls */}
          <div className="flex items-center space-x-2 sm:space-x-3">
            
            {/* Global Lighting / Theme Mode Toggle */}
            <button
              id="theme-lighting-mode-btn"
              onClick={toggleTheme}
              className={`p-2 rounded-xl border transition flex items-center space-x-1.5 ${
                isLight 
                  ? 'text-slate-700 hover:text-amber-600 hover:bg-slate-100 border-slate-200' 
                  : 'text-slate-300 hover:text-amber-400 hover:bg-slate-800 border-slate-700/60'
              }`}
              title={`Current Theme: ${theme.toUpperCase()} (Click to toggle)`}
            >
              {theme === 'dark' && <Moon className="w-4 h-4 text-cyan-400" />}
              {theme === 'light' && <Sun className="w-4 h-4 text-amber-500" />}
              {theme === 'amoled' && <Zap className="w-4 h-4 text-emerald-400" />}
              <span className="text-[11px] font-mono capitalize hidden lg:inline font-semibold">{theme} mode</span>
            </button>

            {isAuthenticated && currentUser ? (
              <>
                {/* Notifications button */}
                <div className="relative" ref={notificationsRef}>
                  <button 
                    id="notifications-toggle-btn"
                    onClick={() => {
                      setShowNotifications(!showNotifications);
                      setShowUserDropdown(false);
                    }}
                    className={`p-2 rounded-xl border relative transition ${
                      showNotifications
                        ? 'bg-teal-500/20 text-teal-300 border-teal-500/40 shadow-sm'
                        : isLight
                          ? 'text-slate-600 hover:text-slate-900 hover:bg-slate-100 border-slate-200'
                          : 'text-slate-300 hover:text-white hover:bg-slate-800 border-slate-700/60'
                    }`}
                    title="Notifications"
                  >
                    <Bell className="w-4.5 h-4.5" />
                    {unreadCount > 0 && (
                      <span className="absolute top-1 right-1 flex h-2.5 w-2.5">
                        <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-teal-400 opacity-75"></span>
                        <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-teal-500"></span>
                      </span>
                    )}
                  </button>

                  {/* Notifications Popover */}
                  {showNotifications && (
                    <div 
                      id="notifications-popover"
                      className={`absolute right-0 mt-2 w-80 sm:w-96 rounded-2xl shadow-2xl border z-50 overflow-hidden animate-in fade-in slide-in-from-top-2 duration-150 ${
                        isLight 
                          ? 'bg-white border-slate-200 text-slate-900' 
                          : 'bg-slate-900 border-slate-700 text-white'
                      }`}
                    >
                      {/* Header */}
                      <div className={`flex items-center justify-between px-4 py-3 border-b ${
                        isLight ? 'bg-slate-50 border-slate-200' : 'bg-slate-950/70 border-slate-800'
                      }`}>
                        <div className="flex items-center space-x-2">
                          <Bell className="w-4 h-4 text-teal-400" />
                          <h4 className="font-bold text-xs uppercase tracking-wider">
                            Notifications
                          </h4>
                          {unreadCount > 0 && (
                            <span className="px-1.5 py-0.5 rounded-full text-[10px] font-bold bg-teal-500/20 text-teal-300 border border-teal-500/30">
                              {unreadCount} new
                            </span>
                          )}
                        </div>

                        {unreadCount > 0 && (
                          <button
                            onClick={markAllNotificationsRead}
                            className="text-[11px] font-medium text-teal-400 hover:text-teal-300 flex items-center space-x-1 hover:underline cursor-pointer"
                          >
                            <CheckCheck className="w-3.5 h-3.5" />
                            <span>Mark all read</span>
                          </button>
                        )}
                      </div>

                      {/* Notification List */}
                      <div className="max-h-80 overflow-y-auto divide-y divide-slate-800/40 p-2 space-y-1">
                        {notifications.length === 0 ? (
                          <div className="py-8 text-center text-xs text-slate-500">
                            <MessageSquare className="w-8 h-8 mx-auto mb-2 text-slate-600 opacity-40" />
                            <p>No notifications available.</p>
                          </div>
                        ) : (
                          notifications.map(n => (
                            <div 
                              key={n.id}
                              id={`notification-item-${n.id}`}
                              onClick={() => handleOpenNotification(n)}
                              className={`p-3 rounded-xl border text-xs cursor-pointer transition flex items-start space-x-3 group ${
                                n.is_read 
                                  ? isLight
                                    ? 'bg-slate-50/60 border-slate-200/60 text-slate-500 hover:bg-slate-100 hover:text-slate-800'
                                    : 'bg-slate-950/30 border-slate-800/50 text-slate-400 hover:bg-slate-800/60 hover:text-slate-200' 
                                  : isLight
                                    ? 'bg-teal-50/50 border-teal-200 text-slate-900 hover:bg-teal-100/60 shadow-sm'
                                    : 'bg-slate-800/80 border-teal-500/30 text-slate-100 hover:bg-slate-800 shadow-sm'
                              }`}
                            >
                              <div className="mt-0.5 p-1.5 rounded-lg bg-slate-800/90 border border-slate-700/50 shrink-0">
                                {getNotificationIcon(n.type)}
                              </div>

                              <div className="flex-1 min-w-0">
                                <div className="flex items-center justify-between gap-1">
                                  <span className="font-bold truncate text-xs text-teal-400 group-hover:text-teal-300">
                                    {n.title}
                                  </span>
                                  {!n.is_read && (
                                    <span className="w-2 h-2 rounded-full bg-teal-400 shrink-0" title="Unread" />
                                  )}
                                </div>
                                <p className="mt-1 text-[11px] line-clamp-2 text-slate-300">
                                  {n.message}
                                </p>
                                <div className="mt-1.5 flex items-center justify-between text-[10px] text-slate-400 font-mono">
                                  <span>{new Date(n.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })}</span>
                                  <span className="text-teal-400 group-hover:underline flex items-center space-x-0.5">
                                    <span>Open details</span>
                                    <ChevronRight className="w-3 h-3" />
                                  </span>
                                </div>
                              </div>
                            </div>
                          ))
                        )}
                      </div>

                      {/* Footer */}
                      <div className={`p-2.5 border-t text-center text-[11px] ${
                        isLight ? 'bg-slate-50 border-slate-200 text-slate-500' : 'bg-slate-950/60 border-slate-800 text-slate-400'
                      }`}>
                        <span>Click any notification to open full details and direct action</span>
                      </div>
                    </div>
                  )}
                </div>

                {/* Profile Modal Trigger */}
                <button
                  id="profile-settings-btn"
                  onClick={() => setShowProfileModal(true)}
                  className="p-2 rounded-lg text-slate-300 hover:text-teal-300 hover:bg-slate-800 transition"
                  title="Profile & Settings"
                >
                  <Settings className="w-4 h-4" />
                </button>

                {/* User Menu Dropdown (Strict Single-Role) */}
                <div className="relative" ref={userMenuRef}>
                  <button 
                    id="user-menu-btn"
                    onClick={() => {
                      setShowUserDropdown(!showUserDropdown);
                      setShowNotifications(false);
                    }}
                    className="flex items-center space-x-2 pl-2.5 pr-3 py-1.5 rounded-xl bg-slate-800 hover:bg-slate-700/80 border border-slate-700 text-xs font-medium text-slate-200 transition cursor-pointer"
                  >
                    <div className="w-6 h-6 rounded-lg bg-teal-500/20 text-teal-400 flex items-center justify-center font-bold">
                      {currentUser.full_name.charAt(0)}
                    </div>
                    <div className="text-left hidden sm:block">
                      <p className="text-xs font-semibold leading-none">{currentUser.full_name}</p>
                      <p className="text-[10px] text-teal-400 font-mono leading-none mt-0.5">{currentUser.role}</p>
                    </div>
                    <ChevronDown className="w-3.5 h-3.5 text-slate-400 ml-1" />
                  </button>

                  {showUserDropdown && (
                    <div className="absolute right-0 mt-2 w-64 bg-slate-900 border border-slate-800 rounded-xl shadow-2xl p-2 z-50">
                      <div className="px-3 py-2 border-b border-slate-800 mb-2">
                        <p className="text-xs font-semibold text-slate-200">{currentUser.full_name}</p>
                        <p className="text-[10px] text-slate-400 truncate">{currentUser.email}</p>
                        <div className="mt-1.5 inline-flex items-center space-x-1.5 px-2 py-0.5 rounded-full text-[10px] font-semibold bg-teal-500/20 text-teal-300 border border-teal-500/30">
                          <span className="w-1.5 h-1.5 rounded-full bg-teal-400" />
                          <span>Role: {currentUser.role}</span>
                        </div>
                      </div>

                      <div className="space-y-1">
                        <button
                          onClick={() => {
                            setShowUserDropdown(false);
                            setShowProfileModal(true);
                          }}
                          className="w-full text-left p-2 rounded-lg text-xs hover:bg-slate-800 text-slate-300 flex items-center space-x-2 transition"
                        >
                          <Settings className="w-4 h-4 text-teal-400" />
                          <span>Profile & Account Settings</span>
                        </button>
                      </div>

                      <div className="pt-2 mt-2 border-t border-slate-800 space-y-1">
                        <div className="px-2 py-1 text-[10px] text-slate-500 leading-tight">
                          To switch roles, sign out and sign in with that role's credentials.
                        </div>
                        <button
                          id="user-dropdown-logout-btn"
                          onClick={() => {
                            setShowUserDropdown(false);
                            logout();
                          }}
                          className="w-full text-left p-2 rounded-lg text-xs text-rose-400 hover:bg-rose-500/10 flex items-center space-x-2 transition cursor-pointer font-semibold"
                        >
                          <LogOut className="w-4 h-4" />
                          <span>Sign Out</span>
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              </>
            ) : (
              /* When Logged Out: Sign In & Register Buttons */
              <div className="flex items-center space-x-2">
                <button
                  id="navbar-signin-btn"
                  onClick={() => openAuthModal('login')}
                  className={`px-3.5 py-1.5 rounded-xl border text-xs font-semibold flex items-center space-x-1.5 transition ${
                    isLight
                      ? 'bg-white hover:bg-slate-100 text-slate-800 border-slate-300 shadow-sm'
                      : 'bg-slate-800 hover:bg-slate-700/80 border-slate-700 text-slate-200'
                  }`}
                >
                  <LogIn className="w-3.5 h-3.5 text-teal-500" />
                  <span>Login</span>
                </button>
                <button
                  id="navbar-register-btn"
                  onClick={() => openAuthModal('register')}
                  className="px-4 py-1.5 rounded-xl bg-teal-500 hover:bg-teal-400 text-slate-950 text-xs font-bold shadow-md shadow-teal-500/20 flex items-center space-x-1.5 transition transform active:scale-95"
                >
                  <UserPlus className="w-3.5 h-3.5" />
                  <span>Register</span>
                </button>
              </div>
            )}

          </div>

        </div>
      </header>

      {/* User Profile / Settings Modal */}
      <UserProfileModal 
        isOpen={showProfileModal} 
        onClose={() => setShowProfileModal(false)} 
      />

      {/* Notification Detail & Action Modal */}
      {selectedNotification && (
        <div 
          id="notification-detail-modal"
          className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-in fade-in duration-200"
          onClick={() => setSelectedNotification(null)}
        >
          <div 
            className={`w-full max-w-lg rounded-2xl shadow-2xl border overflow-hidden p-6 transition-all transform animate-in zoom-in-95 duration-200 ${
              isLight 
                ? 'bg-white border-slate-200 text-slate-900' 
                : 'bg-slate-900 border-slate-700 text-white'
            }`}
            onClick={e => e.stopPropagation()}
          >
            {/* Modal Header */}
            <div className="flex items-center justify-between pb-4 border-b border-slate-800">
              <div className="flex items-center space-x-2.5">
                <div className="p-2 rounded-xl bg-slate-800 border border-slate-700">
                  {getNotificationIcon(selectedNotification.type)}
                </div>
                <div>
                  <span className={`inline-block px-2.5 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider border ${getNotificationBadgeColor(selectedNotification.type)}`}>
                    {selectedNotification.type.replace(/_/g, ' ')}
                  </span>
                  <div className="flex items-center space-x-1 text-[11px] text-slate-400 mt-1 font-mono">
                    <Clock className="w-3 h-3" />
                    <span>{new Date(selectedNotification.created_at).toLocaleString([], { dateStyle: 'medium', timeStyle: 'short' })}</span>
                  </div>
                </div>
              </div>

              <button
                id="close-notification-modal-btn"
                onClick={() => setSelectedNotification(null)}
                className="p-1.5 rounded-xl text-slate-400 hover:text-white hover:bg-slate-800 transition cursor-pointer"
                title="Close"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            {/* Modal Body */}
            <div className="py-5 space-y-4">
              <div>
                <h3 className="text-lg font-bold tracking-tight text-teal-400">
                  {selectedNotification.title}
                </h3>
                <p className="mt-2 text-sm leading-relaxed text-slate-300">
                  {selectedNotification.message}
                </p>
              </div>

              {/* Status Row */}
              <div className="flex items-center justify-between p-3 rounded-xl bg-slate-800/50 border border-slate-800 text-xs">
                <div className="flex items-center space-x-2">
                  <span className="text-slate-400">Status:</span>
                  <span className={`font-semibold flex items-center space-x-1 ${selectedNotification.is_read ? 'text-teal-400' : 'text-amber-400'}`}>
                    {selectedNotification.is_read ? (
                      <>
                        <CheckCircle className="w-3.5 h-3.5" />
                        <span>Read</span>
                      </>
                    ) : (
                      <>
                        <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
                        <span>Unread</span>
                      </>
                    )}
                  </span>
                </div>

                <div className="flex items-center space-x-2">
                  <button
                    onClick={() => {
                      toggleNotificationRead(selectedNotification.id);
                      setSelectedNotification(prev => prev ? { ...prev, is_read: !prev.is_read } : null);
                    }}
                    className="px-2.5 py-1 rounded-lg bg-slate-800 hover:bg-slate-700 text-slate-300 text-[11px] font-medium transition cursor-pointer"
                  >
                    Mark as {selectedNotification.is_read ? 'Unread' : 'Read'}
                  </button>
                  <button
                    onClick={() => {
                      deleteNotification(selectedNotification.id);
                      setSelectedNotification(null);
                    }}
                    className="p-1 rounded-lg text-rose-400 hover:bg-rose-500/10 transition cursor-pointer"
                    title="Delete Notification"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                </div>
              </div>
            </div>

            {/* Modal Footer / Direct Action */}
            <div className="pt-4 border-t border-slate-800 flex items-center justify-between gap-3">
              <button
                onClick={() => setSelectedNotification(null)}
                className="px-4 py-2 rounded-xl text-xs font-semibold text-slate-400 hover:text-white hover:bg-slate-800 transition cursor-pointer"
              >
                Dismiss
              </button>

              {currentUser?.role === 'Learner' && (
                <button
                  id="notification-action-cta-btn"
                  onClick={() => handleActionClick(getNotificationAction(selectedNotification).page)}
                  className="px-5 py-2.5 rounded-xl bg-teal-500 hover:bg-teal-400 text-slate-950 text-xs font-bold shadow-lg shadow-teal-500/20 flex items-center space-x-2 transition transform active:scale-95 cursor-pointer"
                >
                  <span>{getNotificationAction(selectedNotification).label}</span>
                  <ExternalLink className="w-3.5 h-3.5" />
                </button>
              )}
            </div>
          </div>
        </div>
      )}
    </>
  );
};
