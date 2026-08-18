import React, { useState, useEffect } from 'react';
import { CameraFeed } from './CameraFeed';
import { LearnerDashboard } from '../pages/LearnerDashboard';
import { InstructorPortal } from '../pages/InstructorPortal';
import { AccessibilityTrainer } from '../pages/AccessibilityTrainer';
import { AdminDashboard } from '../pages/AdminDashboard';
import { NotificationCenter } from './NotificationCenter';
import { RoleProfileSettings } from './RoleProfileSettings';

import { 
  LayoutDashboard, 
  BookOpen, 
  Camera, 
  Settings, 
  LogOut, 
  User, 
  Menu,
  X,
  Target,
  Award,
  BookMarked,
  Users,
  Eye,
  ShieldCheck,
  Sun,
  Moon
} from 'lucide-react';

export default function DashboardLayout({ onLogout }) {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  
  // Dark Mode Theme State
  const [isDarkMode, setIsDarkMode] = useState(() => {
    return localStorage.getItem('app_theme') === 'dark';
  });

  useEffect(() => {
    if (isDarkMode) {
      document.documentElement.classList.add('dark');
      localStorage.setItem('app_theme', 'dark');
    } else {
      document.documentElement.classList.remove('dark');
      localStorage.setItem('app_theme', 'light');
    }
  }, [isDarkMode]);

  const toggleTheme = () => {
    setIsDarkMode(prev => !prev);
  };
  
  const userRole = localStorage.getItem('user_role') || 'Learner';
  const userId = localStorage.getItem('user_id') || '1';
  const savedName = localStorage.getItem('user_name') || 'Alex Morgan';
  const nameParts = savedName.split(' ');

  const getInitialTab = (role) => {
    if (role === 'Instructor') return 'instructor';
    if (role === 'Trainer' || role === 'Accessibility Trainer') return 'trainer';
    if (role === 'Admin') return 'admin';
    return 'dashboard';
  };

  const [activeTab, setActiveTab] = useState(getInitialTab(userRole));
  const [selectedSign, setSelectedSign] = useState('A');

  const getNavigationForRole = (role) => {
    if (role === 'Instructor') {
      return [
        { name: 'Instructor Portal', icon: Users, id: 'instructor' },
        { name: 'Practice Sandbox', icon: Camera, id: 'sandbox' },
        { name: 'Profile Settings', icon: User, id: 'profile' },
      ];
    }
    if (role === 'Trainer' || role === 'Accessibility Trainer') {
      return [
        { name: 'Accessibility Trainer', icon: Eye, id: 'trainer' },
        { name: 'Practice Sandbox', icon: Camera, id: 'sandbox' },
        { name: 'Profile Settings', icon: User, id: 'profile' },
      ];
    }
    if (role === 'Admin') {
      return [
        { name: 'Admin Portal', icon: ShieldCheck, id: 'admin' },
        { name: 'Learner Dashboard', icon: LayoutDashboard, id: 'dashboard' },
        { name: 'Instructor Portal', icon: Users, id: 'instructor' },
        { name: 'Accessibility Trainer', icon: Eye, id: 'trainer' },
        { name: 'Practice Sandbox', icon: Camera, id: 'sandbox' },
        { name: 'Profile Settings', icon: User, id: 'profile' },
      ];
    }
    // Default: Learner
    return [
      { name: 'Learner Dashboard', icon: LayoutDashboard, id: 'dashboard' },
      { name: 'Practice Sandbox', icon: Camera, id: 'sandbox' },
      { name: 'Profile Settings', icon: User, id: 'profile' },
    ];
  };

  const navigation = getNavigationForRole(userRole);

  const handleJumpToSandbox = (sign) => {
    if (sign) setSelectedSign(sign);
    setActiveTab('sandbox');
  };

  return (
    <div className="min-h-screen bg-slate-50 dark:bg-[#0b0f19] flex text-slate-800 dark:text-slate-100 font-sans transition-colors duration-300">
      
      {/* Sidebar for Desktop */}
      <aside className="hidden md:flex flex-col w-64 bg-slate-50 dark:bg-slate-900/90 border-r border-slate-200/80 dark:border-slate-800 p-4 shrink-0 transition-colors duration-300">
        <div className="flex items-center space-x-2 px-2 py-4 mb-6">
          <div className="p-1.5 bg-indigo-100 dark:bg-indigo-950/60 rounded-lg text-indigo-600 dark:text-indigo-400">
            <Camera className="h-6 w-6" />
          </div>
          <span className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">SignLingo AI</span>
        </div>
        
        <nav className="flex-1 space-y-1">
          {navigation.map((item) => {
            const Icon = item.icon;
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                onClick={() => setActiveTab(item.id)}
                className={`w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl text-sm font-medium transition-all duration-200 relative ${
                  isActive 
                    ? 'bg-white dark:bg-slate-800 text-indigo-600 dark:text-indigo-400 font-semibold shadow-sm border border-slate-200/40 dark:border-slate-700' 
                    : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800/60 hover:text-slate-900 dark:hover:text-white'
                }`}
              >
                {isActive && (
                  <span className="absolute left-0 top-1/4 bottom-1/4 w-1 bg-indigo-600 dark:bg-indigo-400 rounded-r-md"></span>
                )}
                <Icon className={`h-5 w-5 ${isActive ? 'text-indigo-600 dark:text-indigo-400' : 'text-slate-500 dark:text-slate-400'}`} />
                <span>{item.name}</span>
              </button>
            );
          })}
        </nav>

        <div className="border-t border-slate-200 dark:border-slate-800 pt-4">
          <button 
            onClick={onLogout}
            className="w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl text-sm font-medium text-rose-600 dark:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-950/30 hover:text-rose-700 dark:hover:text-rose-300 transition-all"
          >
            <LogOut className="h-5 w-5" />
            <span>Sign Out</span>
          </button>
        </div>
      </aside>

      {/* Mobile Sidebar overlay */}
      {sidebarOpen && (
        <div className="fixed inset-0 z-40 flex md:hidden bg-slate-900/60 backdrop-blur-sm">
          <aside className="w-64 bg-white dark:bg-slate-900 border-r border-slate-200 dark:border-slate-800 p-4 flex flex-col">
            <div className="flex items-center justify-between px-2 py-4 mb-6">
              <span className="text-xl font-bold tracking-tight text-slate-900 dark:text-white">SignLingo AI</span>
              <button onClick={() => setSidebarOpen(false)} className="text-slate-500 hover:text-slate-900 dark:hover:text-white">
                <X className="h-6 w-6" />
              </button>
            </div>
            <nav className="flex-1 space-y-1">
              {navigation.map((item) => {
                const Icon = item.icon;
                const isActive = activeTab === item.id;
                return (
                  <button
                    key={item.id}
                    onClick={() => {
                      setActiveTab(item.id);
                      setSidebarOpen(false);
                    }}
                    className={`w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl text-sm font-medium ${
                      isActive 
                        ? 'bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 font-semibold' 
                        : 'text-slate-600 dark:text-slate-400 hover:bg-slate-100 dark:hover:bg-slate-800 hover:text-slate-900 dark:hover:text-white'
                    }`}
                  >
                    <Icon className="h-5 w-5" />
                    <span>{item.name}</span>
                  </button>
                );
              })}
            </nav>
            <div className="border-t border-slate-200 dark:border-slate-800 pt-4">
              <button 
                onClick={onLogout}
                className="w-full flex items-center space-x-3 px-3 py-2.5 rounded-xl text-sm font-medium text-rose-600 dark:text-rose-400 hover:bg-rose-50 dark:hover:bg-rose-950/30 transition"
              >
                <LogOut className="h-5 w-5" />
                <span>Sign Out</span>
              </button>
            </div>
          </aside>
        </div>
      )}

      {/* Main Content Area */}
      <div className="flex-grow flex flex-col min-w-0 bg-slate-50 dark:bg-[#0b0f19] transition-colors duration-300">
        
        {/* Navbar */}
        <header className="h-16 border-b border-slate-200/80 dark:border-slate-800 bg-white/70 dark:bg-slate-900/80 backdrop-blur-md flex items-center justify-between px-4 md:px-8 sticky top-0 z-30 transition-colors duration-300">
          <div className="flex items-center">
            <button 
              onClick={() => setSidebarOpen(true)}
              className="md:hidden text-slate-500 hover:text-slate-900 dark:hover:text-white mr-4"
            >
              <Menu className="h-6 w-6" />
            </button>
            <h1 className="text-lg font-semibold text-slate-800 dark:text-slate-100 capitalize">
              {navigation.find(n => n.id === activeTab)?.name || activeTab}
            </h1>
          </div>
          <div className="flex items-center space-x-3 sm:space-x-4">
            
            {/* Theme Toggle Button (Sun/Moon) */}
            <button
              type="button"
              onClick={toggleTheme}
              className="p-2 text-slate-500 dark:text-slate-400 hover:text-indigo-600 dark:hover:text-amber-400 rounded-full hover:bg-slate-100 dark:hover:bg-slate-800 transition duration-150 focus:outline-none"
              title={isDarkMode ? "Switch to Light Mode" : "Switch to Dark Mode"}
            >
              {isDarkMode ? (
                <Sun className="h-5 w-5 text-amber-400 animate-pulse" />
              ) : (
                <Moon className="h-5 w-5 text-indigo-600" />
              )}
            </button>

            {/* Live Notification Center Dropdown */}
            <NotificationCenter onNavigateToSandbox={handleJumpToSandbox} userRole={userRole} userId={userId} />

            <div className="flex items-center space-x-3">
              <span className="px-2.5 py-1 bg-indigo-50 dark:bg-indigo-950/60 border border-indigo-200 dark:border-indigo-800/60 text-indigo-700 dark:text-indigo-300 rounded-full text-xs font-bold uppercase tracking-wider">
                {userRole}
              </span>
              <div className="flex items-center space-x-2">
                <div className="h-8 w-8 bg-gradient-to-tr from-indigo-600 to-violet-600 rounded-full flex items-center justify-center font-bold text-white shadow-sm text-sm">
                  {nameParts[0]?.[0] || 'U'}
                </div>
                <span className="hidden sm:inline text-sm font-semibold text-slate-800 dark:text-slate-200">{savedName}</span>
              </div>
            </div>
          </div>
        </header>

        {/* Content Shell */}
        <main className="flex-grow p-4 md:p-8 max-w-5xl w-full mx-auto">
          {activeTab === 'profile' ? (
            <RoleProfileSettings userRole={userRole} />
          ) : activeTab === 'sandbox' ? (
            <div className="space-y-6">
              <div>
                <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Practice Sandbox</h2>
                <p className="text-slate-500 dark:text-slate-400 text-sm mt-0.5">Practice ASL letters and words with real-time AI skeleton overlays and accuracy metrics.</p>
              </div>

              <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
                {/* Left Card: Reference & Instructions */}
                <div className="lg:col-span-1 bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-2xl p-6 shadow-sm hover:shadow-md transition-all duration-200 space-y-6">
                  <div>
                    <h3 className="text-lg font-bold text-slate-900 dark:text-white">Reference Guidelines</h3>
                    <p className="text-slate-500 dark:text-slate-400 text-xs mt-0.5">Select a target sign and align your movements.</p>
                  </div>

                  <div>
                    <label className="block text-sm font-semibold text-slate-700 dark:text-slate-300 mb-2">Select Sign to Practice</label>
                    <select 
                      value={selectedSign}
                      onChange={(e) => setSelectedSign(e.target.value)}
                      className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl py-2.5 px-3.5 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500 transition text-sm font-medium"
                    >
                      <optgroup label="Alphabet (Static)" className="dark:bg-slate-800">
                        {['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z'].map(l => (
                          <option key={l} value={l}>Letter {l}</option>
                        ))}
                      </optgroup>

                      <optgroup label="Words (Dynamic)" className="dark:bg-slate-800">
                        {['drink', 'help', 'no', 'yes', 'eat', 'friend', 'happy', 'more', 'please', 'sad', 'sorry', 'hello', 'goodbye'].map(w => (
                          <option key={w} value={w}>{w.charAt(0).toUpperCase() + w.slice(1)}</option>
                        ))}
                      </optgroup>
                    </select>
                  </div>

                  <div className="border-t border-slate-100 dark:border-slate-800 pt-4 space-y-3">
                    <div className="flex items-center justify-between">
                      <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Visual Guide</h4>
                      {selectedSign.length > 1 && (
                        <span className="text-[10px] font-extrabold uppercase tracking-wider px-2 py-0.5 bg-violet-100 dark:bg-violet-950 text-violet-700 dark:text-violet-300 rounded-md flex items-center gap-1">
                          ➜ Motion Sign
                        </span>
                      )}
                    </div>
                    <div className="aspect-[4/3] w-full bg-slate-50 dark:bg-slate-800 border border-slate-200/80 dark:border-slate-700 rounded-xl flex flex-col items-center justify-center overflow-hidden p-2 relative">
                      {selectedSign.length > 1 ? (
                        /* Dynamic word image */
                        <img
                          key={selectedSign}
                          src={`/signs/dynamic/${selectedSign.toLowerCase()}.png`}
                          alt={`ASL Dynamic Sign: ${selectedSign}`}
                          className="h-full w-full object-contain drop-shadow-sm"
                          onError={(e) => {
                            e.currentTarget.style.display = 'none';
                            e.currentTarget.nextSibling.style.display = 'flex';
                          }}
                        />
                      ) : (
                        /* Static letter image */
                        <img
                          key={selectedSign}
                          src={`/signs/${selectedSign.toUpperCase()}.png`}
                          alt={`ASL Letter Sign: ${selectedSign}`}
                          className="h-full w-full object-contain drop-shadow-sm"
                          onError={(e) => {
                            e.currentTarget.style.display = 'none';
                            e.currentTarget.nextSibling.style.display = 'flex';
                          }}
                        />
                      )}
                      {/* Fallback when image is missing */}
                      <div
                        style={{ display: 'none' }}
                        className="absolute inset-0 flex flex-col items-center justify-center gap-2 text-slate-400 dark:text-slate-500"
                      >
                        <span className="text-5xl select-none">🤟</span>
                        <span className="text-sm font-bold text-slate-500 dark:text-slate-400 capitalize">{selectedSign}</span>
                      </div>
                    </div>
                  </div>

                  <div className="bg-slate-50 dark:bg-slate-800/60 rounded-xl p-4 border border-slate-200/60 dark:border-slate-700/60 space-y-2">
                    <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Practice Guidelines</h4>
                    <ul className="text-xs text-slate-600 dark:text-slate-300 space-y-1.5 list-disc pl-4">
                      <li>Position your hand inside the camera bounding box.</li>
                      <li>For letters: hold the shape steady and press <strong>Analyze Sign</strong>.</li>
                      <li>For words: press <strong>Record Attempt</strong>, perform the movement, and then press <strong>Analyze Sign</strong>.</li>
                      <li>Keep background lighting clear to assist joint tracking.</li>
                    </ul>
                  </div>
                </div>

                {/* Right Card: Webcam Feed */}
                <div className="lg:col-span-2 bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-2xl p-6 shadow-sm hover:shadow-md transition-all duration-200">
                  <CameraFeed 
                    userId={userId}
                    signId={selectedSign} 
                    onAssessmentCompleted={(res) => console.log("Assessment completed:", res)} 
                  />
                </div>
              </div>
            </div>
          ) : activeTab === 'dashboard' ? (
            <LearnerDashboard 
              onNavigateToSandbox={handleJumpToSandbox}
              isDarkMode={isDarkMode} 
              userId={userId}
            />
          ) : activeTab === 'instructor' ? (
            <InstructorPortal userId={userId} userRole={userRole} />
          ) : activeTab === 'trainer' ? (
            <AccessibilityTrainer userId={userId} userRole={userRole} />
          ) : activeTab === 'admin' ? (
            <AdminDashboard userId={userId} userRole={userRole} />
          ) : (
            <LearnerDashboard 
              onNavigateToSandbox={handleJumpToSandbox}
              isDarkMode={isDarkMode} 
              userId={userId}
            />
          )}
        </main>
      </div>

    </div>
  );
}
