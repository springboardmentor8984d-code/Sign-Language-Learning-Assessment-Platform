import React, { useState } from 'react';
import { AuthProvider, useAuth } from './context/AuthContext';
import { LightingProvider, useLighting } from './context/LightingContext';
import { Navbar } from './components/Navbar';
import { AuthModal } from './components/AuthModal';
import { HomePage } from './components/HomePage';
import { LearnerDashboard } from './pages/LearnerDashboard';
import { CoursesPage } from './pages/CoursesPage';
import { PracticeStudio } from './pages/PracticeStudio';
import { CertificationsPage } from './pages/CertificationsPage';
import { ReportsPage } from './pages/ReportsPage';
import { InstructorDashboard } from './pages/InstructorDashboard';
import { TrainerDashboard } from './pages/TrainerDashboard';
import { AdminDashboard } from './pages/AdminDashboard';
import { Sign } from './types';
import { INITIAL_COURSES } from './services/api';
import { Hand, Sparkles, UserPlus, LogIn, Award, Activity, ShieldCheck, Play, ArrowRight } from 'lucide-react';

function AppContent() {
  const { currentUser, isAuthenticated, openAuthModal } = useAuth();
  const { theme } = useLighting();
  const [currentPage, setCurrentPage] = useState<string>('home');
  const [selectedSign, setSelectedSign] = useState<Sign | null>(INITIAL_COURSES[0].modules[0].lessons[0].signs[0]);

  // Handle auto-routing and strict role locking
  React.useEffect(() => {
    if (!isAuthenticated || !currentUser) {
      setCurrentPage('home');
    } else {
      const role = currentUser.role;
      if (role === 'Instructor') {
        setCurrentPage('instructor');
      } else if (role === 'Accessibility Trainer' || (role as string) === 'Trainer') {
        setCurrentPage('trainer');
      } else if (role === 'Administrator') {
        setCurrentPage('admin');
      } else {
        // Learner role
        if (!['dashboard', 'courses', 'practice', 'certifications', 'reports'].includes(currentPage)) {
          setCurrentPage('dashboard');
        }
      }
    }
  }, [isAuthenticated, currentUser?.role]);

  const handleNavigate = (page: string) => {
    if (!isAuthenticated || !currentUser) {
      setCurrentPage('home');
      return;
    }

    const role = currentUser.role;

    if (role === 'Instructor') {
      setCurrentPage('instructor');
    } else if (role === 'Accessibility Trainer' || (role as string) === 'Trainer') {
      setCurrentPage('trainer');
    } else if (role === 'Administrator') {
      setCurrentPage('admin');
    } else {
      // Learner can navigate within Learner pages
      if (['dashboard', 'courses', 'practice', 'certifications', 'reports'].includes(page)) {
        setCurrentPage(page);
      } else {
        setCurrentPage('dashboard');
      }
    }
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleSelectSign = (sign: Sign) => {
    setSelectedSign(sign);
  };

  const isLight = theme === 'light';
  const isAmoled = theme === 'amoled';

  return (
    <div className={`min-h-screen flex flex-col font-sans selection:bg-teal-500 selection:text-slate-950 transition-colors duration-200 ${
      isLight 
        ? 'bg-slate-50 text-slate-900' 
        : isAmoled 
          ? 'bg-black text-white' 
          : 'bg-slate-950 text-slate-100'
    }`}>
      
      {/* Main Header */}
      <Navbar currentPage={currentPage} onNavigate={handleNavigate} />

      {/* Page Viewport with Strict Role-Based Content Guard */}
      <main className="flex-1 pb-16">
        {!isAuthenticated ? (
          <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
            <HomePage onNavigate={handleNavigate} />
          </div>
        ) : (
          /* Authenticated Role Guarded Views */
          <>
            {/* 1. Learner Role Pages */}
            {currentUser?.role === 'Learner' && (
              <>
                {currentPage === 'dashboard' && <LearnerDashboard onNavigate={handleNavigate} onSelectSign={handleSelectSign} />}
                {currentPage === 'courses' && <CoursesPage onSelectSign={handleSelectSign} onNavigate={handleNavigate} />}
                {currentPage === 'practice' && <PracticeStudio selectedSign={selectedSign} onSelectSign={handleSelectSign} onNavigate={handleNavigate} />}
                {currentPage === 'certifications' && <CertificationsPage onNavigate={handleNavigate} />}
                {currentPage === 'reports' && <ReportsPage />}
              </>
            )}

            {/* 2. Instructor Role Portal */}
            {currentUser?.role === 'Instructor' && (
              <InstructorDashboard />
            )}

            {/* 3. Accessibility Trainer Role Portal */}
            {(currentUser?.role === 'Accessibility Trainer' || (currentUser?.role as string) === 'Trainer') && (
              <TrainerDashboard />
            )}

            {/* 4. Administrator Role Portal */}
            {currentUser?.role === 'Administrator' && (
              <AdminDashboard />
            )}
          </>
        )}
      </main>

      {/* Authentication Modal (Login & Registration) */}
      <AuthModal />

      {/* Footer */}
      <footer className={`border-t py-6 text-center text-xs ${
        isLight 
          ? 'border-slate-200 bg-white text-slate-500' 
          : 'border-slate-900 bg-slate-950/80 text-slate-500'
      }`}>
        <div className="max-w-7xl mx-auto px-4 flex flex-col sm:flex-row items-center justify-center gap-2">
          <span>SLLAP • Sign Language Learning & Assessment Platform</span>
        </div>
      </footer>

    </div>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <LightingProvider>
        <AppContent />
      </LightingProvider>
    </AuthProvider>
  );
}
