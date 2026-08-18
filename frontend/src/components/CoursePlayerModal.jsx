import React, { useState, useEffect, useRef } from 'react';
import { X, CheckCircle, Play, BookOpen, Award, ArrowRight, ArrowLeft, Camera, HelpCircle, ShieldCheck, Sparkles, RefreshCw, Zap, Image as ImageIcon, Hand, MoveRight } from 'lucide-react';
import { CameraFeed } from './CameraFeed';

const ALPHABET_LESSONS = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z'].map((letter, idx) => ({
  id: idx + 1,
  title: `Fingerspelling Letter ${letter}`,
  target_sign: letter,
  isDynamic: false,
  content: `Form the manual hand shape for ASL Letter ${letter}. Keep your hand inside the camera guide box.`
}));

// Dynamic word lessons matching reference_words.json keys (lowercase)
const DYNAMIC_WORD_LESSONS = [
  { id: 'w1',  title: 'Hello',    target_sign: 'hello',   isDynamic: true, content: 'Raise your open hand near your temple (like a salute) and move it outward. A smooth wave or salute motion.' },
  { id: 'w2',  title: 'Goodbye',  target_sign: 'goodbye', isDynamic: true, content: 'Open your hand with fingers together, then fold fingers down and up — a wave farewell motion.' },
  { id: 'w3',  title: 'Yes',      target_sign: 'yes',     isDynamic: true, content: 'Make a fist ("S" hand) and nod it up and down at the wrist, like nodding your head "yes".' },
  { id: 'w4',  title: 'No',       target_sign: 'no',      isDynamic: true, content: 'Extend index and middle fingers beside your thumb, then snap them closed onto your thumb tip twice.' },
  { id: 'w5',  title: 'Help',     target_sign: 'help',    isDynamic: true, content: 'Place a closed fist (thumb up) on your open flat palm and lift both hands upward together.' },
  { id: 'w6',  title: 'Please',   target_sign: 'please',  isDynamic: true, content: 'Place your flat open hand on your chest and move it in a circular motion (clockwise).' },
  { id: 'w7',  title: 'Sorry',    target_sign: 'sorry',   isDynamic: true, content: 'Form an "S" fist and rub it in a circular motion over your chest (clockwise).' },
  { id: 'w8',  title: 'Drink',    target_sign: 'drink',   isDynamic: true, content: 'Form a "C" shape with your dominant hand and bring it up to your mouth as if drinking from a cup.' },
  { id: 'w9',  title: 'Eat',      target_sign: 'eat',     isDynamic: true, content: 'Bring the tips of all fingers together (like holding food) and tap them to your mouth a couple of times.' },
  { id: 'w10', title: 'Friend',   target_sign: 'friend',  isDynamic: true, content: 'Hook index fingers together (one on top, then flip and hook the other on top) — interlocking friends.' },
  { id: 'w11', title: 'Happy',    target_sign: 'happy',   isDynamic: true, content: 'Place your flat hand on your chest with fingers pointing to one side and brush upward twice.' },
  { id: 'w12', title: 'More',     target_sign: 'more',    isDynamic: true, content: 'Bring the tips of both hands together (flat O shapes) and tap them together a couple of times.' },
  { id: 'w13', title: 'Sad',      target_sign: 'sad',     isDynamic: true, content: 'Hold both open hands in front of your face and slowly drop them downward past your face — showing sadness.' },
];

// Helper: is a sign a dynamic multi-frame word sign?
const isDynamicSign = (target_sign) => !!(target_sign && target_sign.length > 1);

