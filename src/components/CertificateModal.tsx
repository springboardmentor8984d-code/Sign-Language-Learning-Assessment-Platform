import React, { useState } from 'react';
import { Award, Printer, Download, X, Check } from 'lucide-react';
import { Certification } from '../types';
import { useAuth } from '../context/AuthContext';

interface CertificateModalProps {
  cert: Certification;
  onClose: () => void;
}

export const CertificateModal: React.FC<CertificateModalProps> = ({ cert, onClose }) => {
  const { currentUser } = useAuth();
  const [downloading, setDownloading] = useState(false);

  const recipient = cert.recipient_name || currentUser?.full_name || 'Learner';
  const issueDateFormatted = new Date(cert.issue_date).toLocaleDateString(undefined, {
    year: 'numeric',
    month: 'long',
    day: 'numeric'
  });

  // Generate crisp high-resolution PNG certificate
  const handleDownloadImage = () => {
    setDownloading(true);
    try {
      const canvas = document.createElement('canvas');
      const width = 1600;
      const height = 1100;
      canvas.width = width;
      canvas.height = height;
      const ctx = canvas.getContext('2d');

      if (ctx) {
        // Background
        ctx.fillStyle = '#090d16';
        ctx.fillRect(0, 0, width, height);

        // Subtle gradient backdrop
        const grad = ctx.createLinearGradient(0, 0, width, height);
        grad.addColorStop(0, '#0c1424');
        grad.addColorStop(0.5, '#070b12');
        grad.addColorStop(1, '#0c1424');
        ctx.fillStyle = grad;
        ctx.fillRect(30, 30, width - 60, height - 60);

        // Double Border
        ctx.strokeStyle = '#1e293b';
        ctx.lineWidth = 14;
        ctx.strokeRect(40, 40, width - 80, height - 80);

        ctx.strokeStyle = '#0d9488';
        ctx.lineWidth = 3;
        ctx.strokeRect(60, 60, width - 120, height - 120);

        // Header Title
        ctx.textAlign = 'center';
        ctx.fillStyle = '#2dd4bf';
        ctx.font = 'bold 22px system-ui, sans-serif';
        ctx.letterSpacing = '5px';
        ctx.fillText('SIGN LANGUAGE LEARNING & ASSESSMENT PLATFORM', width / 2, 190);

        // Main Title
        ctx.fillStyle = '#ffffff';
        ctx.font = 'bold 56px Georgia, serif';
        ctx.fillText('Certificate of Completion', width / 2, 270);

        // Divider
        ctx.strokeStyle = '#1e293b';
        ctx.lineWidth = 2;
        ctx.beginPath();
        ctx.moveTo(width / 2 - 240, 310);
        ctx.lineTo(width / 2 + 240, 310);
        ctx.stroke();

        // Subtitle
        ctx.fillStyle = '#94a3b8';
        ctx.font = 'italic 24px Georgia, serif';
        ctx.fillText('This official credential certifies that', width / 2, 380);

        // Recipient Name
        ctx.fillStyle = '#5eead4';
        ctx.font = 'bold 64px Georgia, serif';
        ctx.fillText(recipient, width / 2, 470);

        // Underline under recipient
        ctx.strokeStyle = '#2dd4bf';
        ctx.lineWidth = 3;
        ctx.beginPath();
        ctx.moveTo(width / 2 - 180, 500);
        ctx.lineTo(width / 2 + 180, 500);
        ctx.stroke();

        // Body Description
        ctx.fillStyle = '#cbd5e1';
        ctx.font = '24px system-ui, sans-serif';
        ctx.fillText(`has successfully completed the evaluation for`, width / 2, 570);

        ctx.fillStyle = '#ffffff';
        ctx.font = 'bold 30px system-ui, sans-serif';
        ctx.fillText(`${cert.title} (${cert.level} Level)`, width / 2, 620);

        ctx.fillStyle = '#34d399';
        ctx.font = 'bold 26px system-ui, sans-serif';
        ctx.fillText(`Passing Grade: ${cert.final_score}%`, width / 2, 675);

        // Decorative Seals & Badges
        ctx.fillStyle = '#0f172a';
        ctx.beginPath();
        ctx.arc(width / 2, 770, 48, 0, Math.PI * 2);
        ctx.fill();
        ctx.strokeStyle = '#2dd4bf';
        ctx.lineWidth = 3;
        ctx.stroke();

        ctx.fillStyle = '#5eead4';
        ctx.font = 'bold 16px system-ui, sans-serif';
        ctx.fillText('VERIFIED', width / 2, 765);
        ctx.fillStyle = '#94a3b8';
        ctx.font = '12px system-ui, sans-serif';
        ctx.fillText('PASSED', width / 2, 785);

        // Footer Information
        ctx.textAlign = 'left';
        ctx.fillStyle = '#64748b';
        ctx.font = 'bold 16px system-ui, sans-serif';
        ctx.fillText('ISSUE DATE', 120, 940);
        ctx.fillStyle = '#e2e8f0';
        ctx.font = '20px system-ui, sans-serif';
        ctx.fillText(issueDateFormatted, 120, 975);
        ctx.fillStyle = '#64748b';
        ctx.font = '14px monospace';
        ctx.fillText(`ID: ${cert.certificate_number}`, 120, 1005);

        ctx.textAlign = 'right';
        ctx.fillStyle = '#64748b';
        ctx.font = 'bold 16px system-ui, sans-serif';
        ctx.fillText('AUTHORIZED AUTHORITY', width - 120, 940);
        ctx.fillStyle = '#e2e8f0';
        ctx.font = '20px system-ui, sans-serif';
        ctx.fillText('SLLAP Assessment Council', width - 120, 975);
        ctx.fillStyle = '#2dd4bf';
        ctx.font = '14px system-ui, sans-serif';
        ctx.fillText('Autonomous Vision Accreditation', width - 120, 1005);

        // Convert to Download
        const link = document.createElement('a');
        link.download = `certificate_${cert.certificate_number || 'asl'}.png`;
        link.href = canvas.toDataURL('image/png');
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
      }
    } catch (err) {
      console.error('Error generating certificate image:', err);
    } finally {
      setTimeout(() => setDownloading(false), 800);
    }
  };

  // Dedicated Print Helper (works inside iframe preview and new tabs)
  const handlePrint = () => {
    try {
      const printWindow = window.open('', '_blank');
      const certificateHtml = `
        <!DOCTYPE html>
        <html>
          <head>
            <title>${cert.title} - ${recipient}</title>
            <style>
              @page { size: landscape; margin: 0; }
              body {
                margin: 0;
                padding: 40px;
                background: #090d16;
                color: #ffffff;
                font-family: system-ui, -apple-system, sans-serif;
                display: flex;
                align-items: center;
                justify-content: center;
                min-height: 90vh;
                box-sizing: border-box;
                -webkit-print-color-adjust: exact;
                print-color-adjust: exact;
              }
              .cert-box {
                border: 8px solid #1e293b;
                outline: 2px solid #0d9488;
                outline-offset: -16px;
                padding: 60px 40px;
                text-align: center;
                background: #030712;
                max-width: 900px;
                width: 100%;
                box-sizing: border-box;
                border-radius: 12px;
              }
              .org { color: #2dd4bf; font-size: 13px; font-weight: bold; letter-spacing: 3px; text-transform: uppercase; margin-bottom: 8px; }
              .title { font-family: Georgia, serif; font-size: 38px; font-weight: bold; margin: 12px 0 24px; color: #ffffff; }
              .subtitle { font-family: Georgia, serif; font-style: italic; color: #94a3b8; font-size: 16px; margin-bottom: 12px; }
              .recipient { font-family: Georgia, serif; font-size: 42px; font-weight: bold; color: #5eead4; margin: 16px 0; }
              .desc { color: #cbd5e1; font-size: 16px; line-height: 1.6; max-width: 650px; margin: 0 auto 30px; }
              .score { color: #34d399; font-weight: bold; font-size: 18px; }
              .footer { display: flex; justify-content: space-between; border-top: 1px solid #1e293b; padding-top: 24px; margin-top: 40px; font-size: 13px; text-align: left; }
              .footer-right { text-align: right; }
              .label { font-size: 11px; text-transform: uppercase; color: #64748b; font-weight: bold; }
              .val { color: #e2e8f0; font-weight: 600; margin-top: 2px; }
            </style>
          </head>
          <body>
            <div class="cert-box">
              <div class="org">Sign Language Learning & Assessment Platform</div>
              <div class="title">Certificate of Completion</div>
              <div class="subtitle">This certifies that</div>
              <div class="recipient">${recipient}</div>
              <div class="desc">
                has successfully completed the evaluation for <strong>${cert.title}</strong> (${cert.level} Level) with a passing grade of <span class="score">${cert.final_score}%</span>.
              </div>
              <div class="footer">
                <div>
                  <div class="label">Issue Date</div>
                  <div class="val">${issueDateFormatted}</div>
                  <div style="font-family: monospace; font-size: 11px; color: #64748b; margin-top: 4px;">ID: ${cert.certificate_number}</div>
                </div>
                <div class="footer-right">
                  <div class="label">Authorized Authority</div>
                  <div class="val">SLLAP Assessment Council</div>
                  <div style="color: #2dd4bf; font-size: 11px; margin-top: 4px;">Verified & Valid</div>
                </div>
              </div>
            </div>
            <script>
              window.onload = function() {
                window.print();
              };
            </script>
          </body>
        </html>
      `;

      if (printWindow) {
        printWindow.document.open();
        printWindow.document.write(certificateHtml);
        printWindow.document.close();
      } else {
        // Fallback: If popup is blocked by iframe, directly trigger download or standard print
        handleDownloadImage();
      }
    } catch (e) {
      console.warn("Print window open failed, fallback to direct download:", e);
      handleDownloadImage();
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-sm animate-in fade-in overflow-y-auto">
      <div className="bg-slate-900 border border-slate-700 rounded-2xl max-w-2xl w-full shadow-2xl overflow-hidden relative my-8">
        
        {/* Modal Top Bar */}
        <div className="flex items-center justify-between px-5 py-3.5 border-b border-slate-800 bg-slate-950/60">
          <span className="text-xs font-semibold text-slate-300">
            Certificate Preview
          </span>
          <div className="flex items-center space-x-2">
            <button 
              onClick={handleDownloadImage}
              disabled={downloading}
              className="px-3 py-1.5 rounded-lg text-xs font-medium text-teal-300 hover:text-white bg-teal-950/60 hover:bg-teal-900/80 border border-teal-500/30 transition flex items-center space-x-1.5"
              title="Download high-resolution image"
            >
              {downloading ? <Check className="w-3.5 h-3.5 text-emerald-400" /> : <Download className="w-3.5 h-3.5" />}
              <span>{downloading ? 'Saved!' : 'Save Certificate'}</span>
            </button>

            <button 
              onClick={handlePrint}
              className="px-3 py-1.5 rounded-lg text-xs font-medium text-slate-200 hover:text-white bg-slate-800 hover:bg-slate-700 transition flex items-center space-x-1.5"
              title="Print or Save as PDF"
            >
              <Printer className="w-3.5 h-3.5" />
              <span>Print / PDF</span>
            </button>

            <button 
              onClick={onClose}
              className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
              title="Close"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
        </div>

        {/* Certificate Sheet */}
        <div className="p-8 sm:p-10 bg-slate-950 text-center relative border-[6px] border-slate-800 m-5 rounded-xl">
          
          {/* Emblem */}
          <div className="w-14 h-14 rounded-full bg-teal-500/10 border border-teal-500/30 text-teal-400 flex items-center justify-center mx-auto mb-3">
            <Award className="w-7 h-7" />
          </div>

          <div className="text-[11px] uppercase tracking-widest text-teal-400 font-semibold mb-1">
            Sign Language Learning & Assessment Platform
          </div>

          <h2 className="text-2xl sm:text-3xl font-serif font-bold text-white tracking-tight mt-1 mb-4">
            Certificate of Completion
          </h2>

          <p className="text-xs text-slate-400 italic mb-2">
            This certifies that
          </p>

          <h3 className="text-2xl sm:text-3xl font-bold text-teal-300 font-serif mb-3 tracking-wide">
            {recipient}
          </h3>

          <p className="text-xs text-slate-300 max-w-lg mx-auto leading-relaxed mb-6">
            has successfully completed the practical evaluation for{' '}
            <strong className="text-white font-semibold">{cert.title}</strong>{' '}
            ({cert.level} Level) with an overall score of{' '}
            <strong className="text-emerald-400 font-semibold">{cert.final_score}%</strong>.
          </p>

          {/* Simple Footer */}
          <div className="pt-6 border-t border-slate-800 grid grid-cols-2 text-left gap-4 text-xs text-slate-400">
            <div>
              <span className="block text-[10px] uppercase text-slate-500 font-bold">Issue Date</span>
              <span className="text-slate-200 font-medium">
                {issueDateFormatted}
              </span>
              <span className="block text-[10px] text-slate-500 mt-1 font-mono">
                ID: {cert.certificate_number}
              </span>
            </div>

            <div className="text-right">
              <span className="block text-[10px] uppercase text-slate-500 font-bold">Authorized Authority</span>
              <span className="text-slate-200 font-medium">SLLAP Assessment Council</span>
              <span className="block text-[10px] text-teal-400/80 mt-1">Verified & Valid</span>
            </div>
          </div>

        </div>

      </div>
    </div>
  );
};

