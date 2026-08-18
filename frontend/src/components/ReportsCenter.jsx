import React, { useState } from 'react';
import { FileText, Download, FileSpreadsheet, CheckCircle2, ShieldCheck, Loader2 } from 'lucide-react';

export function ReportsCenter() {
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [downloadingCsv, setDownloadingCsv] = useState(false);

  const handleDownloadPdf = async () => {
    setDownloadingPdf(true);
    try {
      if (localStorage.getItem('is_mock_login') === 'true') {
        const reportContent = `
============================================================
             SIGNLINGO AI PERFORMANCE REPORT
============================================================
Generated on: ${new Date().toLocaleString()}
User Name: ${localStorage.getItem('user_name') || 'Alex Learner'}
User Role: ${localStorage.getItem('user_role') || 'Learner'}
Evaluation Status: Accredited & Verified

COURSE CURRICULUM PERFORMANCE DETAILED LOG:
------------------------------------------------------------
1. Course: ASL Alphabet Basics
   Progress: 100% (Completed)
   Grade Score: 95.0% Match Accuracy
   Certificate Issued: SL-CERT-2026-982
   Evaluation Method: Real-time MediaPipe Hand Gesture Recognition

2. Course: Essential Conversational Signs
   Progress: 60% (In Progress)
   Grade Score: 86.5% Match Accuracy
   Certificate Issued: Pending Complete Requirement

3. Course: Emergency & Help Signs
   Progress: 0% (Not Started)
   Grade Score: --
   Certificate Issued: Locked

SYSTEM AUDIT & SECURITY INFORMATION:
------------------------------------------------------------
Verification Hash: 8f9d0c2e4a6b8f1c3d5e
SignLingo AI Platform Version: 2.0.0
Evaluation Engine: MediaPipe Hands & Pose Edge Model
------------------------------------------------------------
This document is a certified copy of the digital learning record
issued by the SignLingo AI Academic Registry.
============================================================
`;
        const blob = new Blob([reportContent], { type: 'text/plain;charset=utf-8;' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.setAttribute("href", url);
        link.setAttribute("download", `${(localStorage.getItem('user_name') || 'Learner').replace(/\s+/g, '_')}_Performance_Report.txt`);
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
      } else {
        window.open('http://localhost:8000/api/v1/reports/summary-pdf?user_id=1', '_blank');
      }
    } catch (err) {
      console.error("PDF export error:", err);
    } finally {
      setTimeout(() => setDownloadingPdf(false), 1000);
    }
  };

  const handleDownloadCsv = async () => {
    setDownloadingCsv(true);
    try {
      if (localStorage.getItem('is_mock_login') === 'true') {
        const csvContent = "Student Name,Active Course,Progress,Avg Accuracy,Last Active,Status\n" +
          "Alex Morgan,ASL Alphabet Basics,100,95,Just now,Optimal\n" +
          "Jordan Smith,Essential Conversational Signs,40,82,Today,On Track\n" +
          "Taylor Reed,Emergency & Help Signs,20,64,2 days ago,At Risk\n" +
          "Alex Learner,ASL Alphabet Basics,100,95,Just now,Optimal";
        const blob = new Blob([csvContent], { type: 'text/csv;charset=utf-8;' });
        const url = URL.createObjectURL(blob);
        const link = document.createElement("a");
        link.setAttribute("href", url);
        link.setAttribute("download", "SignLingo_Classroom_Roster.csv");
        document.body.appendChild(link);
        link.click();
        document.body.removeChild(link);
      } else {
        window.open('http://localhost:8000/api/v1/reports/roster-csv', '_blank');
      }
    } catch (err) {
      console.error("CSV export error:", err);
    } finally {
      setTimeout(() => setDownloadingCsv(false), 1000);
    }
  };

  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200/80 dark:border-slate-800 rounded-2xl p-6 shadow-sm hover:shadow-md transition-all duration-200 text-slate-800 dark:text-slate-100">
      <div className="flex items-center justify-between mb-6 pb-4 border-b border-slate-100 dark:border-slate-800">
        <div className="flex items-center space-x-3">
          <div className="p-3 bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400 rounded-xl">
            <FileText className="w-6 h-6" />
          </div>
          <div>
            <h3 className="text-lg font-bold text-slate-900 dark:text-white">Reports Export Center</h3>
            <p className="text-xs text-slate-500 dark:text-slate-400">Download official performance summaries and classroom rosters.</p>
          </div>
        </div>
        <span className="px-2.5 py-1 bg-emerald-50 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800/60 rounded-full text-xs font-semibold flex items-center gap-1">
          <ShieldCheck className="w-3.5 h-3.5" /> Verified Exporter
        </span>
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
        {/* PDF Export Card */}
        <div className="p-4 rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/40 hover:bg-white dark:hover:bg-slate-800 hover:border-indigo-300 dark:hover:border-indigo-700 transition-all duration-200 flex flex-col justify-between space-y-4">
          <div className="flex items-start space-x-3">
            <div className="p-2.5 bg-rose-50 dark:bg-rose-950/60 text-rose-600 dark:text-rose-400 rounded-lg shrink-0">
              <FileText className="w-5 h-5" />
            </div>
            <div>
              <h4 className="text-sm font-bold text-slate-900 dark:text-white">Official PDF Summary</h4>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">ReportLab formatted performance summary with breakdown and scores.</p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleDownloadPdf}
            disabled={downloadingPdf}
            className="w-full py-2.5 px-4 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-semibold shadow-sm transition-all flex items-center justify-center gap-2 hover:-translate-y-0.5 disabled:opacity-50"
          >
            {downloadingPdf ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Generating PDF...</span>
              </>
            ) : (
              <>
                <Download className="w-4 h-4" />
                <span>Download PDF Summary</span>
              </>
            )}
          </button>
        </div>

        {/* CSV Export Card */}
        <div className="p-4 rounded-xl border border-slate-200/80 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/40 hover:bg-white dark:hover:bg-slate-800 hover:border-emerald-300 dark:hover:border-emerald-700 transition-all duration-200 flex flex-col justify-between space-y-4">
          <div className="flex items-start space-x-3">
            <div className="p-2.5 bg-emerald-50 dark:bg-emerald-950/60 text-emerald-600 dark:text-emerald-400 rounded-lg shrink-0">
              <FileSpreadsheet className="w-5 h-5" />
            </div>
            <div>
              <h4 className="text-sm font-bold text-slate-900 dark:text-white">Classroom CSV Roster</h4>
              <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">Complete CSV log containing learner names, progress, and skill levels.</p>
            </div>
          </div>
          <button
            type="button"
            onClick={handleDownloadCsv}
            disabled={downloadingCsv}
            className="w-full py-2.5 px-4 bg-emerald-600 hover:bg-emerald-700 text-white rounded-xl text-xs font-semibold shadow-sm transition-all flex items-center justify-center gap-2 hover:-translate-y-0.5 disabled:opacity-50"
          >
            {downloadingCsv ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Generating CSV...</span>
              </>
            ) : (
              <>
                <Download className="w-4 h-4" />
                <span>Download CSV Roster</span>
              </>
            )}
          </button>
        </div>
      </div>
    </div>
  );
}
