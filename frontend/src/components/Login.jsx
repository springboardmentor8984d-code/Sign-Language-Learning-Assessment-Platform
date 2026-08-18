import React, { useState } from 'react';
import { GraduationCap, AlertCircle, Sun, Moon, ArrowLeft, Users, BookOpen, ShieldCheck, Eye } from 'lucide-react';

const DEMO_ACCOUNTS = {
  'learner@signlingo.com': {
    password: 'Password123!',
    role: 'Learner',
    name: 'Alex Learner',
    icon: GraduationCap,
    label: 'Learner',
    summary: 'Enrolled courses, saved progress, certificates, and camera gesture quizzes.',
    data: '3 enrollments, quiz history, learner notifications'
  },
  'instructor@signlingo.com': {
    password: 'Password123!',
    role: 'Instructor',
    name: 'Prof. Sarah Jenkins',
    icon: Users,
    label: 'Instructor',
    summary: 'Class roster, student progress analytics, and instructor-authored courses.',
    data: '4 learners, 1 approved course, classroom metrics'
  },
  'trainer@signlingo.com': {
    password: 'Password123!',
    role: 'Trainer',
    name: 'Taylor Reed',
    icon: Eye,
    label: 'Trainer',
    summary: 'Accessibility settings, certification tracking, and adapted course submissions.',
    data: 'Accommodation stats, pending adapted course'
  },
  'admin@signlingo.com': {
    password: 'Password123!',
    role: 'Admin',
    name: 'System Administrator',
    icon: ShieldCheck,
    label: 'Admin',
    summary: 'Course approval registry, platform health, and full curriculum control.',
    data: 'Approved + pending courses, system metrics'
  },
};

