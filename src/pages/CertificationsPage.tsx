import React, { useState } from 'react';
import { Award, ShieldCheck, CheckCircle2, FileText, ArrowRight, Sparkles } from 'lucide-react';
import { Certification, LearningLevel } from '../types';
import { CertificateModal } from '../components/CertificateModal';
import { CertificationExamModal } from '../components/CertificationExamModal';
import { useAuth } from '../context/AuthContext';

interface CertificationsPageProps {
  onNavigate: (page: string) => void;
}

export const CertificationsPage: React.FC<CertificationsPageProps> = ({ onNavigate }) => {
  const { certifications, currentUser } = useAuth();
  const [selectedCert, setSelectedCert] = useState<Certification | null>(null);
  const [activeExamTier, setActiveExamTier] = useState<{ level: LearningLevel; title: string; minScore: number } | null>(null);

  const tiers: { level: LearningLevel; title: string; minScore: number; duration: string; unlocked: boolean; description: string }[] = [
    { 
      level: 'Beginner', 
      title: 'Beginner ASL Articulation Certificate', 
      minScore: 75, 
      duration: '4-gesture test (Sign A, B, C, Hello)', 
      unlocked: true,
      description: 'Tests foundational alphabet hand shapes and standard courtesy greetings with hand joint alignment.'
    },
    { 
      level: 'Intermediate', 
      title: 'Intermediate Conversational Fluency', 
      minScore: 80, 
      duration: '4-gesture test (Sign D, Yes, No, Thank You)', 
      unlocked: true,
      description: 'Evaluates dynamic wrist articulation, affirmation gestures, and courtesy sign fluidity.'
    },
    { 
      level: 'Advanced', 
      title: 'Advanced Dynamic Syntax Certification', 
      minScore: 85, 
      duration: '4-gesture test (Sign E, Where, Help, Inspire)', 
      unlocked: true,
      description: 'Validates multi-finger cupping, directional syntax, and two-handed expressive expansion.'
    },
    { 
      level: 'Professional', 
      title: 'Professional Interpreter Credential', 
      minScore: 90, 
      duration: 'Comprehensive master evaluation', 
      unlocked: true,
      description: 'Exemplary precision threshold across complex spatial vocabulary and hold cadences.'
    },
  ];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 animate-in fade-in">
      
      {/* Header */}
      <div>
        <div className="flex items-center space-x-2">
          <span className="text-xs font-semibold uppercase tracking-wider bg-teal-500/10 text-teal-400 border border-teal-500/25 px-3 py-1 rounded-full flex items-center space-x-1.5">
            <Award className="w-3.5 h-3.5 text-teal-400" />
            <span>Skill Certifications</span>
          </span>
        </div>
        <h1 className="text-2xl sm:text-3xl font-bold text-white mt-2 tracking-tight">
          Certifications & Practical Exams
        </h1>
        <p className="text-sm text-slate-400 mt-1 max-w-2xl leading-relaxed">
          Test your ASL signing accuracy through practical assessments and unlock verified completion certificates as you progress through each level.
        </p>
      </div>

      {/* Earned Certificates */}
      <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-800 pb-4">
          <h2 className="text-lg font-bold text-white flex items-center space-x-2">
            <Award className="w-5 h-5 text-teal-400" />
            <span>Your Earned Credentials ({certifications.length})</span>
          </h2>
          <span className="text-xs text-slate-400">
            Recipient: <strong className="text-teal-300">{currentUser?.full_name || 'Active Learner'}</strong>
          </span>
        </div>

        {certifications.length > 0 ? (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {certifications.map((cert) => (
              <div 
                key={cert.id}
                className="bg-slate-950/80 border border-teal-500/30 rounded-2xl p-5 shadow-lg relative overflow-hidden flex flex-col justify-between space-y-4 hover:border-teal-500/60 transition"
              >
                <div>
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-bold uppercase px-2 py-0.5 rounded bg-teal-500/20 text-teal-300 border border-teal-500/30">
                      {cert.level} Level
                    </span>
                    <span className="text-xs font-mono text-emerald-400 font-bold">Passed: {cert.final_score}%</span>
                  </div>
                  <h3 className="text-base font-bold text-white mt-2">{cert.title}</h3>
                  <p className="text-xs text-slate-300 font-medium mt-1">Awarded to: {cert.recipient_name || currentUser?.full_name || 'Learner'}</p>
                  <p className="text-xs font-mono text-teal-400/80 mt-1 truncate">ID: {cert.certificate_number}</p>
                </div>

                <div className="flex items-center justify-between pt-3 border-t border-slate-800/80">
                  <span className="text-[11px] text-slate-500">{new Date(cert.issue_date).toLocaleDateString()}</span>
                  <button
                    id={`view-cert-btn-${cert.id}`}
                    onClick={() => setSelectedCert(cert)}
                    className="px-4 py-2 rounded-xl text-xs font-bold bg-teal-500 hover:bg-teal-400 text-slate-950 flex items-center space-x-1.5 shadow-md shadow-teal-500/20 transition"
                  >
                    <Award className="w-3.5 h-3.5" />
                    <span>View Certificate</span>
                  </button>
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="p-8 text-center bg-slate-950/40 rounded-2xl border border-slate-800/60 space-y-3">
            <Award className="w-12 h-12 text-slate-600 mx-auto" />
            <h4 className="text-sm font-bold text-slate-300">No Credentials Earned Yet</h4>
            <p className="text-xs text-slate-400 max-w-sm mx-auto">
              Launch one of the available examination pathways below to take a computer-vision gesture test and earn your official ASL Certificate!
            </p>
          </div>
        )}
      </div>

      {/* Available Certification Exams */}
      <div className="space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-lg font-bold text-white flex items-center space-x-2">
            <Sparkles className="w-5 h-5 text-amber-400" />
            <span>Official ASL Certification Exam Pathways</span>
          </h2>
          <span className="text-xs text-teal-400 font-mono">Real-time Vision Evaluation</span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          {tiers.map((tier, idx) => (
            <div 
              key={idx}
              className={`bg-slate-900 border rounded-2xl p-5 flex flex-col justify-between space-y-4 transition ${
                tier.unlocked ? 'border-slate-800 hover:border-teal-500/40 shadow-lg' : 'border-slate-800/40 opacity-60'
              }`}
            >
              <div>
                <span className="text-[10px] font-bold uppercase tracking-wider text-teal-300 bg-teal-500/15 border border-teal-500/20 px-2 py-0.5 rounded">
                  {tier.level}
                </span>
                <h3 className="font-bold text-sm text-white mt-2 leading-snug">{tier.title}</h3>
                <p className="text-xs text-slate-400 mt-2 leading-relaxed">{tier.description}</p>
                <div className="mt-3 space-y-1 text-xs text-slate-400 bg-slate-950/60 p-2.5 rounded-xl border border-slate-800">
                  <p>Passing Grade: <strong className="text-emerald-400">{tier.minScore}%+</strong></p>
                  <p className="text-[11px] text-slate-400">{tier.duration}</p>
                </div>
              </div>

              <button
                id={`launch-exam-btn-${tier.level.toLowerCase()}`}
                disabled={!tier.unlocked}
                onClick={() => setActiveExamTier({ level: tier.level, title: tier.title, minScore: tier.minScore })}
                className={`w-full py-2.5 rounded-xl text-xs font-bold flex items-center justify-center space-x-1.5 transition shadow-lg ${
                  tier.unlocked 
                    ? 'bg-teal-500 hover:bg-teal-400 text-slate-950 shadow-teal-500/20' 
                    : 'bg-slate-950 text-slate-600 border border-slate-900 cursor-not-allowed'
                }`}
              >
                <span>{tier.unlocked ? 'Launch Official Exam' : 'Prerequisites Required'}</span>
                {tier.unlocked && <ArrowRight className="w-3.5 h-3.5" />}
              </button>
            </div>
          ))}
        </div>
      </div>

      {/* Active Exam Runner Modal */}
      {activeExamTier && (
        <CertificationExamModal
          level={activeExamTier.level}
          title={activeExamTier.title}
          minScore={activeExamTier.minScore}
          onClose={() => setActiveExamTier(null)}
          onCertificateEarned={(newCert) => {
            setSelectedCert(newCert);
          }}
        />
      )}

      {/* Certificate Viewer Modal */}
      {selectedCert && (
        <CertificateModal cert={selectedCert} onClose={() => setSelectedCert(null)} />
      )}

    </div>
  );
};

