import React, { useState, useEffect } from 'react';
import { Plus, Layers, BookPlus, Activity, CheckCircle, Trash2, Zap } from 'lucide-react';
import { CourseStudioModal } from '../components/CourseStudioModal';
import { approveCourseInRegistry, getCoursesForRole, removeCourseFromRegistry } from '../utils/courseCatalog';

export const AdminDashboard = ({ userId = '1', userRole = 'Admin' }) => {
  const defaultCourses = [
    { id: 1, title: 'ASL Alphabet Basics', level: 'Beginner', modulesCount: 2, lessonsCount: 26, estimated_time: '2 Hours', is_approved: true, status: 'approved' },
    { id: 2, title: 'Essential Conversational Signs', level: 'Intermediate', modulesCount: 2, lessonsCount: 10, estimated_time: '3 Hours', is_approved: true, status: 'approved' },
    { id: 3, title: 'Emergency & Help Signs', level: 'Advanced', modulesCount: 2, lessonsCount: 10, estimated_time: '1 Hour', is_approved: true, status: 'approved' }
  ];

  const [courses, setCourses] = useState(defaultCourses);
  const [isStudioOpen, setIsStudioOpen] = useState(false);
  const [statusMessage, setStatusMessage] = useState('');

  const [systemHealth, setSystemHealth] = useState({
    status: 'Healthy',
    api_latency_p95_ms: 32,
    db_connection_pool: '8 / 10 Active',
    websocket_active_connections: 2,
    total_courses: 3,
    total_attempt_logs: 1420
  });

  const loadAdminData = () => {
    fetch('http://localhost:8000/api/v1/analytics/admin/health')
      .then(res => res.json())
      .then(data => {
        if (data) setSystemHealth(data);
      })
      .catch(err => console.log('Using default admin health metrics:', err));

    const customCourses = getCoursesForRole('Admin', userId);

    fetch(`http://localhost:8000/api/v1/courses/?role=Admin&user_id=${userId}`)
      .then(res => res.json())
      .then(data => {
        let combined = Array.isArray(data) && data.length > 0 ? data : [...defaultCourses];
        
        customCourses.forEach(cc => {
          if (!combined.some(c => c.id === cc.id || c.title === cc.title)) {
            combined.unshift(cc);
          }
        });

        setCourses(combined);
      })
      .catch(err => {
        console.log('Using static course list with custom courses:', err);
        let combined = [...defaultCourses];
        customCourses.forEach(cc => {
          if (!combined.some(c => c.id === cc.id || c.title === cc.title)) {
            combined.unshift(cc);
          }
        });
        setCourses(combined);
      });
  };

  useEffect(() => {
    loadAdminData();
  }, [userId]);

  const handleCourseCreatedFromStudio = (newCourse) => {
    loadAdminData();
    setStatusMessage(`Course '${newCourse.title}' published to the learner catalog.`);
  };

  const handleDeleteCourse = (courseId) => {
    const updated = courses.filter(c => c.id !== courseId);
    setCourses(updated);
    removeCourseFromRegistry(courseId);
  };

  const handleApproveCourse = (course) => {
    const updatedRegistry = approveCourseInRegistry(course.id);
    setCourses(prev => prev.map(item => (
      item.id === course.id ? { ...item, is_approved: true, status: 'approved' } : item
    )));
    fetch(`http://localhost:8000/api/v1/courses/${course.id}/approve`, { method: 'POST' })
      .then(res => {
        if (!res.ok) throw new Error('Approval API failed');
        return res.json();
      })
      .then(() => setStatusMessage(`Course '${course.title}' approved and visible to learners.`))
      .catch(err => {
        console.log('Course approval saved locally:', err);
        setCourses(prev => {
          const registryCourse = updatedRegistry.find(item => item.id === course.id);
          return prev.map(item => item.id === course.id ? { ...item, ...registryCourse } : item);
        });
        setStatusMessage(`Course '${course.title}' approved locally and will sync when the backend is available.`);
      });
  };

  return (
    <div className="space-y-6 animate-fade-in text-slate-800 dark:text-slate-100 transition-colors duration-300">
      
      {/* Course & Quiz Studio Modal */}
      {isStudioOpen && (
        <CourseStudioModal
          isOpen={isStudioOpen}
          onClose={() => setIsStudioOpen(false)}
          onCourseCreated={handleCourseCreatedFromStudio}
          creatorUserId={userId}
          creatorRole={userRole}
        />
      )}

      <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Admin Control Center</h2>
          <p className="text-slate-500 dark:text-slate-400 text-sm mt-0.5">Approve submitted courses, manage curriculum visibility, and monitor platform health.</p>
        </div>

        <button
          type="button"
          onClick={() => setIsStudioOpen(true)}
          className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl font-bold text-sm shadow-md transition flex items-center gap-2 hover:-translate-y-0.5"
        >
          <BookPlus className="w-4 h-4" /> Open Course & Quiz Studio
        </button>
      </div>

      {statusMessage && (
        <div className="p-4 bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300 rounded-xl text-sm font-semibold flex items-center space-x-2 shadow-sm">
          <CheckCircle className="w-5 h-5 text-emerald-600 dark:text-emerald-400 shrink-0" />
          <span>{statusMessage}</span>
        </div>
      )}

      {/* Admin Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Left Column: Launch Studio Card */}
        <div className="bg-gradient-to-br from-indigo-900 to-slate-900 p-6 rounded-3xl border border-indigo-800 shadow-xl space-y-4 text-white flex flex-col justify-between">
          <div className="space-y-3">
            <div className="p-3 bg-indigo-600/30 text-indigo-300 rounded-2xl w-fit">
              <Zap className="w-6 h-6 fill-current" />
            </div>
              <h3 className="text-xl font-extrabold text-white">Admin Course Authoring Studio</h3>
              <p className="text-xs text-slate-300 leading-relaxed">
              Create approved ASL curricula, auto-populate all 26 A-Z letters in 1 click, set completion timelines, and control catalog publishing.
            </p>
          </div>

          <div className="space-y-3 pt-4 border-t border-indigo-800/80">
            <ul className="text-xs text-indigo-200 space-y-1.5 list-disc pl-4 font-medium">
              <li>⚡ 1-Click A-Z Pack Auto-Generator</li>
              <li>Camera-based gesture assessments</li>
              <li>Visual sign guide choices</li>
              <li>Completion deadlines and hours</li>
            </ul>

            <button
              type="button"
              onClick={() => setIsStudioOpen(true)}
              className="w-full py-3 bg-indigo-600 hover:bg-indigo-500 text-white rounded-xl font-bold text-xs shadow-md transition flex items-center justify-center gap-2"
            >
              <Plus className="w-4 h-4" /> Create & Publish New Course
            </button>
          </div>
        </div>

        {/* Right Column: Health Monitors & Curriculum Registry */}
        <div className="lg:col-span-2 space-y-6">
          {/* System Health Monitors */}
          <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4 hover:shadow-md transition-all duration-200">
            <div className="flex items-center space-x-2.5 pb-2 border-b border-slate-100 dark:border-slate-800">
              <Activity className="w-5 h-5 text-indigo-600 dark:text-indigo-400" />
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">System Health & Database Monitors</h3>
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <div className="bg-slate-50 dark:bg-slate-800/60 p-4 rounded-xl border border-slate-200/60 dark:border-slate-700/60">
                <p className="text-xs text-slate-500 dark:text-slate-400 uppercase font-bold tracking-wider">API Latency (p95)</p>
                <h4 className="text-xl font-bold text-slate-900 dark:text-white mt-1">{systemHealth.api_latency_p95_ms} ms</h4>
              </div>

              <div className="bg-slate-50 dark:bg-slate-800/60 p-4 rounded-xl border border-slate-200/60 dark:border-slate-700/60">
                <p className="text-xs text-slate-500 dark:text-slate-400 uppercase font-bold tracking-wider">DB Pool Status</p>
                <h4 className="text-xl font-bold text-slate-900 dark:text-white mt-1">{systemHealth.db_connection_pool}</h4>
              </div>

              <div className="bg-slate-50 dark:bg-slate-800/60 p-4 rounded-xl border border-slate-200/60 dark:border-slate-700/60">
                <p className="text-xs text-slate-500 dark:text-slate-400 uppercase font-bold tracking-wider">WebSocket Streams</p>
                <h4 className="text-xl font-bold text-indigo-600 dark:text-indigo-400 mt-1">{systemHealth.websocket_active_connections} Active</h4>
              </div>
            </div>
          </div>

          {/* Existing Courses Registry */}
          <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4 hover:shadow-md transition-all duration-200">
            <div className="flex items-center justify-between pb-2 border-b border-slate-100 dark:border-slate-800">
              <div className="flex items-center space-x-2.5">
                <Layers className="w-5 h-5 text-indigo-600 dark:text-indigo-400" />
                <h3 className="text-lg font-bold text-slate-900 dark:text-white">Course Approval Registry</h3>
              </div>
              <span className="text-xs font-semibold text-slate-500 dark:text-slate-400">{courses.length} Courses Total</span>
            </div>

            <div className="space-y-3">
              {courses.map((course) => (
                <div key={course.id} className="p-4 bg-slate-50 dark:bg-slate-800/60 border border-slate-200/60 dark:border-slate-700/60 rounded-xl flex items-center justify-between hover:bg-white dark:hover:bg-slate-800 transition-all duration-200">
                  <div>
                    <h4 className="font-bold text-slate-900 dark:text-white text-sm">{course.title}</h4>
                    <div className="flex items-center space-x-3 mt-1 text-xs text-slate-500 dark:text-slate-400">
                      <span className="px-2 py-0.5 bg-indigo-100 dark:bg-indigo-950 text-indigo-800 dark:text-indigo-300 rounded font-semibold">{course.level}</span>
                      <span>{course.modules_count || course.modulesCount || 1} Modules</span>
                      <span>{course.lessons_count || 10} Lessons</span>
                      <span className="text-indigo-600 dark:text-indigo-400 font-medium">{course.estimated_time || '2 Hours'}</span>
                      <span className={`px-2 py-0.5 rounded font-bold ${
                        course.is_approved || course.status === 'approved'
                          ? 'bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300'
                          : 'bg-amber-100 dark:bg-amber-950 text-amber-800 dark:text-amber-300'
                      }`}>
                        {course.is_approved || course.status === 'approved' ? 'Approved' : 'Pending Review'}
                      </span>
                    </div>
                  </div>

                  <div className="flex items-center space-x-2">
                    {!(course.is_approved || course.status === 'approved') && (
                      <button
                        type="button"
                        onClick={() => handleApproveCourse(course)}
                        className="px-3 py-1.5 bg-emerald-50 dark:bg-emerald-950/60 hover:bg-emerald-100 dark:hover:bg-emerald-900 text-emerald-700 dark:text-emerald-300 text-xs font-bold rounded-lg transition flex items-center gap-1"
                      >
                        <CheckCircle className="w-3.5 h-3.5" /> Approve
                      </button>
                    )}
                    <button 
                      onClick={() => handleDeleteCourse(course.id)}
                      className="p-2 text-slate-400 hover:text-rose-600 rounded-lg transition"
                      title="Delete Course"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>

        </div>
      </div>
    </div>
  );
};
