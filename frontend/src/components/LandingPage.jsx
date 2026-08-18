import React from 'react';
import { Camera, BookOpen, GraduationCap, ShieldCheck, Sun, Moon, Volume2, Award, Zap, Users, Sparkles, FileText } from 'lucide-react';

export default function LandingPage({ onNavigate, isDarkMode, onToggleTheme }) {
  return (
    <div className="relative min-h-screen bg-gradient-to-b from-blue-50/40 via-white to-slate-50 dark:from-slate-950 dark:via-slate-900 dark:to-slate-950 text-slate-800 dark:text-slate-100 flex flex-col justify-between overflow-hidden transition-colors duration-300">
      {/* Background decorative blobs */}
      <div className="absolute top-[-10%] left-[-10%] w-[50%] h-[50%] bg-gradient-to-tr from-indigo-200/20 to-blue-200/20 dark:from-indigo-900/20 dark:to-blue-900/20 rounded-full blur-3xl pointer-events-none -z-10"></div>
      <div className="absolute bottom-[-10%] right-[-10%] w-[50%] h-[50%] bg-gradient-to-tr from-blue-200/10 to-indigo-100/20 dark:from-blue-900/20 dark:to-indigo-900/20 rounded-full blur-3xl pointer-events-none -z-10"></div>

      {/* Header */}
      <header className="sticky top-4 z-50 max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 mt-4 w-full">
        <div className="bg-white/80 dark:bg-slate-900/80 backdrop-blur-md border border-slate-200/60 dark:border-slate-800 py-3.5 px-6 rounded-2xl flex justify-between items-center shadow-sm shadow-indigo-500/5 transition-colors duration-300">
          <div className="flex items-center space-x-3">
            <span className="text-xl font-extrabold tracking-tight bg-gradient-to-r from-indigo-600 to-violet-600 dark:from-indigo-400 dark:to-violet-400 bg-clip-text text-transparent">SignLingo AI</span>
          </div>
          <div className="flex items-center space-x-3 sm:space-x-4">
            {/* Theme Switcher Sun/Moon Button */}
            <button
              type="button"
              onClick={onToggleTheme}
              className="p-2 text-slate-500 dark:text-slate-400 hover:text-indigo-600 dark:hover:text-amber-400 rounded-full hover:bg-slate-100 dark:hover:bg-slate-800 transition duration-150 focus:outline-none"
              title={isDarkMode ? "Switch to Light Mode" : "Switch to Dark Mode"}
            >
              {isDarkMode ? (
                <Sun className="h-5 w-5 text-amber-400 animate-pulse" />
              ) : (
                <Moon className="h-5 w-5 text-indigo-600" />
              )}
            </button>

            <button onClick={() => onNavigate('login')} className="text-slate-600 dark:text-slate-300 hover:text-indigo-600 dark:hover:text-indigo-400 px-3 py-2 text-sm font-medium transition">
              Log In
            </button>
            <button onClick={() => onNavigate('register')} className="bg-indigo-600 hover:bg-indigo-700 text-white px-4 py-2 rounded-lg text-sm font-medium transition shadow-sm hover:shadow-md">
              Register
            </button>
          </div>
        </div>
      </header>

      {/* Hero Section */}
      <main className="max-w-7xl mx-auto px-6 py-16 flex-grow flex flex-col justify-center items-center text-center">
        <div className="inline-flex items-center space-x-2 bg-indigo-50 dark:bg-indigo-950/60 border border-indigo-100 dark:border-indigo-800 rounded-full px-4 py-1.5 mb-6">
          <span className="w-2.5 h-2.5 bg-indigo-600 dark:bg-indigo-400 rounded-full animate-pulse"></span>
          <span className="text-xs font-semibold text-indigo-800 dark:text-indigo-300">AI Landmark Tracking & Spoken Feedback Active</span>
        </div>
        <h1 className="text-4xl md:text-6xl font-extrabold tracking-tight max-w-3xl leading-tight text-slate-900 dark:text-white">
          Master American Sign Language with <span className="bg-gradient-to-r from-indigo-600 to-violet-600 dark:from-indigo-400 dark:to-violet-400 bg-clip-text text-transparent">Real-Time AI Feedback</span>
        </h1>
        <p className="mt-6 text-lg text-slate-600 dark:text-slate-300 max-w-2xl">
          Learn standard ASL manual shapes, full A-Z letter packs, dynamic words, and interactive quizzes with spoken voice coaching, automatic progression, and verified diplomas.
        </p>
        <div className="mt-10 flex space-x-4">
          <button onClick={() => onNavigate('register')} className="bg-indigo-600 hover:bg-indigo-700 text-white px-8 py-3 rounded-lg font-semibold text-base transition shadow-lg shadow-indigo-500/10 hover:shadow-indigo-500/20">
            Get Started Free
          </button>
          <button onClick={() => onNavigate('login')} className="border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 hover:bg-slate-50 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-200 px-8 py-3 rounded-lg font-semibold text-base transition shadow-sm">
            Quick Demo Login
          </button>
        </div>

        {/* Updated Project Capabilities Grid (4 Feature Cards) */}
        <div className="mt-20 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 w-full max-w-6xl">
          
          {/* Card 1: Real-Time Recognition & Human Voice Coach */}
          <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm hover:shadow-md transition-all duration-200 text-left space-y-3">
            <div className="h-12 w-12 bg-indigo-50 dark:bg-indigo-950/60 rounded-xl flex items-center justify-center text-indigo-600 dark:text-indigo-400">
              <Camera className="h-6 w-6" />
            </div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Real-Time AI & Voice Coach</h3>
            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              MediaPipe 3D landmark tracking paired with a warm Web Speech API AI voice coach speaking corrective hints out loud in real time.
            </p>
          </div>

          {/* Card 2: Interactive A-Z Course & Auto-Advancement */}
          <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm hover:shadow-md transition-all duration-200 text-left space-y-3">
            <div className="h-12 w-12 bg-emerald-50 dark:bg-emerald-950/60 rounded-xl flex items-center justify-center text-emerald-600 dark:text-emerald-400">
              <Zap className="h-6 w-6" />
            </div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">A-Z Interactive Auto-Advance</h3>
            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Full 26-letter ASL master pack with embedded live camera studio. Automatically advances to the next sign upon holding 80%+ accuracy.
            </p>
          </div>

          {/* Card 3: Verified Diplomas & Reports Export */}
          <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm hover:shadow-md transition-all duration-200 text-left space-y-3">
            <div className="h-12 w-12 bg-amber-50 dark:bg-amber-950/60 rounded-xl flex items-center justify-center text-amber-600 dark:text-amber-400">
              <Award className="h-6 w-6" />
            </div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Verified Diplomas & Reports</h3>
            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Cream-and-gold framed Certificate of Completion with particle confetti, ReportLab PDF downloads, and classroom CSV roster exports.
            </p>
          </div>

          {/* Card 4: Role-Based Portals & Quiz Builder */}
          <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm hover:shadow-md transition-all duration-200 text-left space-y-3">
            <div className="h-12 w-12 bg-violet-50 dark:bg-violet-950/60 rounded-xl flex items-center justify-center text-violet-600 dark:text-violet-400">
              <Users className="h-6 w-6" />
            </div>
            <h3 className="text-base font-bold text-slate-900 dark:text-white">Multi-Role Portals & Quizzes</h3>
            <p className="text-xs text-slate-600 dark:text-slate-400 leading-relaxed">
              Tailored workspaces for Learners, Instructors, Accessibility Trainers, and Admins featuring custom quiz creation and streak alerts.
            </p>
          </div>

        </div>
      </main>

      {/* Footer */}
      <footer className="border-t border-slate-200 dark:border-slate-800 py-6 text-center text-sm text-slate-500 dark:text-slate-400 bg-white dark:bg-slate-900 transition-colors duration-300">
        <p>&copy; 2026 SignLingo AI Inc. All rights reserved.</p>
      </footer>
    </div>
  );
}