export default function Login({ onNavigate, onLoginSuccess, isDarkMode, onToggleTheme }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    setError('');

    const trimmedEmail = email.trim().toLowerCase();

    if (!trimmedEmail || !password) {
      setError('Please fill in all credentials.');
      return;
    }

    const formData = new URLSearchParams();
    formData.append('username', trimmedEmail);
    formData.append('password', password);

    fetch('http://localhost:8000/api/v1/auth/token', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/x-www-form-urlencoded',
      },
      body: formData.toString()
    })
    .then(async res => {
      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || 'Incorrect email or password. Please try again.');
      }
      return res.json();
    })
    .then(data => {
      localStorage.setItem('auth_token', data.access_token);
      localStorage.setItem('user_id', data.user_id);
      localStorage.setItem('user_role', data.role);
      localStorage.setItem('user_name', data.name);
      onLoginSuccess();
    })
    .catch(err => {
      setError(err.message || 'Login failed. Verify backend connectivity.');
    });
  };

  const handleQuickLogin = (demoEmail) => {
    const account = DEMO_ACCOUNTS[demoEmail];
    
    let mockUserId = '4';
    if (account.role === 'Admin') mockUserId = '1';
    else if (account.role === 'Instructor') mockUserId = '2';
    else if (account.role === 'Trainer') mockUserId = '3';

    // Store auth info in localStorage to bypass backend auth
    localStorage.setItem('auth_token', 'mock_token_' + account.role.toLowerCase());
    localStorage.setItem('user_id', mockUserId);
    localStorage.setItem('user_role', account.role);
    localStorage.setItem('user_name', account.name);
    localStorage.setItem('user_email', demoEmail);
    localStorage.setItem('is_mock_login', 'true');

    // Seed mock data for the learner role
    if (account.role === 'Learner') {
      const mockEnrollments = [
        { course_id: 1, progress_percent: 100, is_completed: true, completed_at: new Date(Date.now() - 86400000).toISOString() },
        { course_id: 2, progress_percent: 60, is_completed: false },
        { course_id: 3, progress_percent: 0, is_completed: false }
      ];
      localStorage.setItem(`learner_enrollments_${mockUserId}`, JSON.stringify(mockEnrollments));
      localStorage.setItem(`course_progress_${mockUserId}_1`, '100');
      localStorage.setItem(`course_progress_${mockUserId}_2`, '60');
      localStorage.setItem(`course_progress_${mockUserId}_3`, '0');
    }

    onLoginSuccess();
  };

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex flex-col justify-center items-center py-12 px-4 text-slate-800 dark:text-slate-100 transition-colors duration-300 relative">
      
      {/* Top Header Bar with Home & Theme Switcher */}
      <div className="absolute top-6 left-6 right-6 flex justify-between items-center max-w-4xl mx-auto">
        <button
          type="button"
          onClick={() => onNavigate('landing')}
          className="flex items-center gap-1.5 text-slate-600 dark:text-slate-300 hover:text-indigo-600 dark:hover:text-indigo-400 font-semibold text-xs transition"
        >
          <ArrowLeft className="w-4 h-4" /> Back to Home
        </button>

        <button
          type="button"
          onClick={onToggleTheme}
          className="p-2 text-slate-500 dark:text-slate-400 hover:text-indigo-600 dark:hover:text-amber-400 rounded-full hover:bg-slate-200 dark:hover:bg-slate-800 transition focus:outline-none"
          title={isDarkMode ? "Switch to Light Mode" : "Switch to Dark Mode"}
        >
          {isDarkMode ? (
            <Sun className="h-5 w-5 text-amber-400 animate-pulse" />
          ) : (
            <Moon className="h-5 w-5 text-indigo-600" />
          )}
        </button>
      </div>

      <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 p-8 rounded-2xl w-full max-w-3xl shadow-lg shadow-indigo-500/5 transition-colors duration-300">
        <div className="flex flex-col items-center mb-6">
          <div className="p-3 bg-indigo-50 dark:bg-indigo-950/60 rounded-xl mb-3 text-indigo-600 dark:text-indigo-400">
            <GraduationCap className="h-10 w-10" />
          </div>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Log In to SignLingo AI</h2>
          <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">Welcome back to your learning space</p>
        </div>

        {error && (
          <div className="bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-700 dark:text-rose-300 p-3.5 rounded-xl mb-5 text-sm flex items-start space-x-2.5 shadow-sm animate-fade-in">
            <AlertCircle className="w-5 h-5 text-rose-600 dark:text-rose-400 shrink-0 mt-0.5" />
            <div className="flex-1 font-medium">{error}</div>
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4 max-w-md mx-auto">
          <div>
            <label className="block text-sm font-semibold text-slate-700 dark:text-slate-300 mb-1">Email Address</label>
            <input 
              type="email" 
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl py-2.5 px-3.5 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500 transition"
              placeholder="you@example.com"
            />
          </div>
          <div>
            <label className="block text-sm font-semibold text-slate-700 dark:text-slate-300 mb-1">Password</label>
            <input 
              type="password" 
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl py-2.5 px-3.5 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500 transition"
              placeholder="••••••••"
            />
          </div>
          <button type="submit" className="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-semibold py-3 rounded-xl transition shadow-sm hover:shadow-md">
            Sign In
          </button>
        </form>

        {/* Demo Quick Logins */}
        <div className="mt-6 border-t border-slate-100 dark:border-slate-800 pt-4">
          <div className="flex items-center justify-between gap-3 mb-3">
            <div>
              <p className="text-xs font-bold text-slate-400 dark:text-slate-500 uppercase tracking-wider">Quick Role Pre-sets for Testing</p>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Each preset opens a complete mock workspace with matching courses, quizzes, learners, and alerts.</p>
            </div>
            <BookOpen className="w-5 h-5 text-indigo-500 shrink-0" />
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            {Object.entries(DEMO_ACCOUNTS).map(([demoEmail, account]) => {
              const Icon = account.icon;
              const isSelected = email.trim().toLowerCase() === demoEmail;
              return (
                <button
                  key={demoEmail}
                  type="button"
                  onClick={() => handleQuickLogin(demoEmail)}
                  className={`p-3 rounded-xl border text-left transition-all ${
                    isSelected
                      ? 'bg-indigo-50 dark:bg-indigo-950/60 border-indigo-300 dark:border-indigo-700 shadow-sm'
                      : 'bg-slate-50 dark:bg-slate-800 hover:bg-white dark:hover:bg-slate-800/80 border-slate-200 dark:border-slate-700 hover:border-indigo-300 dark:hover:border-indigo-700'
                  }`}
                >
                  <div className="flex items-center gap-2 mb-2">
                    <span className={`p-1.5 rounded-lg ${isSelected ? 'bg-indigo-600 text-white' : 'bg-white dark:bg-slate-900 text-indigo-600 dark:text-indigo-400'}`}>
                      <Icon className="w-4 h-4" />
                    </span>
                    <div>
                      <p className="font-extrabold text-slate-900 dark:text-white">{account.label}</p>
                      <p className="text-[11px] font-semibold text-slate-500 dark:text-slate-400">{account.name}</p>
                    </div>
                  </div>
                  <p className="text-slate-600 dark:text-slate-300 leading-snug">{account.summary}</p>
                  <p className="mt-2 text-[11px] font-bold text-indigo-700 dark:text-indigo-300">{account.data}</p>
                </button>
              );
            })}
          </div>
        </div>

        <p className="mt-6 text-sm text-slate-600 dark:text-slate-400 text-center">
          Don't have an account?{' '}
          <button onClick={() => onNavigate('register')} className="text-indigo-600 dark:text-indigo-400 hover:text-indigo-700 font-bold transition">
            Sign Up
          </button>
        </p>
      </div>
    </div>
  );
}
