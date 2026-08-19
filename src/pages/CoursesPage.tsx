import React, { useState } from 'react';
import { 
  BookOpen, Hand, MessageSquare, Users, GraduationCap, 
  Briefcase, Sparkles, Clock, CheckCircle2, ChevronRight, Play 
} from 'lucide-react';
import { INITIAL_COURSES } from '../services/api';
import { Course, Sign } from '../types';
import { useAuth } from '../context/AuthContext';

interface CoursesPageProps {
  onSelectSign: (sign: Sign) => void;
  onNavigate: (page: string) => void;
}

export const CoursesPage: React.FC<CoursesPageProps> = ({ onSelectSign, onNavigate }) => {
  const { masteredSignIds } = useAuth();
  const [selectedCategory, setSelectedCategory] = useState<string>('All');
  const [expandedCourseId, setExpandedCourseId] = useState<number | null>(1);

  const categories = [
    'All',
    'Beginner Sign Language',
    'Everyday Communication',
    'Intermediate Sign Language',
    'Educational Vocabulary',
    'Professional Communication',
    'Advanced Sign Language'
  ];

  const filteredCourses = selectedCategory === 'All' 
    ? INITIAL_COURSES 
    : INITIAL_COURSES.filter(c => c.category === selectedCategory);

  const getCategoryIcon = (iconName: string) => {
    switch (iconName) {
      case 'Hand': return <Hand className="w-5 h-5 text-teal-400" />;
      case 'MessageSquare': return <MessageSquare className="w-5 h-5 text-sky-400" />;
      case 'Users': return <Users className="w-5 h-5 text-indigo-400" />;
      case 'GraduationCap': return <GraduationCap className="w-5 h-5 text-amber-400" />;
      case 'Briefcase': return <Briefcase className="w-5 h-5 text-emerald-400" />;
      default: return <Sparkles className="w-5 h-5 text-purple-400" />;
    }
  };

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 animate-in fade-in">
      
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white tracking-tight">
            Curriculum & Sign Library
          </h1>
          <p className="text-sm text-slate-400 mt-1">
            Explore 6 standardized ASL categories with interactive anatomical articulation cues.
          </p>
        </div>

        <button
          onClick={() => onNavigate('practice')}
          className="px-5 py-2.5 rounded-xl font-bold text-xs bg-teal-500 hover:bg-teal-400 text-slate-950 flex items-center space-x-2 shadow-lg shadow-teal-500/20 self-start md:self-auto"
        >
          <Play className="w-4 h-4 fill-slate-950" />
          <span>Launch Free Practice</span>
        </button>
      </div>

      {/* Category Filter Pills */}
      <div className="flex items-center space-x-2 overflow-x-auto pb-2 scrollbar-none">
        {categories.map((cat) => (
          <button
            key={cat}
            onClick={() => setSelectedCategory(cat)}
            className={`px-4 py-2 rounded-xl text-xs font-semibold whitespace-nowrap transition ${
              selectedCategory === cat
                ? 'bg-teal-500 text-slate-950 shadow-md shadow-teal-500/20'
                : 'bg-slate-900 text-slate-400 hover:text-white hover:bg-slate-800 border border-slate-800'
            }`}
          >
            {cat}
          </button>
        ))}
      </div>

      {/* Courses List */}
      <div className="grid grid-cols-1 gap-6">
        {filteredCourses.map((course) => {
          const isExpanded = expandedCourseId === course.id;
          return (
            <div 
              key={course.id} 
              className="bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl transition"
            >
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
                <div className="flex items-start space-x-4">
                  <div className="w-12 h-12 rounded-2xl bg-slate-950 border border-slate-800 flex items-center justify-center flex-shrink-0">
                    {getCategoryIcon(course.icon)}
                  </div>
                  <div>
                    <div className="flex items-center space-x-2">
                      <span className="text-[10px] font-bold uppercase tracking-wider bg-slate-800 px-2 py-0.5 rounded text-teal-400">
                        {course.category}
                      </span>
                      <span className="text-xs text-slate-500">• {course.level}</span>
                    </div>
                    <h3 className="text-lg font-bold text-white mt-1">{course.title}</h3>
                    <p className="text-xs text-slate-400 mt-1 max-w-2xl">{course.description}</p>
                  </div>
                </div>

                <div className="flex items-center space-x-3 self-end sm:self-center">
                  <div className="text-right hidden sm:block">
                    <span className="text-xs text-slate-400 flex items-center space-x-1">
                      <Clock className="w-3.5 h-3.5 text-slate-500" />
                      <span>{course.estimated_hours} Hours</span>
                    </span>
                  </div>
                  <button
                    onClick={() => setExpandedCourseId(isExpanded ? null : course.id)}
                    className="px-4 py-2 rounded-xl text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 border border-slate-700 transition"
                  >
                    {isExpanded ? 'Hide Modules' : 'View Signs'}
                  </button>
                </div>
              </div>

              {/* Expanded Modules & Signs */}
              {isExpanded && (
                <div className="mt-6 pt-6 border-t border-slate-800/80 space-y-6">
                  {course.modules.length === 0 ? (
                    <div className="text-center py-6 text-slate-400 text-xs bg-slate-950/40 rounded-2xl border border-slate-800">
                      No modules currently listed for this course.
                    </div>
                  ) : (
                    course.modules.map((mod) => (
                      <div key={mod.id} className="space-y-4">
                        <h4 className="text-sm font-bold text-slate-300">{mod.title}</h4>
                        
                        {mod.lessons.map((lesson) => (
                          <div key={lesson.id} className="bg-slate-950/60 rounded-2xl p-4 border border-slate-800/80 space-y-4">
                            <div className="flex items-center justify-between">
                              <span className="text-xs font-semibold text-teal-300">{lesson.title}</span>
                              <span className="text-[11px] text-slate-500">{lesson.duration_minutes} mins</span>
                            </div>

                            {/* Signs Grid */}
                            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
                              {lesson.signs.map((sign) => {
                                const isMastered = masteredSignIds.includes(sign.id);
                                return (
                                  <div
                                    key={sign.id}
                                    onClick={() => {
                                      onSelectSign(sign);
                                      onNavigate('practice');
                                    }}
                                    className={`p-3.5 bg-slate-900 rounded-xl border transition group cursor-pointer ${
                                      isMastered 
                                        ? 'border-emerald-500/40 hover:border-emerald-400 bg-slate-900/95 shadow-sm shadow-emerald-950/20' 
                                        : 'border-slate-800 hover:border-teal-500/50 hover:bg-slate-850'
                                    }`}
                                  >
                                    <div className="flex items-center justify-between">
                                      <span className="font-bold text-sm text-white group-hover:text-teal-300 transition">{sign.name}</span>
                                      {isMastered ? (
                                        <span className="text-[10px] bg-emerald-950/80 border border-emerald-800/80 px-2 py-0.5 rounded text-emerald-300 flex items-center space-x-1 font-semibold">
                                          <CheckCircle2 className="w-2.5 h-2.5 text-emerald-400" />
                                          <span>Mastered</span>
                                        </span>
                                      ) : (
                                        <span className="text-[10px] bg-slate-800 px-2 py-0.5 rounded text-slate-400">{sign.category}</span>
                                      )}
                                    </div>
                                    <p className="text-[11px] text-slate-400 mt-2 line-clamp-2">{sign.description}</p>
                                    <div className="mt-3 flex items-center justify-between text-[11px] text-teal-400 font-semibold pt-2 border-t border-slate-800/60">
                                      <span>{isMastered ? 'Practice Again' : 'Practice Sign'}</span>
                                      <ChevronRight className="w-3.5 h-3.5 group-hover:translate-x-1 transition transform" />
                                    </div>
                                  </div>
                                );
                              })}
                            </div>
                          </div>
                        ))}
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>
          );
        })}
      </div>

    </div>
  );
};
