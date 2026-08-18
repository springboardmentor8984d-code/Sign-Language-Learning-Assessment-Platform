import React, { useState, useEffect } from 'react';
import { Flame, Target, BookOpen, Clock, Trophy, Play, CheckCircle, Award, Sparkles, BookMarked, RefreshCw } from 'lucide-react';
import { ResponsiveContainer, LineChart, Line, XAxis, YAxis, Tooltip, CartesianGrid } from 'recharts';
import { CoursePlayerModal } from '../components/CoursePlayerModal';
import { CertificateModal } from '../components/CertificateModal';
import { getCoursesForRole } from '../utils/courseCatalog';
import { AssignmentModal } from '../components/AssignmentModal';
import { ReportsCenter } from '../components/ReportsCenter';

export const LearnerDashboard = ({ onNavigateToSandbox, userId = '1' }) => {
  const learnerId = Number(userId || localStorage.getItem('user_id') || 1);
  const [data, setData] = useState({
    user_name: 'Alex Morgan',
    streak_days: 7,
    longest_streak: 14,
    average_accuracy: 91.5,
    lessons_completed: 18,
    total_lessons: 26,
    trend_history: [
      { date: 'Mon', accuracy: 82 },
      { date: 'Tue', accuracy: 86 },
      { date: 'Wed', accuracy: 89 },
      { date: 'Thu', accuracy: 88 },
      { date: 'Fri', accuracy: 94 },
      { date: 'Sat', accuracy: 92 },
      { date: 'Sun', accuracy: 95 }
    ]
  });

  const defaultCourses = [
    { id: 1, title: 'ASL Alphabet Basics', description: 'Master fingerspelling A to Z with real-time MediaPipe hand tracking & spoken feedback.', level: 'Beginner', estimated_time: '2 Hours' },
    { id: 2, title: 'Essential Conversational Signs', description: 'Learn common expressions: Hello, Thank You, Please, Water, Help, and Yes/No.', level: 'Intermediate', estimated_time: '3 Hours' },
    { id: 3, title: 'Emergency & Help Signs', description: 'Urgent sign communication: Emergency, Doctor, Stop, Danger, and Assistance.', level: 'Advanced', estimated_time: '1 Hour' }
  ];

  const [courses, setCourses] = useState(defaultCourses);
  const [enrolledCourseIds, setEnrolledCourseIds] = useState([]);
  const [courseProgress, setCourseProgress] = useState({});
  const [activePlayerCourse, setActivePlayerCourse] = useState(null);
  const [playerQuizMode, setPlayerQuizMode] = useState(false);
  const [activeAssignmentCourse, setActiveAssignmentCourse] = useState(null);
  const [activeCertCourse, setActiveCertCourse] = useState(null);
  const [loading, setLoading] = useState(true);

  const loadData = () => {
    setLoading(true);
    fetch(`http://localhost:8000/api/v1/analytics/learner/${learnerId}`)
      .then(res => res.json())
      .then(result => {
        if (result && result.trend_history) {
          setData(result);
        }
      })
      .catch(err => console.log('Using default learner analytics data:', err));

    const customCourses = getCoursesForRole('Learner', learnerId);

    fetch(`http://localhost:8000/api/v1/courses/?role=Learner&user_id=${learnerId}`)
      .then(res => res.json())
      .then(result => {
        let combined = Array.isArray(result) && result.length > 0 ? result : [...defaultCourses];
        
        customCourses.forEach(cc => {
          if (!combined.some(c => c.id === cc.id || c.title === cc.title)) {
            combined.unshift(cc);
          }
        });

        setCourses(combined);
        setLoading(false);
      })
      .catch(err => {
        console.log('Using default course list with custom courses:', err);
        let combined = [...defaultCourses];

        customCourses.forEach(cc => {
          if (!combined.some(c => c.id === cc.id || c.title === cc.title)) {
            combined.unshift(cc);
          }
        });

        setCourses(combined);
        setLoading(false);
      });

    fetch(`http://localhost:8000/api/v1/courses/user/${learnerId}/enrollments`)
      .then(res => res.json())
      .then(result => {
        if (!Array.isArray(result)) return;
        const enrolledIds = result.map(item => item.course_id);
        const progressByCourse = {};
        result.forEach(item => {
          progressByCourse[item.course_id] = Math.round(item.progress_percent || 0);
        });
        setEnrolledCourseIds(enrolledIds);
        setCourseProgress(progressByCourse);
        localStorage.setItem(`learner_enrollments_${learnerId}`, JSON.stringify(result));
      })
      .catch(err => {
        console.log('Using cached learner enrollments:', err);
        const cached = JSON.parse(localStorage.getItem(`learner_enrollments_${learnerId}`) || '[]');
        if (Array.isArray(cached)) {
          setEnrolledCourseIds(cached.map(item => item.course_id));
          setCourseProgress(cached.reduce((acc, item) => ({
            ...acc,
            [item.course_id]: Math.round(item.progress_percent || 0)
          }), {}));
        }
      });
  };

  useEffect(() => {
    loadData();
  }, [learnerId]);

  const handleEnroll = (courseId) => {
    if (!enrolledCourseIds.includes(courseId)) {
      setEnrolledCourseIds([...enrolledCourseIds, courseId]);
      setCourseProgress({ ...courseProgress, [courseId]: 0 });
      const cached = JSON.parse(localStorage.getItem(`learner_enrollments_${learnerId}`) || '[]');
      localStorage.setItem(`learner_enrollments_${learnerId}`, JSON.stringify([
        ...cached.filter(item => item.course_id !== courseId),
        { course_id: courseId, progress_percent: 0, is_completed: false }
      ]));
      fetch('http://localhost:8000/api/v1/courses/enroll', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: learnerId, course_id: courseId })
      }).catch(err => console.log('Enrollment saved locally until backend is available:', err));
    }
  };

  const handleProgressUpdate = (courseId, progressPercent, isCompleted = false) => {
    const normalized = Math.max(0, Math.min(100, Math.round(progressPercent)));
    setCourseProgress(prev => ({ ...prev, [courseId]: normalized }));
    if (!enrolledCourseIds.includes(courseId)) {
      setEnrolledCourseIds(prev => [...prev, courseId]);
    }

    const cached = JSON.parse(localStorage.getItem(`learner_enrollments_${learnerId}`) || '[]');
    localStorage.setItem(`learner_enrollments_${learnerId}`, JSON.stringify([
      ...cached.filter(item => item.course_id !== courseId),
      { course_id: courseId, progress_percent: normalized, is_completed: isCompleted || normalized >= 100 }
    ]));

    fetch('http://localhost:8000/api/v1/courses/enroll/update-progress', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: learnerId,
        course_id: courseId,
        progress_percent: normalized,
        is_completed: isCompleted || normalized >= 100
      })
    }).catch(err => console.log('Progress saved locally until backend is available:', err));
  };

  return (
    <div className="space-y-6 animate-fade-in text-slate-800 dark:text-slate-100 transition-colors duration-300">
      
      {/* Certificate Modal */}
      {activeCertCourse && (
        <CertificateModal
          isOpen={!!activeCertCourse}
          onClose={() => setActiveCertCourse(null)}
          courseTitle={activeCertCourse.title}
          courseId={activeCertCourse.id}
          recipientName={localStorage.getItem('user_name') || 'Alex Learner'}
          score={data.average_accuracy || 95.0}
        />
      )}

      {/* Interactive Course Player Modal */}
      {activePlayerCourse && (
        <CoursePlayerModal
          isOpen={!!activePlayerCourse}
          onClose={() => {
            setActivePlayerCourse(null);
            setPlayerQuizMode(false);
          }}
          course={activePlayerCourse}
          onNavigateToSandbox={onNavigateToSandbox}
          onClaimCertificate={(course) => setActiveCertCourse(course)}
          userId={learnerId}
          initialProgress={courseProgress[activePlayerCourse.id] || 0}
          onProgressUpdate={handleProgressUpdate}
          initialQuizMode={playerQuizMode}
        />
      )}

      {/* Interactive Assignment Modal */}
      {activeAssignmentCourse && (
        <AssignmentModal
          isOpen={!!activeAssignmentCourse}
          onClose={() => setActiveAssignmentCourse(null)}
          courseTitle={activeAssignmentCourse.title}
          userId={String(learnerId)}
        />
      )}

      {/* Metric Cards Grid */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        {/* Practice Streak Card */}
        <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm flex items-center space-x-4 hover:-translate-y-1 hover:shadow-md transition-all duration-200">
          <div className="p-3.5 bg-gradient-to-br from-amber-100 to-orange-100 dark:from-amber-950/80 dark:to-orange-950/80 rounded-xl text-orange-600 dark:text-orange-400">
            <Flame className="w-8 h-8" />
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Practice Streak</p>
            <h3 className="text-2xl font-bold text-slate-900 dark:text-white mt-0.5">{data.streak_days} Days</h3>
            <p className="text-xs text-slate-400 dark:text-slate-500 mt-0.5">Best: {data.longest_streak} consecutive days</p>
          </div>
        </div>

        {/* Average Accuracy Card */}
        <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm flex items-center space-x-4 hover:-translate-y-1 hover:shadow-md transition-all duration-200">
          <div className="p-3.5 bg-indigo-50 dark:bg-indigo-950/60 rounded-xl text-indigo-600 dark:text-indigo-400">
            <Target className="w-8 h-8" />
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Average Accuracy</p>
            <h3 className="text-2xl font-bold text-slate-900 dark:text-white mt-0.5">{data.average_accuracy}%</h3>
            <p className="text-xs text-emerald-600 dark:text-emerald-400 font-medium mt-0.5">+4.2% precision increase</p>
          </div>
        </div>

        {/* Lessons Completed Card */}
        <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm flex items-center space-x-4 hover:-translate-y-1 hover:shadow-md transition-all duration-200">
          <div className="p-3.5 bg-emerald-50 dark:bg-emerald-950/60 rounded-xl text-emerald-600 dark:text-emerald-400">
            <BookOpen className="w-8 h-8" />
          </div>
          <div>
            <p className="text-xs font-semibold text-slate-500 dark:text-slate-400 uppercase tracking-wider">Lessons Progress</p>
            <h3 className="text-2xl font-bold text-slate-900 dark:text-white mt-0.5">{data.lessons_completed} / {data.total_lessons}</h3>
            <div className="w-28 bg-slate-100 dark:bg-slate-800 rounded-full h-2 mt-2 overflow-hidden">
              <div 
                className="bg-emerald-500 h-full rounded-full transition-all duration-500" 
                style={{ width: `${(data.lessons_completed / data.total_lessons) * 100}%` }}
              ></div>
            </div>
          </div>
        </div>
      </div>

      {/* Learner Course Catalog Section */}
      <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
        <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
          <div>
            <h3 className="text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <BookMarked className="w-5 h-5 text-indigo-600 dark:text-indigo-400" />
              Live Course Curriculum Catalog ({courses.length} Available)
            </h3>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Explore published courses, open interactive course players, and claim completion certificates.</p>
          </div>
          <button 
            type="button"
            onClick={loadData}
            className="p-2 text-slate-400 hover:text-indigo-600 dark:hover:text-indigo-400 hover:bg-slate-50 dark:hover:bg-slate-800 rounded-lg transition"
            title="Refresh Catalog"
          >
            <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
          </button>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
          {courses.map((c) => {
            const isEnrolled = enrolledCourseIds.includes(c.id);
            const progress = courseProgress[c.id] || 0;
            const isCompleted = progress === 100;

            return (
              <div key={c.id} className="p-5 rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/40 hover:bg-white dark:hover:bg-slate-800 hover:border-indigo-300 dark:hover:border-indigo-700 transition-all duration-200 flex flex-col justify-between space-y-4 hover:-translate-y-1 hover:shadow-md">
                <div>
                  <div className="flex items-center justify-between mb-2">
                    <div className="flex items-center gap-2">
                      <span className="px-2.5 py-0.5 bg-indigo-100 dark:bg-indigo-950 text-indigo-800 dark:text-indigo-300 rounded-full text-[11px] font-bold uppercase tracking-wider">
                        {c.level || 'Beginner'}
                      </span>
                      <span className="text-[11px] text-slate-500 dark:text-slate-400 font-semibold flex items-center gap-1">
                        <Clock className="w-3 h-3 text-indigo-600 dark:text-indigo-400" /> {c.estimated_time || '2 Hours'}
                      </span>
                    </div>

                    {isCompleted && (
                      <span className="px-2 py-0.5 bg-emerald-100 dark:bg-emerald-950 text-emerald-800 dark:text-emerald-300 rounded-full text-[10px] font-bold flex items-center gap-1">
                        <CheckCircle className="w-3 h-3" /> 100% Completed
                      </span>
                    )}
                  </div>
                  <h4 className="font-bold text-slate-900 dark:text-white text-base">{c.title}</h4>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 line-clamp-2">{c.description}</p>
                </div>

                <div className="space-y-3 pt-2 border-t border-slate-200/60 dark:border-slate-700/60">
                  {isEnrolled && (
                    <div>
                      <div className="flex justify-between text-xs font-semibold text-slate-600 dark:text-slate-300 mb-1">
                        <span>Course Progress</span>
                        <span>{progress}%</span>
                      </div>
                      <div className="w-full bg-slate-200 dark:bg-slate-700 rounded-full h-1.5 overflow-hidden">
                        <div className="bg-indigo-600 dark:bg-indigo-500 h-full rounded-full transition-all duration-500" style={{ width: `${progress}%` }}></div>
                      </div>
                    </div>
                  )}

                  <div className="flex items-center gap-2 w-full">
                    {!isEnrolled ? (
                      <button
                        type="button"
                        onClick={() => handleEnroll(c.id)}
                        className="w-full py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold rounded-xl transition shadow-sm"
                      >
                        Enroll Now
                      </button>
                    ) : (
                      <div className="flex flex-col gap-2 w-full">
                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            onClick={() => {
                              setActivePlayerCourse(c);
                              setPlayerQuizMode(false);
                            }}
                            className="flex-1 py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold rounded-xl transition shadow-sm flex items-center justify-center gap-1.5"
                          >
                            <Play className="w-3.5 h-3.5 fill-current" />
                            <span>{isCompleted ? 'Review Course' : 'Open Course Player'}</span>
                          </button>

                          {isCompleted && (
                            <button
                              type="button"
                              onClick={() => setActiveCertCourse(c)}
                              className="px-3 py-2 bg-amber-500 hover:bg-amber-600 text-white rounded-xl text-xs font-bold transition shadow-sm flex items-center gap-1 shrink-0 animate-pulse"
                              title="Claim Certificate of Completion"
                            >
                              <Award className="w-4 h-4" />
                            </button>
                          )}
                        </div>

                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            onClick={() => setActiveAssignmentCourse(c)}
                            className="flex-1 py-1.5 bg-violet-50 hover:bg-violet-100 dark:bg-violet-950 dark:hover:bg-violet-900 border border-violet-200 dark:border-violet-800 text-violet-700 dark:text-violet-300 text-[10px] sm:text-xs font-extrabold rounded-xl transition shadow-sm"
                          >
                            Take Assignment
                          </button>
                          <button
                            type="button"
                            onClick={() => {
                              setActivePlayerCourse(c);
                              setPlayerQuizMode(true);
                            }}
                            className="flex-1 py-1.5 bg-indigo-50 hover:bg-indigo-100 dark:bg-indigo-950 dark:hover:bg-indigo-900 border border-indigo-200 dark:border-indigo-800 text-indigo-700 dark:text-indigo-300 text-[10px] sm:text-xs font-extrabold rounded-xl transition shadow-sm"
                          >
                            Take Quiz
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Main Grid: Trend Chart & Recommended Practice */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        
        {/* Recharts Accuracy Trend Line Chart */}
        <div className="lg:col-span-2 bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4 hover:shadow-md transition-all duration-200">
          <div className="flex justify-between items-center pb-2 border-b border-slate-100 dark:border-slate-800">
            <div>
              <h3 className="text-lg font-bold text-slate-900 dark:text-white">Sign Gesture Precision History</h3>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">7-Day MediaPipe posture confidence performance curve</p>
            </div>
            <span className="px-3 py-1 bg-emerald-50 dark:bg-emerald-950/80 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 rounded-lg text-xs font-bold">
              Peak: 95%
            </span>
          </div>

          <div className="h-64 w-full pt-2">
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={data.trend_history} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" vertical={false} />
                <XAxis dataKey="date" stroke="#94a3b8" fontSize={12} tickLine={false} axisLine={false} />
                <YAxis stroke="#94a3b8" fontSize={12} tickLine={false} axisLine={false} domain={[60, 100]} />
                <Tooltip 
                  contentStyle={{ backgroundColor: '#0f172a', borderColor: '#334155', borderRadius: '12px', color: '#fff', fontSize: '12px' }}
                  formatter={(value) => [`${value}% Accuracy`, 'Confidence']}
                />
                <Line 
                  type="monotone" 
                  dataKey="accuracy" 
                  stroke="#4f46e5" 
                  strokeWidth={3}
                  dot={{ r: 4, fill: '#4f46e5', strokeWidth: 2, stroke: '#ffffff' }}
                  activeDot={{ r: 7, fill: '#10b981' }}
                />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* Recommended Daily Practice Sidebar */}
        <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4 hover:shadow-md transition-all duration-200 flex flex-col justify-between">
          <div className="space-y-3">
            <div className="flex items-center space-x-2 text-indigo-600 dark:text-indigo-400">
              <Sparkles className="w-5 h-5" />
              <h3 className="font-bold text-slate-900 dark:text-white text-base">Recommended Practice</h3>
            </div>
            <p className="text-xs text-slate-500 dark:text-slate-400 leading-relaxed">
              Based on your recent practice sessions, review finger curling angles for Letter 'A' and Letter 'E' to maintain your 7-day streak!
            </p>

            <div className="p-3 bg-indigo-50/60 dark:bg-indigo-950/40 rounded-xl border border-indigo-100 dark:border-indigo-900 space-y-2">
              <div className="flex justify-between items-center text-xs font-semibold text-indigo-900 dark:text-indigo-200">
                <span>Target Focus: Letter 'A'</span>
                <span className="text-emerald-600 dark:text-emerald-400">89% Match</span>
              </div>
              <p className="text-[11px] text-slate-600 dark:text-slate-300">"Curl your thumb closer to your index knuckle for maximum posture score."</p>
            </div>
          </div>

          <button
            type="button"
            onClick={() => onNavigateToSandbox('A')}
            className="w-full py-3 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl font-bold text-xs shadow-sm transition flex items-center justify-center space-x-2 hover:-translate-y-0.5"
          >
            <Play className="w-4 h-4 fill-current" />
            <span>Launch Live Practice Studio</span>
          </button>
        </div>
      </div>

      {/* Reports & Credentials Center Section */}
      <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-6">
        <div>
          <h3 className="text-lg font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <Award className="w-5 h-5 text-indigo-600 dark:text-indigo-400" />
            My Verified Credentials & Reports
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5 font-medium">
            View certificate accomplishments and generate official performance transcripts.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6 items-start">
          {/* Certificate listing */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Acquired Certificates</h4>
            <div className="space-y-2">
              {courses.map(c => {
                const progress = courseProgress[c.id] || 0;
                const isCompleted = progress === 100;
                return (
                  <div key={c.id} className="p-4 bg-slate-50/50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800 rounded-xl flex items-center justify-between">
                    <div className="min-w-0 flex-1 pr-2">
                      <p className="text-sm font-bold text-slate-900 dark:text-white truncate">{c.title}</p>
                      <p className="text-xs text-slate-400 mt-0.5 font-semibold">
                        {isCompleted ? '100% Completed • Evaluation Verified' : `${progress}% In Progress`}
                      </p>
                    </div>
                    {isCompleted ? (
                      <button
                        type="button"
                        onClick={() => setActiveCertCourse(c)}
                        className="px-4 py-2 bg-gradient-to-r from-amber-500 to-orange-500 hover:from-amber-600 hover:to-orange-600 text-white rounded-xl text-xs font-bold transition flex items-center gap-1 shadow-sm shrink-0"
                      >
                        <Award className="w-4 h-4" />
                        <span>View Certificate</span>
                      </button>
                    ) : (
                      <span className="text-xs text-slate-400 font-bold px-3 py-1 bg-slate-100 dark:bg-slate-800 rounded-lg shrink-0">
                        Locked
                      </span>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Export center */}
          <div className="space-y-3">
            <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Official Downloads</h4>
            <ReportsCenter />
          </div>
        </div>
      </div>
    </div>
  );
};
