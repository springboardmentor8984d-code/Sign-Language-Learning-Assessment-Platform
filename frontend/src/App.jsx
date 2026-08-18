import React, { useState, useEffect } from 'react';
import LandingPage from './components/LandingPage';
import Login from './components/Login';
import Register from './components/Register';
import DashboardLayout from './components/DashboardLayout';

export default function App() {
  const [currentPage, setCurrentPage] = useState('landing');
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

  // Check if user is already logged in on mount
  useEffect(() => {
    const token = localStorage.getItem('auth_token');
    if (token) {
      setCurrentPage('dashboard');
    }
  }, []);

  const handleNavigate = (page) => {
    setCurrentPage(page);
  };

  const handleLoginSuccess = () => {
    setCurrentPage('dashboard');
  };

  const handleRegisterSuccess = () => {
    setCurrentPage('dashboard');
  };

  const handleLogout = () => {
    localStorage.removeItem('auth_token');
    localStorage.removeItem('user_role');
    setCurrentPage('landing');
  };

  switch (currentPage) {
    case 'landing':
      return <LandingPage onNavigate={handleNavigate} isDarkMode={isDarkMode} onToggleTheme={toggleTheme} />;
    case 'login':
      return <Login onNavigate={handleNavigate} onLoginSuccess={handleLoginSuccess} isDarkMode={isDarkMode} onToggleTheme={toggleTheme} />;
    case 'register':
      return <Register onNavigate={handleNavigate} onRegisterSuccess={handleRegisterSuccess} isDarkMode={isDarkMode} onToggleTheme={toggleTheme} />;
    case 'dashboard':
      return <DashboardLayout onLogout={handleLogout} isDarkMode={isDarkMode} onToggleTheme={toggleTheme} />;
    default:
      return <LandingPage onNavigate={handleNavigate} isDarkMode={isDarkMode} onToggleTheme={toggleTheme} />;
  }
}
