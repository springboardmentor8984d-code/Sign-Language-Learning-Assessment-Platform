import React from 'react';
import { 
  Sparkles, Award, UserPlus, LogIn, 
  ShieldCheck, Clock, CheckCircle2
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLighting } from '../context/LightingContext';

interface HomePageProps {
  onNavigate: (page: string) => void;
}

export const HomePage: React.FC<HomePageProps> = ({ onNavigate }) => {
  const { openAuthModal } = useAuth();
  const { theme } = useLighting();
  const isLight = theme === 'light';

  return (
    <div className="max-w-4xl mx-auto py-12 px-4 sm:px-6 lg:px-8 space-y-16 animate-in fade-in duration-300">
      
      {/* 1. Hero Header - Clean, Friendly & Natural */}
      <section className="text-center space-y-6 pt-6 pb-2">
        <div className="inline-flex items-center space-x-2 px-4 py-1.5 rounded-full bg-teal-50 dark:bg-teal-950/60 border border-teal-200 dark:border-teal-800 text-teal-700 dark:text-teal-300 text-xs font-semibold">
          <Sparkles className="w-3.5 h-3.5 text-teal-600 dark:text-teal-400" />
          <span>Interactive Sign Language Learning</span>
        </div>

        <h1 className={`text-4xl sm:text-5xl lg:text-6xl font-bold tracking-tight max-w-2xl mx-auto leading-tight ${
          isLight ? 'text-slate-900' : 'text-white'
        }`}>
          Learn Sign Language with <span className="text-teal-600 dark:text-teal-400">gentle, instant feedback</span>
        </h1>

        <p className={`text-base sm:text-lg max-w-xl mx-auto leading-relaxed ${
          isLight ? 'text-slate-600' : 'text-slate-300'
        }`}>
          Practice everyday signs, letters, and conversations through your webcam with real-time recognition. Learn at your own pace from the comfort of your home.
        </p>

        {/* Primary Call to Action Buttons */}
        <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
          <button
            id="hero-register-btn"
            onClick={() => openAuthModal('register')}
            className="px-6 py-3 rounded-xl bg-teal-600 hover:bg-teal-500 text-white font-semibold text-sm shadow-md shadow-teal-600/20 flex items-center space-x-2 transition cursor-pointer"
          >
            <UserPlus className="w-4 h-4" />
            <span>Create Free Account</span>
          </button>

          <button
            id="hero-login-btn"
            onClick={() => openAuthModal('login')}
            className={`px-6 py-3 rounded-xl border font-semibold text-sm flex items-center space-x-2 transition cursor-pointer ${
              isLight 
                ? 'bg-white hover:bg-slate-50 text-slate-700 border-slate-300' 
                : 'bg-slate-800 hover:bg-slate-700 text-slate-200 border-slate-700'
            }`}
          >
            <LogIn className="w-4 h-4 text-teal-600 dark:text-teal-400" />
            <span>Sign In</span>
          </button>
        </div>
      </section>

      {/* 2. Three Simple Steps */}
      <section className="space-y-6">
        <div className="text-center space-y-1">
          <h2 className={`text-2xl font-bold ${isLight ? 'text-slate-900' : 'text-white'}`}>
            How It Works
          </h2>
          <p className={`text-xs sm:text-sm ${isLight ? 'text-slate-500' : 'text-slate-400'}`}>
            Three simple steps to start signing confidently.
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className={`p-6 rounded-2xl border text-center space-y-3 ${
            isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'
          }`}>
            <div className="w-12 h-12 rounded-xl bg-teal-100 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300 mx-auto flex items-center justify-center font-bold text-lg">
              1
            </div>
            <h3 className={`font-semibold text-base ${isLight ? 'text-slate-900' : 'text-white'}`}>
              Choose a Lesson
            </h3>
            <p className={`text-xs leading-relaxed ${isLight ? 'text-slate-600' : 'text-slate-400'}`}>
              Start with basic finger-spelling, everyday greetings, or dive into practical dialogues.
            </p>
          </div>

          <div className={`p-6 rounded-2xl border text-center space-y-3 ${
            isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'
          }`}>
            <div className="w-12 h-12 rounded-xl bg-teal-100 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300 mx-auto flex items-center justify-center font-bold text-lg">
              2
            </div>
            <h3 className={`font-semibold text-base ${isLight ? 'text-slate-900' : 'text-white'}`}>
              Practice with Camera
            </h3>
            <p className={`text-xs leading-relaxed ${isLight ? 'text-slate-600' : 'text-slate-400'}`}>
              Follow the visual guides and shape your hands. The system evaluates your gesture accuracy in real time.
            </p>
          </div>

          <div className={`p-6 rounded-2xl border text-center space-y-3 ${
            isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'
          }`}>
            <div className="w-12 h-12 rounded-xl bg-teal-100 dark:bg-teal-950/60 text-teal-700 dark:text-teal-300 mx-auto flex items-center justify-center font-bold text-lg">
              3
            </div>
            <h3 className={`font-semibold text-base ${isLight ? 'text-slate-900' : 'text-white'}`}>
              Get Better Every Day
            </h3>
            <p className={`text-xs leading-relaxed ${isLight ? 'text-slate-600' : 'text-slate-400'}`}>
              Receive immediate helpful pointers, track your daily practice streak, and earn verified certificates.
            </p>
          </div>
        </div>
      </section>

      {/* 3. Natural Key Features */}
      <section className="grid grid-cols-1 sm:grid-cols-3 gap-6">
        <div className={`p-5 rounded-2xl border space-y-2 ${
          isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'
        }`}>
          <div className="flex items-center space-x-2 text-teal-700 dark:text-teal-400 font-semibold text-sm">
            <ShieldCheck className="w-4 h-4" />
            <span>100% Private</span>
          </div>
          <p className={`text-xs leading-relaxed ${isLight ? 'text-slate-600' : 'text-slate-400'}`}>
            Your camera is processed entirely inside your browser. No video is ever recorded or uploaded to external servers.
          </p>
        </div>

        <div className={`p-5 rounded-2xl border space-y-2 ${
          isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'
        }`}>
          <div className="flex items-center space-x-2 text-teal-700 dark:text-teal-400 font-semibold text-sm">
            <Clock className="w-4 h-4" />
            <span>Learn at Your Pace</span>
          </div>
          <p className={`text-xs leading-relaxed ${isLight ? 'text-slate-600' : 'text-slate-400'}`}>
            Practice for 5 minutes a day or take full structured modules whenever it fits your personal schedule.
          </p>
        </div>

        <div className={`p-5 rounded-2xl border space-y-2 ${
          isLight ? 'bg-white border-slate-200 shadow-sm' : 'bg-slate-900/60 border-slate-800'
        }`}>
          <div className="flex items-center space-x-2 text-teal-700 dark:text-teal-400 font-semibold text-sm">
            <Award className="w-4 h-4" />
            <span>Earn Certificates</span>
          </div>
          <p className={`text-xs leading-relaxed ${isLight ? 'text-slate-600' : 'text-slate-400'}`}>
            Test your fluency with speed evaluations and earn certificates as you master new vocabulary.
          </p>
        </div>
      </section>

      {/* 4. Simple Friendly Footer CTA */}
      <section className={`p-8 rounded-2xl text-center border space-y-4 ${
        isLight ? 'bg-teal-50/50 border-teal-100' : 'bg-slate-900/60 border-slate-800'
      }`}>
        <h3 className={`text-xl font-bold ${isLight ? 'text-slate-900' : 'text-white'}`}>
          Ready to start your sign language journey?
        </h3>
        <p className={`text-xs sm:text-sm max-w-md mx-auto ${isLight ? 'text-slate-600' : 'text-slate-400'}`}>
          Create your free account or sign in to start practicing right away.
        </p>
        <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
          <button
            onClick={() => openAuthModal('register')}
            className="px-5 py-2.5 rounded-xl bg-teal-600 hover:bg-teal-500 text-white font-semibold text-xs shadow-sm transition cursor-pointer"
          >
            Create Free Account
          </button>
          <button
            onClick={() => openAuthModal('login')}
            className={`px-5 py-2.5 rounded-xl border text-xs font-semibold transition cursor-pointer ${
              isLight ? 'bg-white hover:bg-slate-50 text-slate-700 border-slate-300' : 'bg-slate-800 hover:bg-slate-700 text-slate-300 border-slate-700'
            }`}
          >
            Sign In
          </button>
        </div>
      </section>

    </div>
  );
};
