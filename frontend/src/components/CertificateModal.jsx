import React, { useEffect, useRef } from 'react';
import { Award, Download, X, CheckCircle, ShieldCheck } from 'lucide-react';

export function CertificateModal({ isOpen, onClose, courseTitle = 'ASL Alphabet Basics', courseId = 1, recipientName = 'Alex Morgan', score = 95.0 }) {
  const canvasRef = useRef(null);

  // Confetti Particle Effect Trigger on Mount
  useEffect(() => {
    if (!isOpen) return;

    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (!ctx) return;

    let animationFrameId;
    const particles = [];
    const colors = ['#4F46E5', '#7C3AED', '#D97706', '#10B981', '#F59E0B', '#EC4899'];

    for (let i = 0; i < 80; i++) {
      particles.push({
        x: Math.random() * canvas.width,
        y: Math.random() * canvas.height - canvas.height,
        r: Math.random() * 6 + 3,
        color: colors[Math.floor(Math.random() * colors.length)],
        vx: (Math.random() - 0.5) * 4,
        vy: Math.random() * 3 + 2,
        tilt: Math.random() * 10,
        tiltAngle: 0,
        tiltAngleIncremental: (Math.random() * 0.08) + 0.04
      });
    }

    const render = () => {
      ctx.clearRect(0, 0, canvas.width, canvas.height);
      particles.forEach((p) => {
        p.tiltAngle += p.tiltAngleIncremental;
        p.y += p.vy;
        p.x += p.vx;
        p.tilt = Math.sin(p.tiltAngle) * 15;

        ctx.beginPath();
        ctx.lineWidth = p.r;
        ctx.strokeStyle = p.color;
        ctx.moveTo(p.x + p.tilt + p.r / 2, p.y);
        ctx.lineTo(p.x + p.tilt, p.y + p.tilt + p.r / 2);
        ctx.stroke();

        if (p.y > canvas.height) {
          p.y = -10;
          p.x = Math.random() * canvas.width;
        }
      });
      animationFrameId = requestAnimationFrame(render);
    };

    render();

    return () => {
      cancelAnimationFrame(animationFrameId);
    };
  }, [isOpen]);

  if (!isOpen) return null;

  const handleDownloadPDF = () => {
    if (localStorage.getItem('is_mock_login') === 'true') {
      const certContent = `
============================================================
                  CERTIFICATE OF COMPLETION
============================================================
              SignLingo AI Accredited Curriculum

This is proudly presented to:
                   ${localStorage.getItem('user_name') || 'Alex Learner'}

For successfully mastering all 100% curriculum requirements and
practical evaluation benchmarks of the course:

              "${courseTitle}"

Evaluation Accuracy Grade: ${score.toFixed(1)}%
Issued Date: ${new Date().toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' })}
Certificate ID: SL-CERT-2026-982
============================================================
`;
      const blob = new Blob([certContent], { type: 'text/plain;charset=utf-8;' });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.setAttribute("href", url);
      link.setAttribute("download", `Certificate_${courseTitle.replace(/\s+/g, '_')}.txt`);
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } else {
      window.open(`http://localhost:8000/api/v1/reports/courses/${courseId}/claim-certificate`, '_blank');
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/60 backdrop-blur-md animate-fade-in">
      {/* Canvas for Confetti */}
      <canvas 
        ref={canvasRef} 
        width={window.innerWidth} 
        height={window.innerHeight} 
        className="fixed inset-0 pointer-events-none z-10" 
      />

      {/* Diploma Container */}
      <div className="relative z-20 w-full max-w-2xl bg-[#FAF9F6] border-4 border-indigo-900 rounded-3xl p-6 sm:p-10 shadow-2xl text-slate-900 transition-all duration-300 transform scale-100">
        
        {/* Gold Inner Accent Border */}
        <div className="border-2 border-amber-600 rounded-2xl p-6 sm:p-8 relative">
          
          {/* Gold Decorative Corner Markers */}
          <div className="absolute top-2 left-2 w-4 h-4 bg-amber-500 rounded-xs"></div>
          <div className="absolute top-2 right-2 w-4 h-4 bg-amber-500 rounded-xs"></div>
          <div className="absolute bottom-2 left-2 w-4 h-4 bg-amber-500 rounded-xs"></div>
          <div className="absolute bottom-2 right-2 w-4 h-4 bg-amber-500 rounded-xs"></div>

          {/* Close Button */}
          <button 
            type="button"
            onClick={onClose} 
            className="absolute top-3 right-3 text-slate-400 hover:text-slate-700 p-1.5 rounded-full hover:bg-slate-200/50 transition"
          >
            <X className="w-5 h-5" />
          </button>

          {/* Diploma Header */}
          <div className="text-center space-y-3">
            <div className="inline-flex p-3 bg-amber-100 text-amber-700 rounded-full border border-amber-300 shadow-sm mb-1">
              <Award className="w-10 h-10 text-amber-600" />
            </div>
            
            <h2 className="text-2xl sm:text-3xl font-serif font-extrabold tracking-wide text-indigo-950 uppercase">
              Certificate of Completion
            </h2>
            <p className="text-xs sm:text-sm font-sans text-slate-500 uppercase tracking-widest font-semibold">
              SignLingo AI Accredited Curriculum
            </p>
          </div>

          {/* Diploma Body */}
          <div className="my-8 text-center space-y-4">
            <p className="text-sm font-sans text-slate-600">This is proudly presented to</p>
            
            <h3 className="text-2xl sm:text-4xl font-serif font-bold text-indigo-600 border-b-2 border-amber-400/60 pb-2 inline-block px-6">
              {recipientName}
            </h3>

            <p className="text-sm sm:text-base font-sans text-slate-700 leading-relaxed max-w-lg mx-auto pt-2">
              For successfully mastering all 100% curriculum requirements and practical evaluation benchmarks of:
            </p>
            
            <p className="text-lg sm:text-xl font-bold font-sans text-slate-900 bg-amber-50/80 inline-block px-4 py-1.5 rounded-xl border border-amber-200/70">
              {courseTitle}
            </p>

            <div className="pt-2 flex justify-center items-center gap-2 text-xs text-emerald-700 font-bold">
              <ShieldCheck className="w-4 h-4 text-emerald-600" />
              <span>Evaluation Accuracy Grade: {score.toFixed(1)}%</span>
            </div>
          </div>

          {/* Diploma Footer Actions */}
          <div className="mt-8 pt-4 border-t border-slate-200/80 flex flex-col sm:flex-row items-center justify-between gap-4">
            <div className="text-left text-xs text-slate-400 font-mono">
              <div>Issued: {new Date().toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' })}</div>
              <div>ID: SL-CERT-2026-982</div>
            </div>

            <div className="flex items-center gap-3 w-full sm:w-auto">
              <button
                type="button"
                onClick={onClose}
                className="flex-1 sm:flex-none px-4 py-2.5 rounded-xl font-semibold text-slate-600 hover:bg-slate-200/60 transition text-xs sm:text-sm border border-slate-300"
              >
                Close
              </button>

              <button
                type="button"
                onClick={handleDownloadPDF}
                className="flex-1 sm:flex-none px-5 py-2.5 rounded-xl font-semibold text-white bg-gradient-to-r from-indigo-600 to-violet-600 hover:from-indigo-700 hover:to-violet-700 transition shadow-md hover:shadow-lg text-xs sm:text-sm flex items-center justify-center gap-2 hover:-translate-y-0.5"
              >
                <Download className="w-4 h-4" />
                <span>Download Official PDF</span>
              </button>
            </div>
          </div>

        </div>
      </div>
    </div>
  );
}
