import React, { useState } from 'react';
import { X, Plus, HelpCircle, CheckCircle, Save, Zap, BookOpen, Clock, Camera, Image as ImageIcon, Trash2 } from 'lucide-react';
import { getCurrentUserId, getCurrentUserRole, saveCourseToRegistry } from '../utils/courseCatalog';

const ALL_LETTERS = ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M', 'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'U', 'V', 'W', 'X', 'Y', 'Z'];
const ALL_WORDS = ['drink', 'eat', 'friend', 'goodbye', 'happy', 'hello', 'help', 'more', 'no', 'please', 'sad', 'sorry', 'yes'];

export function CourseStudioModal({ isOpen, onClose, onCourseCreated, creatorRole, creatorUserId }) {
  const [title, setTitle] = useState('');
  const [level, setLevel] = useState('Beginner');
  const [estimatedTime, setEstimatedTime] = useState('2 Hours');
  const [description, setDescription] = useState('');
  
  // Selected signs array
  const [selectedSigns, setSelectedSigns] = useState(['A', 'B', 'C']);
  
  // Integrated Quiz Questions
  const [quizQuestions, setQuizQuestions] = useState([
    {
      id: 1,
      question_type: 'CAMERA_GESTURE',
      question_text: "Show the ASL gesture for Letter 'A' to your webcam.",
      target_sign: 'A',
      option_a: 'A',
      option_b: 'B',
      option_c: 'C',
      option_d: 'D',
      correct_option: 'A'
    },
    {
      id: 2,
      question_type: 'VISUAL_IMAGE',
      question_text: "Which image correctly shows the ASL sign for Letter B?",
      target_sign: 'B',
      option_a: 'A',
      option_b: 'B',
      option_c: 'C',
      option_d: 'D',
      correct_option: 'B'
    }
  ]);

  const [submitting, setSubmitting] = useState(false);
  const [statusMsg, setStatusMsg] = useState('');

  if (!isOpen) return null;

  const effectiveRole = creatorRole || getCurrentUserRole();
  const effectiveUserId = Number(creatorUserId || getCurrentUserId());
  const isAdminAuthor = effectiveRole === 'Admin';

  // Quick Action: Add complete A-Z pack
  const handleAddFullAlphabetPack = () => {
    setSelectedSigns([...ALL_LETTERS]);
    if (!title) setTitle('ASL Complete A-Z Master Pack');
  };

  const handleToggleSign = (sign) => {
    if (selectedSigns.includes(sign)) {
      setSelectedSigns(selectedSigns.filter(s => s !== sign));
    } else {
      setSelectedSigns([...selectedSigns, sign]);
    }
  };

  const handleAddQuestion = (type = 'CAMERA_GESTURE') => {
    setQuizQuestions([
      ...quizQuestions,
      {
        id: Date.now() + Math.random(),
        question_type: type,
        question_text: type === 'CAMERA_GESTURE' ? "Show the ASL sign to camera" : "Select the correct sign",
        target_sign: selectedSigns[0] || 'A',
        option_a: 'A',
        option_b: 'B',
        option_c: 'C',
        option_d: 'D',
        correct_option: 'A'
      }
    ]);
  };

  const saveToLocalStorage = (courseObj) => {
    try {
      saveCourseToRegistry(courseObj);

      // Save quiz to localStorage
      const quizObj = {
        course_id: courseObj.id,
        title: `${courseObj.title} Assessment Quiz`,
        questions: quizQuestions
      };
      localStorage.setItem(`custom_quiz_${courseObj.id}`, JSON.stringify(quizObj));
    } catch (e) {
      console.log('LocalStorage save warning:', e);
    }
  };

  const handlePublishCourse = (e) => {
    e.preventDefault();
    if (!title || selectedSigns.length === 0) {
      setStatusMsg('Please provide a course title and select at least one sign.');
      return;
    }

    setSubmitting(true);

    const lessonsPayload = selectedSigns.map((sign, idx) => ({
      id: idx + 1,
      title: sign.length > 1 ? sign.charAt(0).toUpperCase() + sign.slice(1) : `Fingerspelling Letter ${sign}`,
      target_sign: sign,
      sign_type: sign.length > 1 ? 'Word' : 'Letter',
      order_index: idx + 1,
      content: sign.length > 1 ? `Master the ASL hand motion for '${sign}'.` : `Master the ASL hand shape for sign '${sign}'.`
    }));

    const newCourseObj = {
      id: Date.now(),
      title,
      description: description || `Complete ASL curriculum covering ${selectedSigns.length} signs.`,
      level,
      estimated_time: estimatedTime,
      lessons_count: selectedSigns.length,
      modules_count: 1,
      created_by_id: effectiveUserId,
      created_by_role: effectiveRole,
      is_approved: isAdminAuthor,
      status: isAdminAuthor ? 'approved' : 'pending_review',
      modules: [
        {
          id: 1,
          title: `${title} - Core Practical Module`,
          order_index: 1,
          lessons: lessonsPayload
        }
      ]
    };

    // Save to local storage for instant multi-role catalog availability
    saveToLocalStorage(newCourseObj);

    // Attempt API POST
    fetch('http://localhost:8000/api/v1/courses/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        title,
        description: newCourseObj.description,
        level,
        estimated_time: estimatedTime,
        created_by_id: effectiveUserId,
        is_approved: isAdminAuthor,
        modules: newCourseObj.modules
      })
    })
      .then(res => res.json())
      .then(createdCourse => {
        const finalCourse = {
          ...newCourseObj,
          id: createdCourse.id || newCourseObj.id,
          is_approved: createdCourse.is_approved ?? newCourseObj.is_approved,
          status: (createdCourse.is_approved ?? newCourseObj.is_approved) ? 'approved' : 'pending_review'
        };
        saveToLocalStorage(finalCourse);

        // Save quiz payload
        const quizPayload = {
          course_id: finalCourse.id,
          title: `${title} Assessment Quiz`,
          passing_score: 70,
          questions: quizQuestions
        };

        fetch('http://localhost:8000/api/v1/quizzes/', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(quizPayload)
        }).catch(err => console.log('Quiz sync offline:', err));

        setStatusMsg(isAdminAuthor
          ? `Course '${title}' published to the learner catalog.`
          : `Course '${title}' submitted for admin approval.`
        );
        if (onCourseCreated) onCourseCreated(finalCourse);
        setTimeout(() => {
          onClose();
        }, 1200);
      })
      .catch(err => {
        console.log('Course creation offline fallback:', err);
        if (onCourseCreated) onCourseCreated(newCourseObj);
        setStatusMsg(isAdminAuthor
          ? `Course '${title}' saved as approved in the local catalog.`
          : `Course '${title}' saved as pending admin approval.`
        );
        setTimeout(() => {
          onClose();
        }, 1200);
      });
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-2 sm:p-6 bg-slate-900/70 backdrop-blur-md animate-fade-in text-slate-800 dark:text-slate-100">
      <div className="w-full max-w-4xl bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl shadow-2xl overflow-hidden flex flex-col h-[90vh] max-h-[820px]">
        
        {/* Header */}
        <div className="px-6 py-4 bg-slate-900 dark:bg-slate-950 text-white flex items-center justify-between shrink-0 border-b border-slate-800">
          <div className="flex items-center space-x-3">
            <div className="p-2 bg-indigo-600/30 text-indigo-400 rounded-xl">
              <BookOpen className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-bold text-lg text-white">Course Creator Studio</h3>
              <p className="text-xs text-slate-400">
                {isAdminAuthor ? 'Create and publish approved ASL curriculum' : 'Create ASL curriculum for admin review'}
              </p>
            </div>
          </div>

          <button type="button" onClick={onClose} className="p-1.5 text-slate-400 hover:text-white rounded-full hover:bg-slate-800 transition">
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Body Form */}
        <form onSubmit={handlePublishCourse} className="p-6 overflow-y-auto space-y-6 flex-1 text-sm">
          
          {statusMsg && (
            <div className="p-3 bg-emerald-50 dark:bg-emerald-950/60 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300 rounded-xl font-bold text-xs flex items-center gap-2">
              <CheckCircle className="w-4 h-4 text-emerald-600 dark:text-emerald-400" /> {statusMsg}
            </div>
          )}

          {/* Section 1: Course Info */}
          <div className="space-y-4">
            <h4 className="font-bold text-sm text-indigo-700 dark:text-indigo-400 uppercase tracking-wider">1. Course Details & Completion Deadline</h4>
            
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="md:col-span-2">
                <label className="block font-bold text-slate-800 dark:text-slate-200 mb-1">Course Title</label>
                <input 
                  type="text"
                  value={title}
                  onChange={(e) => setTitle(e.target.value)}
                  placeholder="e.g. ASL Conversational Pack 101"
                  className="w-full p-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl focus:ring-2 focus:ring-indigo-500 text-slate-900 dark:text-white outline-none"
                  required
                />
              </div>

              <div>
                <label className="block font-bold text-slate-800 dark:text-slate-200 mb-1">Difficulty Level</label>
                <select 
                  value={level}
                  onChange={(e) => setLevel(e.target.value)}
                  className="w-full p-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl focus:ring-2 focus:ring-indigo-500 text-slate-900 dark:text-white outline-none font-medium"
                >
                  <option value="Beginner" className="dark:bg-slate-800">Beginner</option>
                  <option value="Intermediate" className="dark:bg-slate-800">Intermediate</option>
                  <option value="Advanced" className="dark:bg-slate-800">Advanced</option>
                </select>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div>
                <label className="block font-bold text-slate-800 dark:text-slate-200 mb-1">Estimated Time / Deadline</label>
                <input 
                  type="text"
                  value={estimatedTime}
                  onChange={(e) => setEstimatedTime(e.target.value)}
                  placeholder="e.g. 2 Hours, 5 Days"
                  className="w-full p-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl focus:ring-2 focus:ring-indigo-500 text-slate-900 dark:text-white outline-none"
                  required
                />
              </div>

              <div className="md:col-span-2">
                <label className="block font-bold text-slate-800 dark:text-slate-200 mb-1">Course Overview Description</label>
                <input 
                  type="text"
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  placeholder="Detailed summary of sign curriculum and practical objectives..."
                  className="w-full p-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl focus:ring-2 focus:ring-indigo-500 text-slate-900 dark:text-white outline-none"
                />
              </div>
            </div>
          </div>

          {/* Section 2: Signs Selection */}
          <div className="pt-4 border-t border-slate-100 dark:border-slate-800 space-y-4">
            <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2">
              <div>
                <h4 className="font-bold text-sm text-indigo-700 dark:text-indigo-400 uppercase tracking-wider">2. Select ASL Learning Signs ({selectedSigns.length} Selected)</h4>
                <p className="text-xs text-slate-500 dark:text-slate-400">Pick individual letters or auto-populate the full 26-letter manual alphabet.</p>
              </div>

              <button
                type="button"
                onClick={handleAddFullAlphabetPack}
                className="px-3.5 py-1.5 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-bold shadow-sm transition flex items-center gap-1.5 animate-pulse"
              >
                <Zap className="w-4 h-4 fill-current" /> Add Complete A-Z Pack (26 Signs)
              </button>
            </div>

            <div className="flex flex-wrap gap-1.5 p-3 bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700 rounded-2xl max-h-40 overflow-y-auto">
              <div className="w-full mb-1 text-xs font-bold text-slate-500 uppercase">Alphabet (Static)</div>
              {ALL_LETTERS.map(letter => {
                const isSelected = selectedSigns.includes(letter);
                return (
                  <button
                    key={letter}
                    type="button"
                    onClick={() => handleToggleSign(letter)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-bold transition ${
                      isSelected 
                        ? 'bg-indigo-600 text-white shadow-sm' 
                        : 'bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-700 hover:border-indigo-400'
                    }`}
                  >
                    Letter {letter}
                  </button>
                );
              })}
              <div className="w-full mt-2 mb-1 text-xs font-bold text-slate-500 uppercase">Words (Dynamic)</div>
              {ALL_WORDS.map(word => {
                const isSelected = selectedSigns.includes(word);
                return (
                  <button
                    key={word}
                    type="button"
                    onClick={() => handleToggleSign(word)}
                    className={`px-3 py-1.5 rounded-xl text-xs font-bold transition flex items-center gap-1 ${
                      isSelected 
                        ? 'bg-violet-600 text-white shadow-sm' 
                        : 'bg-white dark:bg-slate-800 text-slate-700 dark:text-slate-300 border border-slate-200 dark:border-slate-700 hover:border-violet-400'
                    }`}
                  >
                    {word.charAt(0).toUpperCase() + word.slice(1)}
                  </button>
                );
              })}
            </div>
          </div>

          {/* Section 3: Integrated End-of-Course Quiz */}
          <div className="pt-4 border-t border-slate-100 dark:border-slate-800 space-y-4">
            <div className="flex justify-between items-center">
              <div>
                <h4 className="font-bold text-sm text-indigo-700 dark:text-indigo-400 uppercase tracking-wider">3. Gesture Assessment Setup ({quizQuestions.length} Questions)</h4>
                <p className="text-xs text-slate-500 dark:text-slate-400">Use camera gesture checks or visual sign choices. Learner quizzes avoid human or voice feedback.</p>
              </div>

              <div className="flex items-center gap-2">
                <button
                  type="button"
                  onClick={() => handleAddQuestion('CAMERA_GESTURE')}
                  className="px-3 py-1.5 bg-indigo-50 dark:bg-indigo-950/80 text-indigo-700 dark:text-indigo-300 hover:bg-indigo-100 rounded-xl font-bold text-xs flex items-center gap-1"
                >
                  <Camera className="w-3.5 h-3.5" /> + Camera Question
                </button>
                <button
                  type="button"
                  onClick={() => handleAddQuestion('VISUAL_IMAGE')}
                  className="px-3 py-1.5 bg-indigo-50 dark:bg-indigo-950/80 text-indigo-700 dark:text-indigo-300 hover:bg-indigo-100 rounded-xl font-bold text-xs flex items-center gap-1"
                >
                  <ImageIcon className="w-3.5 h-3.5" /> + Visual Image Question
                </button>
              </div>
            </div>

            {quizQuestions.map((q, idx) => (
              <div key={q.id || idx} className="p-4 bg-slate-50 dark:bg-slate-800/60 rounded-2xl border border-slate-200 dark:border-slate-700/60 space-y-3">
                <div className="flex justify-between items-center">
                  <div className="flex items-center space-x-2">
                    <span className="font-bold text-xs text-indigo-700 dark:text-indigo-400 uppercase">Question #{idx + 1}</span>
                    <span className={`px-2 py-0.5 rounded text-[10px] font-extrabold uppercase tracking-wider ${
                      q.question_type === 'CAMERA_GESTURE' ? 'bg-violet-100 dark:bg-violet-950 text-violet-700 dark:text-violet-300' : 'bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300'
                    }`}>
                      {q.question_type === 'CAMERA_GESTURE' ? '📷 Real-Time Camera Gesture' : '🖼️ Visual Image Choices'}
                    </span>
                  </div>

                  {quizQuestions.length > 1 && (
                    <button
                      type="button"
                      onClick={() => setQuizQuestions(quizQuestions.filter((_, i) => i !== idx))}
                      className="text-slate-400 hover:text-rose-600 p-1"
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>

                <div>
                  <input
                    type="text"
                    value={q.question_text}
                    onChange={(e) => {
                      const updated = [...quizQuestions];
                      updated[idx].question_text = e.target.value;
                      setQuizQuestions(updated);
                    }}
                    placeholder="Enter question prompt..."
                    className="w-full p-2 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-xs font-semibold text-slate-900 dark:text-white outline-none"
                    required
                  />
                </div>

                {q.question_type === 'CAMERA_GESTURE' ? (
                  <div className="flex items-center space-x-3 text-xs bg-indigo-50/50 dark:bg-indigo-950/40 p-2.5 rounded-xl border border-indigo-100 dark:border-indigo-900">
                    <span className="font-bold text-slate-700 dark:text-slate-300">Target Sign for Camera Evaluation:</span>
                    <select
                      value={q.target_sign}
                      onChange={(e) => {
                        const updated = [...quizQuestions];
                        updated[idx].target_sign = e.target.value;
                        setQuizQuestions(updated);
                      }}
                      className="p-1.5 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg text-xs font-bold text-indigo-700 dark:text-indigo-300"
                    >
                      {selectedSigns.map(s => (
                        <option key={s} value={s}>Sign '{s}'</option>
                      ))}
                    </select>
                  </div>
                ) : (
                  <div className="grid grid-cols-2 gap-2 text-xs">
                    {['a', 'b', 'c', 'd'].map(opt => {
                      const key = `option_${opt}`;
                      return (
                        <input
                          key={opt}
                          type="text"
                          value={q[key]}
                          onChange={(e) => {
                            const updated = [...quizQuestions];
                            updated[idx][key] = e.target.value;
                            setQuizQuestions(updated);
                          }}
                          placeholder={`Option ${opt.toUpperCase()} (e.g. ${opt.toUpperCase()})`}
                          className="p-2 bg-white dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-slate-900 dark:text-white outline-none"
                          required
                        />
                      );
                    })}
                  </div>
                )}
              </div>
            ))}
          </div>

          {/* Footer Submit */}
          <div className="pt-4 border-t border-slate-100 dark:border-slate-800 flex justify-end gap-3">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-200 rounded-xl font-semibold text-xs"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="px-6 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl font-bold text-xs shadow-sm flex items-center gap-1.5 disabled:opacity-50"
            >
              <Save className="w-4 h-4" /> {submitting ? 'Saving...' : isAdminAuthor ? 'Publish Course to Catalog' : 'Submit Course for Approval'}
            </button>
          </div>

        </form>
      </div>
    </div>
  );
}
