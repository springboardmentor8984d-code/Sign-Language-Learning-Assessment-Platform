import React, { useState, useEffect, useRef } from 'react';
import { Bell, BellRing, Flame, BookOpen, Sparkles, Check, CheckCheck, X } from 'lucide-react';

export function NotificationCenter({ onNavigateToSandbox, userRole = 'Learner', userId = '1' }) {
  const [isOpen, setIsOpen] = useState(false);
  const starterLearnerNotifications = [
    {
      id: 1,
      title: "Daily Practice Reminder!",
      message: "Don't break your 7-day streak! Complete today's 10-minute ASL practice to maintain your momentum.",
      category: "STREAK_REMINDER",
      is_read: false,
      created_at: "10 mins ago",
      sign: "A"
    },
    {
      id: 2,
      title: "New Curriculum Starter Catalog",
      message: "'Essential Conversational Signs' and 'Emergency & Help Signs' starter tracks are now live.",
      category: "COURSE_UPDATE",
      is_read: false,
      created_at: "1 hour ago"
    },
    {
      id: 3,
      title: "Gesture Practice Ready",
      message: "Camera-based sign practice is ready in your Practice Sandbox.",
      category: "FEATURE_ALERT",
      is_read: true,
      created_at: "Yesterday"
    }
  ];

  const [notifications, setNotifications] = useState(userRole === 'Learner' ? starterLearnerNotifications : []);

  const dropdownRef = useRef(null);

  useEffect(() => {
    fetch(`http://localhost:8000/api/v1/notifications/?user_id=${userId}&role=${encodeURIComponent(userRole)}`)
      .then(res => res.json())
      .then(data => {
        if (Array.isArray(data)) {
          setNotifications(data);
        }
      })
      .catch(err => {
        console.log('Using role-aware default notification list:', err);
        setNotifications(userRole === 'Learner' ? starterLearnerNotifications : []);
      });
  }, [userId, userRole]);

  // Close dropdown on outside click
  useEffect(() => {
    const handleClickOutside = (event) => {
      if (dropdownRef.current && !dropdownRef.current.contains(event.target)) {
        setIsOpen(false);
      }
    };
    document.addEventListener('mousedown', handleClickOutside);
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, []);

  const unreadCount = notifications.filter(n => !n.is_read).length;

  const handleMarkAsRead = (id) => {
    setNotifications(notifications.map(n => n.id === id ? { ...n, is_read: true } : n));
    fetch(`http://localhost:8000/api/v1/notifications/${id}/read`, { method: 'POST' }).catch(e => console.log(e));
  };

  const handleMarkAllRead = () => {
    setNotifications(notifications.map(n => ({ ...n, is_read: true })));
  };

  return (
    <div className="relative" ref={dropdownRef}>
      {/* Bell Button */}
      <button 
        type="button"
        onClick={() => setIsOpen(!isOpen)}
        className="text-slate-500 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white relative p-2 rounded-full hover:bg-slate-100 dark:hover:bg-slate-800 transition duration-150 focus:outline-none"
        title="Notification Center"
      >
        {unreadCount > 0 ? (
          <BellRing className="h-5 w-5 text-indigo-600 dark:text-indigo-400 animate-bounce" />
        ) : (
          <Bell className="h-5 w-5 text-slate-500 dark:text-slate-400" />
        )}
        {unreadCount > 0 && (
          <span className="absolute top-1 right-1 h-4 w-4 bg-rose-500 text-white rounded-full ring-2 ring-white dark:ring-slate-900 text-[10px] font-bold flex items-center justify-center">
            {unreadCount}
          </span>
        )}
      </button>

      {/* Slide-Down Notifications Dropdown Drawer */}
      {isOpen && (
        <div className="absolute right-0 mt-3 w-80 sm:w-96 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-2xl shadow-xl z-50 overflow-hidden animate-fade-in text-slate-800 dark:text-slate-100">
          
          {/* Header */}
          <div className="p-4 bg-slate-50 dark:bg-slate-800/80 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <h4 className="font-bold text-slate-900 dark:text-white text-sm">Notifications & Reminders</h4>
              {unreadCount > 0 && (
                <span className="px-2 py-0.5 bg-indigo-100 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300 text-[10px] font-bold rounded-full">
                  {unreadCount} new
                </span>
              )}
            </div>
            {unreadCount > 0 && (
              <button 
                type="button"
                onClick={handleMarkAllRead}
                className="text-xs text-indigo-600 dark:text-indigo-400 font-semibold hover:text-indigo-800 dark:hover:text-indigo-300 flex items-center gap-1"
              >
                <CheckCheck className="w-3.5 h-3.5" /> Mark all read
              </button>
            )}
          </div>

          {/* Notifications List */}
          <div className="max-h-80 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800">
            {notifications.length === 0 ? (
              <div className="p-6 text-center text-slate-400 dark:text-slate-500 text-xs">
                No active notifications
              </div>
            ) : (
              notifications.map((n) => {
                const isStreak = n.category === 'STREAK_REMINDER';
                return (
                  <div 
                    key={n.id}
                    className={`p-4 transition-colors duration-150 flex items-start space-x-3 ${
                      !n.is_read ? 'bg-indigo-50/40 dark:bg-indigo-950/30' : 'bg-white dark:bg-slate-900'
                    }`}
                  >
                    <div className={`p-2 rounded-xl shrink-0 mt-0.5 ${
                      isStreak ? 'bg-amber-100 dark:bg-amber-950/60 text-amber-600 dark:text-amber-400' : 'bg-indigo-100 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400'
                    }`}>
                      {isStreak ? <Flame className="w-4 h-4" /> : <BookOpen className="w-4 h-4" />}
                    </div>

                    <div className="flex-1 space-y-1">
                      <div className="flex items-center justify-between">
                        <p className={`text-xs font-bold ${!n.is_read ? 'text-slate-900 dark:text-white' : 'text-slate-700 dark:text-slate-300'}`}>
                          {n.title}
                        </p>
                        <span className="text-[10px] text-slate-400 dark:text-slate-500">{n.created_at || 'Just now'}</span>
                      </div>
                      <p className="text-xs text-slate-600 dark:text-slate-300 leading-snug">{n.message}</p>
                      
                      {isStreak && onNavigateToSandbox && (
                        <button
                          type="button"
                          onClick={() => {
                            onNavigateToSandbox(n.sign || 'A');
                            setIsOpen(false);
                          }}
                          className="mt-2 text-xs font-bold text-amber-700 dark:text-amber-300 hover:text-amber-900 dark:hover:text-amber-200 bg-amber-100/70 dark:bg-amber-950/60 px-2.5 py-1 rounded-lg flex items-center gap-1 transition"
                        >
                          <Sparkles className="w-3 h-3 text-amber-600 dark:text-amber-400" /> Start Daily Practice Now
                        </button>
                      )}
                    </div>

                    {!n.is_read && (
                      <button
                        type="button"
                        onClick={() => handleMarkAsRead(n.id)}
                        className="text-slate-300 dark:text-slate-600 hover:text-slate-600 dark:hover:text-slate-300 p-1 rounded transition"
                        title="Mark read"
                      >
                        <Check className="w-4 h-4" />
                      </button>
                    )}
                  </div>
                );
              })
            )}
          </div>

          {/* Footer */}
          <div className="p-3 bg-slate-50 dark:bg-slate-800/80 border-t border-slate-100 dark:border-slate-800 text-center text-xs text-slate-500 dark:text-slate-400 font-medium">
            {userRole === 'Learner' ? 'Daily practice reminders active' : 'Role-specific alerts only'}
          </div>

        </div>
      )}
    </div>
  );
}
