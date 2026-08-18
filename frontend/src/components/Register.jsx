import React, { useState } from 'react';
import { GraduationCap, Shield, User, Users, BookOpen, Sun, Moon, ArrowLeft } from 'lucide-react';

export default function Register({ onNavigate, onRegisterSuccess, isDarkMode, onToggleTheme }) {
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [firstName, setFirstName] = useState('');
  const [lastName, setLastName] = useState('');
  const [role, setRole] = useState('Learner');
  const [error, setError] = useState('');

  const roles = [
    { id: 'Learner', name: 'Learner', desc: 'Study ASL and track your accuracy', icon: BookOpen },
    { id: 'Instructor', name: 'Instructor', desc: 'Create lessons and manage classes', icon: Users },
    { id: 'Trainer', name: 'Accessibility Trainer', desc: 'Configure system assistive guides', icon: User },
    { id: 'Admin', name: 'Admin', desc: 'Deploy system settings and audits', icon: Shield },
  ];

  const handleSubmit = (e) => {
    e.preventDefault();
    setError('');

    const trimmedEmail = email.trim().toLowerCase();

    if (!trimmedEmail || !password || !firstName || !lastName) {
      setError('All fields are required.');
      return;
    }

    fetch('http://localhost:8000/api/v1/auth/register', {
      method: 'POST',
      headers: {
        'Content-Type': 'application/json',
      },
      body: JSON.stringify({
        email: trimmedEmail,
        password: password,
        first_name: firstName,
        last_name: lastName,
        role: role
      })
    })
    .then(async res => {
      if (!res.ok) {
        const errData = await res.json().catch(() => ({}));
        throw new Error(errData.detail || 'Registration failed.');
      }
      return res.json();
    })
    .then(() => {
      // Auto login after registration
      const formData = new URLSearchParams();
      formData.append('username', trimmedEmail);
      formData.append('password', password);

      return fetch('http://localhost:8000/api/v1/auth/token', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/x-www-form-urlencoded',
        },
        body: formData.toString()
      });
    })
    .then(res => res.json())
    .then(data => {
      localStorage.setItem('auth_token', data.access_token);
      localStorage.setItem('user_id', data.user_id);
      localStorage.setItem('user_role', data.role);
      localStorage.setItem('user_name', data.name);
      onRegisterSuccess();
    })
    .catch(err => {
      setError(err.message || 'Registration failed. Verify backend connection.');
    });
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

      <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 p-8 rounded-2xl w-full max-w-lg shadow-lg shadow-indigo-500/5 transition-colors duration-300">
        <div className="flex flex-col items-center mb-6">
          <div className="p-3 bg-indigo-50 dark:bg-indigo-950/60 rounded-xl mb-3 text-indigo-600 dark:text-indigo-400">
            <GraduationCap className="h-10 w-10" />
          </div>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Create Your Account</h2>
          <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">Start learning and assessing sign language today</p>
        </div>

        {error && (
          <div className="bg-rose-50 dark:bg-rose-950/60 border border-rose-200 dark:border-rose-800 text-rose-600 dark:text-rose-300 p-3 rounded-lg mb-4 text-sm text-center font-medium">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">First Name</label>
              <input 
                type="text" 
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
                className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg py-2 px-3 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500 transition"
                placeholder="John"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Last Name</label>
              <input 
                type="text" 
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
                className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg py-2 px-3 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500 transition"
                placeholder="Doe"
              />
            </div>
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Email Address</label>
            <input 
              type="email" 
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg py-2 px-3 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500 transition"
              placeholder="you@example.com"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-1">Password</label>
            <input 
              type="password" 
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg py-2 px-3 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500 transition"
              placeholder="••••••••"
            />
          </div>

          {/* Role Selector Grid */}
          <div>
            <label className="block text-sm font-medium text-slate-700 dark:text-slate-300 mb-2">Select Your Role</label>
            <div className="grid grid-cols-2 gap-3">
              {roles.map((item) => {
                const Icon = item.icon;
                const isSelected = role === item.id;
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => setRole(item.id)}
                    className={`flex flex-col items-start p-3 text-left rounded-xl transition-all duration-200 ${
                      isSelected 
                        ? 'border-2 border-indigo-600 bg-indigo-50/30 dark:bg-indigo-950/50 scale-[1.02] shadow-sm' 
                        : 'border border-slate-200 dark:border-slate-700 bg-white dark:bg-slate-800 hover:border-slate-300 hover:scale-[1.01]'
                    }`}
                  >
                    <div className={`p-1.5 rounded-lg mb-2 ${isSelected ? 'bg-indigo-100 dark:bg-indigo-900 text-indigo-600 dark:text-indigo-300' : 'bg-slate-100 dark:bg-slate-700 text-slate-600 dark:text-slate-400'}`}>
                      <Icon className="h-4 w-4" />
                    </div>
                    <div className="font-semibold text-sm text-slate-900 dark:text-white">{item.name}</div>
                    <div className="text-xs text-slate-500 dark:text-slate-400 leading-tight mt-0.5">{item.desc}</div>
                  </button>
                );
              })}
            </div>
          </div>

          <button type="submit" className="w-full bg-indigo-600 hover:bg-indigo-700 text-white font-medium py-2.5 rounded-lg transition shadow-sm hover:shadow-md mt-2">
            Sign Up
          </button>
        </form>

        <p className="mt-6 text-sm text-slate-600 dark:text-slate-400 text-center">
          Already have an account?{' '}
          <button onClick={() => onNavigate('login')} className="text-indigo-600 dark:text-indigo-400 hover:text-indigo-700 font-semibold transition">
            Log In
          </button>
        </p>
      </div>
    </div>
  );
}
