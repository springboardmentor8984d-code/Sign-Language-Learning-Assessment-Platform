import React, { useState, useEffect } from 'react';
import { Mail, RefreshCw, Search, Filter, Users, Award, ShieldAlert, BookOpen, BookPlus, Clock } from 'lucide-react';
import { ReportsCenter } from '../components/ReportsCenter';
import { CourseStudioModal } from '../components/CourseStudioModal';
import { getCoursesForRole } from '../utils/courseCatalog';

export const InstructorPortal = ({ userId = '1', userRole = 'Instructor' }) => {
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('All');
  const [loading, setLoading] = useState(true);
  const [authoredCourses, setAuthoredCourses] = useState([]);
  const [isStudioOpen, setIsStudioOpen] = useState(false);
  const [data, setData] = useState({
    total_students: 3,
    at_risk_students: 1,
    class_average_acc: 88.5,
    roster: [
      { id: 1, name: 'Alex Morgan', course: 'ASL Alphabet Basics', progress: 100, avgAcc: 95, lastActive: 'Just now', status: 'Optimal' },
      { id: 2, name: 'Jordan Smith', course: 'Essential Conversational Signs', progress: 40, avgAcc: 82, lastActive: 'Today', status: 'On Track' },
      { id: 3, name: 'Taylor Reed', course: 'Emergency & Help Signs', progress: 20, avgAcc: 64, lastActive: '2 days ago', status: 'At Risk' }
    ]
  });

  const loadInstructorData = () => {
    setLoading(true);
    const localAuthored = getCoursesForRole('Instructor', userId);
    setAuthoredCourses(localAuthored);

    fetch(`http://localhost:8000/api/v1/courses/?role=Instructor&user_id=${userId}`)
      .then(res => res.json())
      .then(courses => {
        if (Array.isArray(courses)) {
          const ownCourses = courses.filter(course => Number(course.created_by_id) === Number(userId));
          setAuthoredCourses([...ownCourses, ...localAuthored.filter(local => !ownCourses.some(course => course.id === local.id || course.title === local.title))]);
        }
      })
      .catch(err => console.log('Error fetching courses:', err));

    fetch('http://localhost:8000/api/v1/analytics/instructor')
      .then(res => res.json())
      .then(result => {
        if (result && result.roster) {
          setData(result);
        }
        setLoading(false);
      })
      .catch(err => {
        console.log('Using default instructor data:', err);
        setLoading(false);
      });
  };

  useEffect(() => {
    loadInstructorData();
  }, [userId]);

  const filteredRoster = data.roster.filter(s => {
    const matchesSearch = s.name.toLowerCase().includes(searchTerm.toLowerCase()) || 
                          s.course.toLowerCase().includes(searchTerm.toLowerCase());
    const matchesStatus = statusFilter === 'All' || s.status === statusFilter;
    return matchesSearch && matchesStatus;
  });

  return (
    <div className="space-y-6 animate-fade-in text-slate-800 dark:text-slate-100 transition-colors duration-300">
      
      {/* Course Studio Modal */}
      {isStudioOpen && (
        <CourseStudioModal
          isOpen={isStudioOpen}
          onClose={() => setIsStudioOpen(false)}
          onCourseCreated={() => {
            loadInstructorData();
          }}
          creatorUserId={userId}
          creatorRole={userRole}
        />
      )}

      {/* Header & Metrics Cards */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div>
          <h2 className="text-2xl font-bold text-slate-900 dark:text-white">Instructor Portal & Classroom Analytics</h2>
          <p className="text-slate-500 dark:text-slate-400 text-sm mt-0.5">Track student progress, review learner risk, and submit your own courses for admin approval.</p>
        </div>
        <div className="flex items-center gap-2">
          <button
            type="button"
            onClick={() => setIsStudioOpen(true)}
            className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-sm font-bold flex items-center space-x-1.5 shadow-sm transition hover:-translate-y-0.5"
          >
            <BookPlus className="w-4 h-4" />
            <span>Create Course</span>
          </button>

          <button 
            onClick={loadInstructorData}
            className="px-4 py-2 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-slate-800 text-sm font-semibold flex items-center space-x-2 shadow-sm transition hover:-translate-y-0.5"
          >
            <RefreshCw className={`w-4 h-4 text-indigo-600 dark:text-indigo-400 ${loading ? 'animate-spin' : ''}`} />
            <span>Sync Real-Time Data</span>
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-4 gap-4 sm:gap-6">
        <div className="bg-white dark:bg-slate-900 p-5 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm flex items-center space-x-4 hover:-translate-y-1 hover:shadow-md transition-all duration-200">
          <div className="p-3 bg-indigo-50 dark:bg-indigo-950/60 rounded-xl text-indigo-600 dark:text-indigo-400">
            <Users className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Enrolled Students</p>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white mt-0.5">{data.total_students} Learners</h3>
          </div>
        </div>

        <div className="bg-white dark:bg-slate-900 p-5 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm flex items-center space-x-4 hover:-translate-y-1 hover:shadow-md transition-all duration-200">
          <div className="p-3 bg-violet-50 dark:bg-violet-950/60 rounded-xl text-violet-600 dark:text-violet-400">
            <BookOpen className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Published Courses</p>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white mt-0.5">{authoredCourses.length} Created</h3>
          </div>
        </div>

        <div className="bg-white dark:bg-slate-900 p-5 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm flex items-center space-x-4 hover:-translate-y-1 hover:shadow-md transition-all duration-200">
          <div className="p-3 bg-rose-50 dark:bg-rose-950/60 rounded-xl text-rose-600 dark:text-rose-400">
            <ShieldAlert className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">At-Risk Flagged</p>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white mt-0.5">{data.at_risk_students} Student</h3>
          </div>
        </div>

        <div className="bg-white dark:bg-slate-900 p-5 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm flex items-center space-x-4 hover:-translate-y-1 hover:shadow-md transition-all duration-200">
          <div className="p-3 bg-emerald-50 dark:bg-emerald-950/60 rounded-xl text-emerald-600 dark:text-emerald-400">
            <Award className="w-6 h-6" />
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Class Avg Score</p>
            <h3 className="text-xl font-bold text-slate-900 dark:text-white mt-0.5">{data.class_average_acc}%</h3>
          </div>
        </div>
      </div>

      <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm overflow-hidden p-6 space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
          <div>
            <h3 className="text-lg font-bold text-slate-900 dark:text-white">My Course Submissions</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Courses you created are visible here; learners see them after admin approval.</p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {authoredCourses.length === 0 ? (
            <div className="md:col-span-2 p-5 bg-slate-50 dark:bg-slate-800/60 rounded-xl border border-slate-200 dark:border-slate-700 text-sm text-slate-500 dark:text-slate-400">
              No courses created yet.
            </div>
          ) : authoredCourses.map(course => (
            <div key={course.id} className="p-4 bg-slate-50 dark:bg-slate-800/60 rounded-xl border border-slate-200 dark:border-slate-700/60 flex items-start justify-between gap-3">
              <div>
                <h4 className="font-bold text-slate-900 dark:text-white text-sm">{course.title}</h4>
                <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 line-clamp-2">{course.description}</p>
                <div className="flex items-center gap-3 mt-2 text-xs text-slate-500 dark:text-slate-400">
                  <span>{course.level || 'Beginner'}</span>
                  <span className="flex items-center gap-1"><Clock className="w-3 h-3" /> {course.estimated_time || '2 Hours'}</span>
                </div>
              </div>
              <span className={`px-2.5 py-1 rounded-full text-[10px] font-bold uppercase shrink-0 ${
                course.is_approved || course.status === 'approved'
                  ? 'bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300'
                  : 'bg-amber-100 dark:bg-amber-950 text-amber-800 dark:text-amber-300'
              }`}>
                {course.is_approved || course.status === 'approved' ? 'Approved' : 'Pending Review'}
              </span>
            </div>
          ))}
        </div>
      </div>

      {/* Filter and Search Controls */}
      <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm overflow-hidden p-6 space-y-4">
        <div className="flex flex-col sm:flex-row justify-between gap-4">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 dark:text-slate-500 absolute left-3.5 top-3" />
            <input 
              type="text" 
              placeholder="Search by student name or course..."
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl pl-10 pr-4 py-2 text-sm text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-indigo-500 transition"
            />
          </div>

          <div className="flex items-center space-x-2">
            <Filter className="w-4 h-4 text-slate-500 dark:text-slate-400 shrink-0" />
            <select 
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl px-3 py-2 text-sm font-semibold text-slate-700 dark:text-slate-200 focus:outline-none focus:ring-2 focus:ring-indigo-500"
            >
              <option value="All" className="dark:bg-slate-800">All Statuses</option>
              <option value="Optimal" className="dark:bg-slate-800">Optimal</option>
              <option value="On Track" className="dark:bg-slate-800">On Track</option>
              <option value="At Risk" className="dark:bg-slate-800">At Risk</option>
            </select>
          </div>
        </div>

        {/* Student Table */}
        <div className="overflow-x-auto">
          <table className="w-full text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800 text-slate-500 dark:text-slate-400 text-xs font-bold uppercase tracking-wider">
                <th className="px-6 py-4">Student</th>
                <th className="px-6 py-4">Active Course</th>
                <th className="px-6 py-4">Progress</th>
                <th className="px-6 py-4">Avg Accuracy</th>
                <th className="px-6 py-4">Last Active</th>
                <th className="px-6 py-4">Status</th>
                <th className="px-6 py-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-slate-800 text-sm text-slate-700 dark:text-slate-200 font-medium">
              {filteredRoster.map((student) => (
                <tr key={student.id} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/50 transition">
                  <td className="px-6 py-4 font-bold text-slate-900 dark:text-white flex items-center space-x-3">
                    <div className="h-8 w-8 rounded-full bg-indigo-100 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300 font-bold flex items-center justify-center text-xs">
                      {student.name.charAt(0)}
                    </div>
                    <span>{student.name}</span>
                  </td>
                  <td className="px-6 py-4">{student.course}</td>
                  <td className="px-6 py-4">
                    <div className="flex items-center space-x-2">
                      <div className="w-24 bg-slate-100 dark:bg-slate-800 rounded-full h-2 overflow-hidden">
                        <div className="bg-indigo-600 dark:bg-indigo-500 h-full rounded-full transition-all duration-500" style={{ width: `${student.progress}%` }}></div>
                      </div>
                      <span className="text-xs font-semibold text-slate-600 dark:text-slate-400">{student.progress}%</span>
                    </div>
                  </td>
                  <td className="px-6 py-4 font-bold text-slate-900 dark:text-white">{student.avgAcc}%</td>
                  <td className="px-6 py-4 text-slate-500 dark:text-slate-400 text-xs">{student.lastActive}</td>
                  <td className="px-6 py-4">
                    <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${
                      student.status === 'Optimal' ? 'bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300' :
                      student.status === 'At Risk' ? 'bg-rose-100 dark:bg-rose-950 text-rose-800 dark:text-rose-300' : 'bg-amber-100 dark:bg-amber-950 text-amber-800 dark:text-amber-300'
                    }`}>
                      {student.status}
                    </span>
                  </td>
                  <td className="px-6 py-4 text-right space-x-1">
                    <button 
                      onClick={() => alert(`Email notification sent to ${student.name}`)}
                      className="p-2 text-slate-400 hover:text-indigo-600 dark:hover:text-indigo-400 hover:bg-slate-100 dark:hover:bg-slate-800 rounded-lg transition"
                      title="Send Message"
                    >
                      <Mail className="w-4 h-4" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Reports Export Widget */}
      <ReportsCenter />
    </div>
  );
};