export function CoursePlayerModal({ isOpen, onClose, course, onNavigateToSandbox, onClaimCertificate, userId = 1, initialProgress = 0, onProgressUpdate, initialQuizMode = false }) {
  const [activeLessonIndex, setActiveLessonIndex] = useState(0);
  const [completedLessonIds, setCompletedLessonIds] = useState([]);
  const [autoAdvance, setAutoAdvance] = useState(true);
  const [celebrationMsg, setCelebrationMsg] = useState('');
  
  // Quiz State
  const [quizMode, setQuizMode] = useState(initialQuizMode || false);
  const [quizQuestions, setQuizQuestions] = useState([]);
  const [quizAnswers, setQuizAnswers] = useState({});
  const [quizResult, setQuizResult] = useState(null);
  
  // Quiz Camera Answering Modal State
  const [activeCameraQuestion, setActiveCameraQuestion] = useState(null);

  const autoAdvanceTimerRef = useRef(null);

  // Helper: load quiz from localStorage (saved by CourseStudioModal)
  const loadQuizFromLocalStorage = (courseId) => {
    try {
      const stored = localStorage.getItem(`custom_quiz_${courseId}`);
      if (stored) {
        const parsed = JSON.parse(stored);
        if (parsed && Array.isArray(parsed.questions) && parsed.questions.length > 0) {
          return parsed.questions;
        }
      }
    } catch (e) {
      console.log('Error reading quiz from localStorage:', e);
    }
    return null;
  };

  const defaultQuizFallback = [
    {
      id: 101,
      question_type: 'CAMERA_GESTURE',
      question_text: "Show the ASL gesture for Letter 'A' to your camera.",
      target_sign: 'A',
      correct_option: 'PASSED'
    },
    {
      id: 102,
      question_type: 'VISUAL_IMAGE',
      question_text: "Which visual sign guide represents ASL Letter B?",
      option_a: 'A',
      option_b: 'B',
      option_c: 'C',
      option_d: 'D',
      correct_option: 'B'
    }
  ];

  useEffect(() => {
    if (course && course.id) {
      fetch(`http://localhost:8000/api/v1/quizzes/course/${course.id}`)
        .then(res => res.json())
        .then(data => {
          if (Array.isArray(data) && data.length > 0 && data[0].questions) {
            setQuizQuestions(data[0].questions);
          } else {
            // API returned no quiz — try localStorage for custom courses
            const localQuiz = loadQuizFromLocalStorage(course.id);
            setQuizQuestions(localQuiz || defaultQuizFallback);
          }
        })
        .catch(err => {
          console.log('Error fetching quizzes from API:', err);
          // API failed — try localStorage for custom courses
          const localQuiz = loadQuizFromLocalStorage(course.id);
          setQuizQuestions(localQuiz || defaultQuizFallback);
        });
    }
  }, [course, initialProgress, userId]);

  // Construct full A-Z lessons if course is ASL Alphabet Basics
  const isAlphabetCourse = course?.title?.toLowerCase().includes('alphabet') || course?.id === 1;
  // Detect conversational / dynamic-words course
  const isConversationalCourse = course?.title?.toLowerCase().includes('conversational') || course?.title?.toLowerCase().includes('essential') || course?.id === 2;
  
  // Resolve lessons: direct modules → localStorage custom courses → default A-Z or dynamic words
  const resolveLessons = () => {
    if (isAlphabetCourse) return ALPHABET_LESSONS;
    if (isConversationalCourse) return DYNAMIC_WORD_LESSONS;
    if (course?.modules && course.modules.length > 0) {
      return course.modules.flatMap(module => module.lessons || []);
    }
    // Try loading full course data from localStorage (saved by CourseStudioModal)
    try {
      const customCourses = JSON.parse(localStorage.getItem('custom_published_courses') || '[]');
      const match = customCourses.find(c => c.id === course?.id || c.title === course?.title);
      if (match && match.modules && match.modules.length > 0) {
        return match.modules.flatMap(module => module.lessons || []);
      }
    } catch (e) {
      console.log('Error loading custom course lessons:', e);
    }
    return ALPHABET_LESSONS;
  };
  const lessons = resolveLessons();

  const currentLesson = lessons[activeLessonIndex] || lessons[0];
  const totalLessons = lessons.length;
  const progressPercent = Math.round((completedLessonIds.length / totalLessons) * 100);
  const quizUnlocked = progressPercent >= 100;

  useEffect(() => {
    if (!course || !lessons.length) return;
    const savedProgress = Number(localStorage.getItem(`course_progress_${userId}_${course.id}`) || initialProgress || 0);
    const completedCount = Math.min(lessons.length, Math.round((savedProgress / 100) * lessons.length));
    setCompletedLessonIds(lessons.slice(0, completedCount).map(lesson => lesson.id));
    setActiveLessonIndex(Math.min(completedCount, lessons.length - 1));
  }, [course?.id, initialProgress, userId, lessons.length]);

  if (!isOpen || !course) return null;

  const persistProgress = (nextCompletedIds, completedOverride = false) => {
    const nextPercent = totalLessons > 0 ? Math.round((nextCompletedIds.length / totalLessons) * 100) : 0;
    localStorage.setItem(`course_progress_${userId}_${course.id}`, String(nextPercent));
    if (onProgressUpdate) {
      onProgressUpdate(course.id, nextPercent, completedOverride || nextPercent >= 100);
    }
  };

  // Real-Time Gesture Match Callback with Auto-Progression
  const handleGestureAssessmentCompleted = (result) => {
    if (!result) return;

    if (result.is_correct || result.score >= 80) {
      const currentId = currentLesson.id;
      if (!completedLessonIds.includes(currentId)) {
        setCompletedLessonIds(prev => {
          const next = [...prev, currentId];
          persistProgress(next);
          return next;
        });
      }

      setCelebrationMsg(`Great job! You successfully learned '${currentLesson.target_sign}'.`);

      if (autoAdvance) {
        if (autoAdvanceTimerRef.current) clearTimeout(autoAdvanceTimerRef.current);

        autoAdvanceTimerRef.current = setTimeout(() => {
          setCelebrationMsg('');
          if (activeLessonIndex < totalLessons - 1) {
            setActiveLessonIndex(prev => prev + 1);
          } else {
            if (onClaimCertificate) {
              onClose();
              onClaimCertificate(course);
            }
          }
        }, 1800);
      }
    }
  };

  const handleCameraQuestionResult = (qId, result) => {
    if (result && (result.is_correct || result.score >= 80)) {
      setQuizAnswers({ ...quizAnswers, [qId]: 'PASSED' });
      setTimeout(() => {
        setActiveCameraQuestion(null);
      }, 1500);
    }
  };

  const handleNextLesson = () => {
    if (autoAdvanceTimerRef.current) clearTimeout(autoAdvanceTimerRef.current);
    setCelebrationMsg('');

    if (!completedLessonIds.includes(currentLesson.id)) {
      const nextCompleted = [...completedLessonIds, currentLesson.id];
      setCompletedLessonIds(nextCompleted);
      persistProgress(nextCompleted);
    }

    if (activeLessonIndex < totalLessons - 1) {
      setActiveLessonIndex(activeLessonIndex + 1);
    } else {
      if (onClaimCertificate) {
        onClose();
        onClaimCertificate(course);
      }
    }
  };

  const handlePrevLesson = () => {
    if (autoAdvanceTimerRef.current) clearTimeout(autoAdvanceTimerRef.current);
    setCelebrationMsg('');
    if (activeLessonIndex > 0) {
      setActiveLessonIndex(activeLessonIndex - 1);
    }
  };

  const handleQuizSubmit = (e) => {
    e.preventDefault();
    let correct = 0;
    quizQuestions.forEach(q => {
      if (q.question_type === 'CAMERA_GESTURE') {
        if (quizAnswers[q.id] === 'PASSED') correct++;
      } else {
        if (quizAnswers[q.id] === q.correct_option) correct++;
      }
    });
    const score = quizQuestions.length > 0 ? Math.round((correct / quizQuestions.length) * 100) : 100;
    setQuizResult({ score, passed: score >= 70 });
    if (score >= 70) {
      const allLessonIds = lessons.map(lesson => lesson.id);
      setCompletedLessonIds(allLessonIds);
      persistProgress(allLessonIds, true);
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-2 sm:p-6 bg-slate-900/70 backdrop-blur-md animate-fade-in text-slate-800 dark:text-slate-100">
      
      {/* Inline Quiz Camera Answering Modal Overlay */}
      {activeCameraQuestion && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md">
          <div className="w-full max-w-xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 shadow-2xl space-y-4">
            <div className="flex justify-between items-center border-b border-slate-100 dark:border-slate-800 pb-3">
              <div>
                <h4 className="font-bold text-slate-900 dark:text-white text-base">Live Camera Quiz Answer</h4>
                <p className="text-xs text-slate-500 dark:text-slate-400">Perform the ASL sign for '{activeCameraQuestion.target_sign}' to answer.</p>
              </div>
              <button 
                type="button" 
                onClick={() => setActiveCameraQuestion(null)}
                className="p-1 text-slate-400 hover:text-white rounded-full"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <CameraFeed
              key={activeCameraQuestion.target_sign}
              userId={String(userId)}
              signId={activeCameraQuestion.target_sign || 'A'}
              isQuizMode
              onAssessmentCompleted={(res) => handleCameraQuestionResult(activeCameraQuestion.id, res)}
            />
          </div>
        </div>
      )}

      <div className="w-full max-w-6xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl shadow-2xl overflow-hidden flex flex-col h-[92vh] max-h-[820px]">
        
        {/* Course Header */}
        <div className="px-6 py-3.5 bg-slate-900 dark:bg-slate-950 text-white flex items-center justify-between border-b border-slate-800 shrink-0">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-indigo-600/30 text-indigo-400 rounded-xl">
              <BookOpen className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-base text-white leading-tight">{course.title}</h3>
              <p className="text-xs text-slate-400">Complete the lessons, then take the gesture quiz</p>
            </div>
          </div>

          <div className="flex items-center space-x-4">
            {/* Auto-Advance Toggle */}
            <button
              type="button"
              onClick={() => setAutoAdvance(!autoAdvance)}
              className={`px-3 py-1.5 rounded-xl text-xs font-bold transition flex items-center gap-1.5 border ${
                autoAdvance 
                  ? 'bg-emerald-600/20 text-emerald-300 border-emerald-500/40' 
                  : 'bg-slate-800 text-slate-400 border-slate-700'
              }`}
              title="Automatically advance to next sign upon successful hand matching"
            >
              <Zap className={`w-3.5 h-3.5 ${autoAdvance ? 'text-emerald-400 animate-pulse' : 'text-slate-500'}`} />
              <span>{autoAdvance ? 'Auto-Advance ON' : 'Auto-Advance OFF'}</span>
            </button>

            {/* Course Progress */}
            <div className="hidden sm:flex items-center space-x-2">
              <span className="text-xs text-slate-400">Progress:</span>
              <div className="w-24 bg-slate-800 rounded-full h-2 overflow-hidden">
                <div className="bg-emerald-500 h-full transition-all duration-500" style={{ width: `${progressPercent}%` }}></div>
              </div>
              <span className="text-xs font-bold text-emerald-400">{progressPercent}%</span>
            </div>

            {progressPercent >= 100 && (
              <button
                type="button"
                onClick={() => {
                  onClose();
                  if (onClaimCertificate) onClaimCertificate(course);
                }}
                className="px-3.5 py-1.5 bg-amber-500 hover:bg-amber-600 text-white rounded-xl text-xs font-bold transition shadow-sm flex items-center gap-1.5 animate-pulse"
              >
                <Award className="w-4 h-4" /> Claim Certificate
              </button>
            )}

            <button 
              type="button" 
              onClick={onClose} 
              className="p-1.5 text-slate-400 hover:text-white rounded-full hover:bg-slate-800 transition"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Body Layout: Syllabus Sidebar + Live Gesture Learning Studio */}
        <div className="flex-1 flex flex-col md:flex-row overflow-hidden">
          
          {/* Syllabus Sidebar */}
          <aside className="w-full md:w-72 bg-slate-50 dark:bg-slate-900/60 border-r border-slate-200/80 dark:border-slate-800 p-4 overflow-y-auto shrink-0 space-y-3">
            <div className="flex justify-between items-center px-1">
              <h4 className="text-xs font-bold uppercase tracking-wider text-slate-500 dark:text-slate-400">
                {isConversationalCourse ? `Word Signs (${totalLessons})` : `A-Z Letter Pack (${totalLessons})`}
              </h4>
              <button
                type="button"
                onClick={() => setQuizMode(!quizMode)}
                className={`text-[11px] font-bold px-2 py-1 rounded-lg transition flex items-center gap-1 ${
                  quizMode ? 'bg-indigo-600 text-white' : 'bg-slate-200 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-300 dark:hover:bg-slate-700'
                }`}
              >
                <HelpCircle className="w-3 h-3" />
                {quizMode ? 'Lessons' : quizUnlocked ? 'Take Quiz' : 'Quiz Locked'}
              </button>
            </div>

            <div className="grid grid-cols-2 gap-1.5">
              {lessons.map((les, lIdx) => {
                const isActive = !quizMode && activeLessonIndex === lIdx;
                const isDone = completedLessonIds.includes(les.id);
                const isWord = isDynamicSign(les.target_sign);
                return (
                  <button
                    key={les.id || lIdx}
                    type="button"
                    onClick={() => {
                      setQuizMode(false);
                      setActiveLessonIndex(lIdx);
                      setCelebrationMsg('');
                    }}
                    className={`px-2.5 py-2 rounded-xl text-xs flex items-center justify-between transition-all ${
                      isActive 
                        ? 'bg-indigo-600 text-white font-bold shadow-sm' 
                        : isDone 
                        ? 'bg-emerald-50 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300 border border-emerald-200/60 dark:border-emerald-800/60 font-semibold'
                        : 'bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200/60 dark:hover:bg-slate-700/60 border border-slate-200/60 dark:border-slate-700/60 font-medium'
                    }`}
                  >
                    <span className="truncate pr-1">
                      {isWord ? les.title : `Letter ${les.target_sign}`}
                    </span>
                    {isDone && <CheckCircle className={`w-3.5 h-3.5 shrink-0 ${isActive ? 'text-white' : 'text-emerald-600 dark:text-emerald-400'}`} />}
                  </button>
                );
              })}
            </div>
          </aside>

          {/* Main Studio View */}
          <main className="flex-1 p-4 sm:p-6 overflow-y-auto flex flex-col justify-between space-y-4">
            {!quizMode ? (
              <>
                {/* Lesson & Gesture Studio Header */}
                <div className="space-y-4">
                  
                  {/* Celebratory Banner on Successful Sign Match */}
                  {celebrationMsg && (
                    <div className="p-3.5 bg-emerald-50 dark:bg-emerald-950/80 border-2 border-emerald-400 dark:border-emerald-500 text-emerald-900 dark:text-emerald-200 rounded-2xl font-bold text-sm flex items-center justify-between shadow-sm animate-bounce">
                      <div className="flex items-center gap-2">
                        <Sparkles className="w-5 h-5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                        <span>{celebrationMsg}</span>
                      </div>
                      {autoAdvance && <span className="text-xs text-emerald-700 dark:text-emerald-300 font-semibold">Auto-advancing in 1.5s...</span>}
                    </div>
                  )}

                  <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
                    <div>
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className="px-2.5 py-0.5 bg-indigo-50 dark:bg-indigo-950/80 text-indigo-700 dark:text-indigo-300 rounded-full text-xs font-extrabold uppercase tracking-wider">
                          {isDynamicSign(currentLesson.target_sign)
                            ? `${currentLesson.title} (${activeLessonIndex + 1} of ${totalLessons})`
                            : `Letter ${currentLesson.target_sign} (${activeLessonIndex + 1} of ${totalLessons})`}
                        </span>
                        {isDynamicSign(currentLesson.target_sign) && (
                          <span className="px-2 py-0.5 bg-violet-100 dark:bg-violet-950 text-violet-700 dark:text-violet-300 rounded-full text-[10px] font-extrabold uppercase tracking-wider flex items-center gap-1">
                            <MoveRight className="w-3 h-3" /> Motion Sign
                          </span>
                        )}
                      </div>
                      <h2 className="text-xl font-extrabold text-slate-900 dark:text-white mt-1">{currentLesson.title}</h2>
                      <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{currentLesson.content}</p>
                    </div>

                    <div className="flex items-center gap-2">
                      <button
                        type="button"
                        disabled={activeLessonIndex === 0}
                        onClick={handlePrevLesson}
                        className="p-2 rounded-xl text-slate-600 dark:text-slate-300 border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 disabled:opacity-30 transition"
                        title="Previous Sign"
                      >
                        <ArrowLeft className="w-4 h-4" />
                      </button>

                      <button
                        type="button"
                        onClick={handleNextLesson}
                        className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white text-xs font-bold rounded-xl shadow-sm transition flex items-center gap-1.5 hover:-translate-y-0.5"
                      >
                        <span>Next Sign</span>
                        <ArrowRight className="w-4 h-4" />
                      </button>
                    </div>
                  </div>

                  {/* Two-Column Studio Grid: Left Visual Guide | Right Embedded Camera Feed */}
                  <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 items-start">
                                 {/* Left Card: Target Sign Visual Guide */}
                    <div className="lg:col-span-1 bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60 rounded-2xl p-5 space-y-4 text-center">
                      <h4 className="text-xs font-bold text-slate-400 uppercase tracking-wider">Reference Sign Guide</h4>
                      
                      {/* Dynamic sign motion indicator */}
                      {isDynamicSign(currentLesson.target_sign) && (
                        <div className="flex items-center gap-2 p-2.5 bg-violet-50 dark:bg-violet-950/60 border border-violet-200 dark:border-violet-800 rounded-xl text-violet-800 dark:text-violet-300 text-[11px] font-semibold">
                          <MoveRight className="w-4 h-4 shrink-0 text-violet-500 animate-pulse" />
                          <span>Perform the full hand movement — this is a <strong>motion sign</strong>, not a static hold.</span>
                        </div>
                      )}

                      {/* Reference image — dynamic words use /signs/dynamic/{word}.png, letters use /signs/{LETTER}.png */}
                      <div className="aspect-[4/3] w-full bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl flex flex-col items-center justify-center overflow-hidden p-2 relative">
                        {isDynamicSign(currentLesson.target_sign) ? (
                          <img
                            src={`/signs/dynamic/${(currentLesson.target_sign || 'hello').toLowerCase()}.png`}
                            alt={`ASL Dynamic Sign: ${currentLesson.title}`}
                            className="h-full w-full object-contain drop-shadow-sm"
                            onError={(e) => {
                              e.currentTarget.style.display = 'none';
                              e.currentTarget.nextSibling.style.display = 'flex';
                            }}
                          />
                        ) : (
                          <img
                            src={`/signs/${(currentLesson.target_sign || 'A').toUpperCase()}.png`}
                            alt={`ASL Letter Sign: ${currentLesson.target_sign}`}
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
                          className="absolute inset-0 flex flex-col items-center justify-center text-slate-400 dark:text-slate-500 text-5xl font-black select-none"
                        >
                          <Hand className="w-16 h-16 mb-2 opacity-30" />
                          <span className="text-lg font-bold text-slate-500 dark:text-slate-400">{currentLesson.title}</span>
                        </div>
                      </div>

                      <div className="space-y-1">
                        <span className="text-xl font-extrabold text-indigo-700 dark:text-indigo-400">Target: "{currentLesson.title}"</span>
                        <p className="text-xs text-slate-500 dark:text-slate-400 font-medium">
                          {isDynamicSign(currentLesson.target_sign)
                            ? 'Perform the full gesture motion in front of the camera.'
                            : 'Align your hand inside the camera guide box on the right.'}
                        </p>
                      </div>

                      <div className="p-3 bg-white dark:bg-slate-800 rounded-xl border border-slate-200/80 dark:border-slate-700/80 text-left text-xs text-slate-600 dark:text-slate-300 space-y-1">
                        <p className="font-bold text-slate-800 dark:text-slate-200">Learning Tips:</p>
                        <ul className="list-disc pl-4 space-y-1">
                          {isDynamicSign(currentLesson.target_sign) ? (
                            <>
                              <li>Record Attempt, then perform the full motion.</li>
                              <li>Keep your hand clearly visible throughout.</li>
                              <li>Press Analyze Sign after completing the motion.</li>
                            </>
                          ) : (
                            <>
                              <li>Hold hand steady facing camera.</li>
                              <li>Use the visual reference to shape your hand.</li>
                              <li>Auto-advances once 80%+ accuracy is held.</li>
                            </>
                          )}
                        </ul>
                      </div>
                    </div>

                    {/* Right Card: Embedded Live Camera Feed */}
                    <div className="lg:col-span-2 bg-white dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700/80 rounded-2xl p-4 shadow-sm">
                      <CameraFeed 
                        key={currentLesson.target_sign}
                        userId={String(userId)}
                        signId={currentLesson.target_sign} 
                        onAssessmentCompleted={handleGestureAssessmentCompleted} 
                      />
                    </div>

                  </div>

                </div>
              </>
            ) : (
              /* Advanced Interactive Quiz View (Camera Questions & Visual Choice MCQs) */
              <div className="space-y-6">
                <div className="border-b border-slate-100 dark:border-slate-800 pb-3">
                  <h2 className="text-xl font-bold text-slate-900 dark:text-white">Course Assessment Quiz</h2>
                  <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Answer the questions below using camera gesture recognition, visual sign guides, or text choices.</p>
                </div>

                {!quizUnlocked ? (
                  <div className="p-6 rounded-2xl border border-amber-200 dark:border-amber-800 bg-amber-50 dark:bg-amber-950/40 text-amber-900 dark:text-amber-200 text-center space-y-3">
                    <h3 className="text-lg font-bold">Complete all lessons to unlock this quiz</h3>
                    <p className="text-xs">Current course progress is {progressPercent}%.</p>
                    <button
                      type="button"
                      onClick={() => setQuizMode(false)}
                      className="px-4 py-2 bg-amber-600 hover:bg-amber-700 text-white rounded-xl text-xs font-bold"
                    >
                      Return to Lessons
                    </button>
                  </div>
                ) : quizResult ? (
                  <div className={`p-6 rounded-2xl border text-center space-y-4 ${
                    quizResult.passed ? 'bg-emerald-50 dark:bg-emerald-950/60 border-emerald-200 dark:border-emerald-800 text-emerald-900 dark:text-emerald-200' : 'bg-rose-50 dark:bg-rose-950/60 border-rose-200 dark:border-rose-800 text-rose-900 dark:text-rose-200'
                  }`}>
                    <h3 className="text-2xl font-bold">{quizResult.passed ? 'Congratulations! You Passed!' : 'Keep Reviewing!'}</h3>
                    <p className="text-lg">Your Score: <strong>{quizResult.score}%</strong></p>
                    <p className="text-xs">
                      {quizResult.passed 
                        ? 'You passed the integrated course quiz requirement!' 
                        : 'Review the lessons and attempt the quiz again.'}
                    </p>
                    <button
                      type="button"
                      onClick={() => setQuizResult(null)}
                      className="px-4 py-2 bg-slate-900 dark:bg-slate-100 text-white dark:text-slate-900 rounded-xl text-xs font-bold"
                    >
                      Retake Quiz
                    </button>
                  </div>
                ) : (
                  <form onSubmit={handleQuizSubmit} className="space-y-6">
                    {quizQuestions.map((q, idx) => {
                      const isCameraType = q.question_type === 'CAMERA_GESTURE';
                      const isVisualType = q.question_type === 'VISUAL_IMAGE';
                      const isAnsweredCamera = quizAnswers[q.id] === 'PASSED';

                      return (
                        <div key={q.id || idx} className="p-5 rounded-2xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/40 space-y-4">
                          <div className="flex justify-between items-start">
                            <div>
                              <span className={`px-2.5 py-0.5 rounded text-[10px] font-extrabold uppercase tracking-wider ${
                                isCameraType ? 'bg-violet-100 dark:bg-violet-950 text-violet-700 dark:text-violet-300' : 'bg-indigo-100 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300'
                              }`}>
                                {isCameraType ? '📷 Live Camera Gesture Answer' : isVisualType ? '🖼️ Visual Sign Choice' : '📝 Multiple Choice'}
                              </span>
                              <p className="font-bold text-sm text-slate-900 dark:text-white mt-1">{idx + 1}. {q.question_text}</p>
                            </div>
                          </div>

                          {/* Render Camera Gesture Recognition Question */}
                          {isCameraType ? (
                            <div className="pt-2">
                              {isAnsweredCamera ? (
                                <div className="p-3 bg-emerald-50 dark:bg-emerald-950/80 border border-emerald-300 text-emerald-800 dark:text-emerald-200 rounded-xl font-bold text-xs flex items-center gap-2">
                                  <CheckCircle className="w-4 h-4 text-emerald-600 dark:text-emerald-400" />
                                  <span>Sign '{q.target_sign}' Verified Correctly via Camera!</span>
                                </div>
                              ) : (
                                <button
                                  type="button"
                                  onClick={() => setActiveCameraQuestion(q)}
                                  className="px-5 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-bold shadow-sm transition flex items-center gap-2 hover:-translate-y-0.5"
                                >
                                  <Camera className="w-4 h-4" /> Open Camera & Perform Sign '{q.target_sign}'
                                </button>
                              )}
                            </div>
                          ) : isVisualType ? (
                            /* Render Visual Image Choice MCQs */
                            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs pt-1">
                              {['A', 'B', 'C', 'D'].map(opt => {
                                const signVal = q[`option_${opt.toLowerCase()}`] || opt;
                                const isSelected = quizAnswers[q.id] === opt;
                                return (
                                  <button
                                    key={opt}
                                    type="button"
                                    onClick={() => setQuizAnswers({ ...quizAnswers, [q.id]: opt })}
                                    className={`p-3 rounded-2xl border text-center font-medium transition flex flex-col items-center gap-2 ${
                                      isSelected 
                                        ? 'bg-indigo-600 text-white border-indigo-600 font-bold shadow-md' 
                                        : 'bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 border-slate-200 dark:border-slate-700 hover:border-indigo-300'
                                    }`}
                                  >
                                    <div className="w-20 h-16 bg-slate-100 dark:bg-slate-700 rounded-xl overflow-hidden flex items-center justify-center p-1">
                                      <img 
                                        src={`/signs/${signVal.toUpperCase()}.png`}
                                        alt={`Option ${opt}`}
                                        className="h-full object-contain"
                                        onError={(e) => {
                                          e.currentTarget.style.display = 'none';
                                        }}
                                      />
                                    </div>
                                    <span>Option {opt} ({signVal})</span>
                                  </button>
                                );
                              })}
                            </div>
                          ) : (
                            /* Render Text MCQs */
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
                              {['A', 'B', 'C', 'D'].map(opt => {
                                const key = `option_${opt.toLowerCase()}`;
                                const isSelected = quizAnswers[q.id] === opt;
                                return (
                                  <button
                                    key={opt}
                                    type="button"
                                    onClick={() => setQuizAnswers({ ...quizAnswers, [q.id]: opt })}
                                    className={`p-3 rounded-xl border text-left font-medium transition ${
                                      isSelected 
                                        ? 'bg-indigo-600 text-white border-indigo-600 font-bold' 
                                        : 'bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-200 border-slate-200 dark:border-slate-700 hover:border-indigo-300'
                                    }`}
                                  >
                                    {opt}. {q[key]}
                                  </button>
                                );
                              })}
                            </div>
                          )}
                        </div>
                      );
                    })}

                    <button
                      type="submit"
                      className="w-full py-3 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl font-bold text-sm shadow-sm transition"
                    >
                      Submit Integrated Quiz Answers
                    </button>
                  </form>
                )}
              </div>
            )}
          </main>

        </div>
      </div>
    </div>
  );
}
