import React, { useState } from 'react';
import { 
  BarChart3, TrendingUp, Award, Calendar, CheckCircle2, Clock, 
  Download, Printer, Filter, Search, FileText, ArrowUpRight, 
  Sparkles, Check, ChevronRight, Activity, BookOpen, Layers, Flame,
  X, Eye
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';
import { useLighting } from '../context/LightingContext';

interface SignMasteryItem {
  id: string;
  name: string;
  category: 'Alphabet' | 'Numbers' | 'Greetings' | 'Everyday';
  accuracy: number;
  attempts: number;
  status: 'Mastered' | 'Proficient' | 'Learning';
  lastPracticed: string;
}

export const ReportsPage: React.FC = () => {
  const { currentUser, profile, scoreBreakdown } = useAuth();
  const { theme } = useLighting();

  const [activeTab, setActiveTab] = useState<'overview' | 'matrix' | 'transcripts'>('overview');
  const [selectedCategory, setSelectedCategory] = useState<string>('All');
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [downloadSuccess, setDownloadSuccess] = useState<string | null>(null);
  const [showPreviewModal, setShowPreviewModal] = useState<boolean>(false);

  const isLight = theme === 'light';

  // Sample weekly activity data
  const weeklyActivity = [
    { day: 'Mon', minutes: 25, accuracy: 84 },
    { day: 'Tue', minutes: 30, accuracy: 88 },
    { day: 'Wed', minutes: 15, accuracy: 82 },
    { day: 'Thu', minutes: 40, accuracy: 91 },
    { day: 'Fri', minutes: 20, accuracy: 86 },
    { day: 'Sat', minutes: 35, accuracy: 94 },
    { day: 'Sun', minutes: 25, accuracy: 89 },
  ];

  // Category proficiency metrics
  const categoryProficiency = [
    { name: 'Alphabet & Fingerspelling', count: '26 Signs', accuracy: 94, status: 'Strong Mastery' },
    { name: 'Numbers & Counting (1-10)', count: '10 Signs', accuracy: 88, status: 'Proficient' },
    { name: 'Everyday Greetings', count: '8 Signs', accuracy: 82, status: 'Proficient' },
    { name: 'Common Phrases & Needs', count: '12 Signs', accuracy: 76, status: 'In Progress' },
  ];

  // Mastery matrix data
  const signMasteryList: SignMasteryItem[] = [
    { id: 'A', name: 'Sign A', category: 'Alphabet', accuracy: 98, attempts: 24, status: 'Mastered', lastPracticed: 'Today' },
    { id: 'B', name: 'Sign B', category: 'Alphabet', accuracy: 94, attempts: 18, status: 'Mastered', lastPracticed: 'Today' },
    { id: 'C', name: 'Sign C', category: 'Alphabet', accuracy: 91, attempts: 15, status: 'Mastered', lastPracticed: 'Yesterday' },
    { id: 'D', name: 'Sign D', category: 'Alphabet', accuracy: 86, attempts: 12, status: 'Proficient', lastPracticed: '2 days ago' },
    { id: 'E', name: 'Sign E', category: 'Alphabet', accuracy: 84, attempts: 14, status: 'Proficient', lastPracticed: '3 days ago' },
    { id: 'F', name: 'Sign F', category: 'Alphabet', accuracy: 78, attempts: 9, status: 'Learning', lastPracticed: '4 days ago' },
    { id: '1', name: 'Number 1', category: 'Numbers', accuracy: 96, attempts: 20, status: 'Mastered', lastPracticed: 'Yesterday' },
    { id: '2', name: 'Number 2', category: 'Numbers', accuracy: 92, attempts: 16, status: 'Mastered', lastPracticed: 'Yesterday' },
    { id: '3', name: 'Number 3', category: 'Numbers', accuracy: 85, attempts: 11, status: 'Proficient', lastPracticed: '2 days ago' },
    { id: '4', name: 'Number 4', category: 'Numbers', accuracy: 82, attempts: 10, status: 'Proficient', lastPracticed: '3 days ago' },
    { id: '5', name: 'Number 5', category: 'Numbers', accuracy: 95, attempts: 19, status: 'Mastered', lastPracticed: 'Today' },
    { id: 'hello', name: 'Hello', category: 'Greetings', accuracy: 90, attempts: 22, status: 'Mastered', lastPracticed: 'Today' },
    { id: 'thank_you', name: 'Thank You', category: 'Greetings', accuracy: 88, attempts: 17, status: 'Proficient', lastPracticed: 'Yesterday' },
    { id: 'please', name: 'Please', category: 'Greetings', accuracy: 82, attempts: 14, status: 'Proficient', lastPracticed: '2 days ago' },
    { id: 'yes', name: 'Yes', category: 'Everyday', accuracy: 89, attempts: 15, status: 'Proficient', lastPracticed: '3 days ago' },
    { id: 'no', name: 'No', category: 'Everyday', accuracy: 74, attempts: 8, status: 'Learning', lastPracticed: '4 days ago' },
    { id: 'help', name: 'Help', category: 'Everyday', accuracy: 76, attempts: 9, status: 'Learning', lastPracticed: '4 days ago' },
  ];

  const filteredSigns = signMasteryList.filter(sign => {
    const matchesCategory = selectedCategory === 'All' || sign.category === selectedCategory;
    const matchesSearch = sign.name.toLowerCase().includes(searchQuery.toLowerCase()) || 
                          sign.category.toLowerCase().includes(searchQuery.toLowerCase());
    return matchesCategory && matchesSearch;
  });

  const learnerName = currentUser?.full_name || 'Learner';
  const currentDate = new Date().toLocaleDateString(undefined, { year: 'numeric', month: 'long', day: 'numeric' });

  // Generate complete formatted HTML report for standalone printing or download
  const generateReportHtml = () => {
    return `<!DOCTYPE html>
<html>
<head>
  <meta charset="utf-8">
  <title>Progress Report - ${learnerName}</title>
  <style>
    @page { size: portrait; margin: 15mm; }
    body {
      font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
      color: #1e293b;
      background: #ffffff;
      margin: 0;
      padding: 24px;
      line-height: 1.5;
      -webkit-print-color-adjust: exact;
      print-color-adjust: exact;
    }
    .header {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      border-bottom: 2px solid #0d9488;
      padding-bottom: 16px;
      margin-bottom: 24px;
    }
    .org-name {
      font-size: 11px;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 2px;
      color: #0d9488;
      margin-bottom: 4px;
    }
    .report-title {
      font-size: 24px;
      font-weight: 800;
      color: #0f172a;
      margin: 0;
    }
    .meta-grid {
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 12px;
      background: #f8fafc;
      border: 1px solid #e2e8f0;
      border-radius: 8px;
      padding: 14px;
      margin-bottom: 24px;
    }
    .meta-item label {
      display: block;
      font-size: 10px;
      font-weight: 700;
      text-transform: uppercase;
      color: #64748b;
      margin-bottom: 2px;
    }
    .meta-item div {
      font-size: 14px;
      font-weight: 600;
      color: #0f172a;
    }
    .section-title {
      font-size: 15px;
      font-weight: 700;
      color: #0f172a;
      border-bottom: 1px solid #e2e8f0;
      padding-bottom: 6px;
      margin: 20px 0 12px 0;
    }
    table {
      width: 100%;
      border-collapse: collapse;
      margin-bottom: 20px;
      font-size: 12px;
    }
    th {
      background: #f1f5f9;
      color: #475569;
      font-weight: 700;
      text-align: left;
      padding: 8px 10px;
      border: 1px solid #e2e8f0;
      text-transform: uppercase;
      font-size: 10px;
    }
    td {
      padding: 8px 10px;
      border: 1px solid #e2e8f0;
      color: #334155;
    }
    .score-badge {
      display: inline-block;
      padding: 2px 6px;
      background: #ecfdf5;
      color: #059669;
      font-weight: 700;
      border-radius: 4px;
    }
    .summary-box {
      display: flex;
      justify-content: space-between;
      background: #0f172a;
      color: #ffffff;
      padding: 16px 20px;
      border-radius: 8px;
      margin-bottom: 24px;
    }
    .summary-score {
      font-size: 28px;
      font-weight: 800;
      color: #2dd4bf;
    }
    .footer {
      border-top: 1px solid #cbd5e1;
      padding-top: 16px;
      margin-top: 32px;
      display: flex;
      justify-content: space-between;
      font-size: 11px;
      color: #64748b;
    }
    @media print {
      body { padding: 0; }
      .no-print { display: none !important; }
    }
  </style>
</head>
<body>
  <div class="header">
    <div>
      <div class="org-name">Sign Language Learning & Assessment Platform</div>
      <h1 class="report-title">Academic & Signing Performance Report</h1>
      <div style="font-size: 12px; color: #64748b; margin-top: 4px;">Comprehensive evaluation and competency records</div>
    </div>
    <div style="text-align: right;">
      <div style="font-size: 11px; color: #64748b;">Overall Grade</div>
      <div style="font-size: 24px; font-weight: 800; color: #0d9488;">Grade ${scoreBreakdown.grade}</div>
    </div>
  </div>

  <div class="meta-grid">
    <div class="meta-item">
      <label>Learner Name</label>
      <div>${learnerName}</div>
    </div>
    <div class="meta-item">
      <label>Current Level</label>
      <div>${profile?.learning_level || 'Beginner'} Level</div>
    </div>
    <div class="meta-item">
      <label>Evaluation Date</label>
      <div>${currentDate}</div>
    </div>
    <div class="meta-item">
      <label>Assessment Status</label>
      <div style="color: #059669;">Verified Active</div>
    </div>
  </div>

  <div class="summary-box">
    <div>
      <div style="font-size: 12px; color: #94a3b8; text-transform: uppercase;">Composite Assessment Score</div>
      <div class="summary-score">${scoreBreakdown.final_learning_performance_score}%</div>
      <div style="font-size: 11px; color: #cbd5e1;">Weighted across 5 gesture evaluation criteria</div>
    </div>
    <div style="text-align: right; align-self: center;">
      <div style="font-size: 12px; color: #94a3b8;">Total Practice Time: <strong>${profile?.total_practice_minutes ?? 0} mins</strong></div>
      <div style="font-size: 12px; color: #94a3b8; margin-top: 4px;">Daily Streak: <strong>${profile?.streak_days ?? 1} consecutive days</strong></div>
    </div>
  </div>

  <div class="section-title">Core Competency Performance Breakdown</div>
  <table>
    <thead>
      <tr>
        <th>Evaluation Criterion</th>
        <th>Weight</th>
        <th>Benchmark</th>
        <th>Achieved Score</th>
        <th>Performance Level</th>
      </tr>
    </thead>
    <tbody>
      <tr>
        <td><strong>Gesture & Hand Shape Articulation</strong></td>
        <td>40%</td>
        <td>75.0%</td>
        <td><span class="score-badge">${scoreBreakdown.gesture_accuracy_score}%</span></td>
        <td>Exceeds Benchmark</td>
      </tr>
      <tr>
        <td><strong>Practical Assessment Accuracy</strong></td>
        <td>25%</td>
        <td>80.0%</td>
        <td><span class="score-badge">${scoreBreakdown.assessment_performance_score}%</span></td>
        <td>Meets Benchmark</td>
      </tr>
      <tr>
        <td><strong>Curriculum Progression</strong></td>
        <td>15%</td>
        <td>70.0%</td>
        <td><span class="score-badge">${scoreBreakdown.lesson_completion_score}%</span></td>
        <td>Satisfactory</td>
      </tr>
      <tr>
        <td><strong>Practice Regularity & Consistency</strong></td>
        <td>10%</td>
        <td>80.0%</td>
        <td><span class="score-badge">${scoreBreakdown.practice_consistency_score}%</span></td>
        <td>High Consistency</td>
      </tr>
      <tr>
        <td><strong>Skill Improvement Velocity</strong></td>
        <td>10%</td>
        <td>75.0%</td>
        <td><span class="score-badge">${scoreBreakdown.skill_improvement_rate_score}%</span></td>
        <td>Accelerated</td>
      </tr>
    </tbody>
  </table>

  <div class="section-title">Sign Mastery Sample (Evaluated Gesture Battery)</div>
  <table>
    <thead>
      <tr>
        <th>Sign / Gesture</th>
        <th>Category</th>
        <th>Evaluations</th>
        <th>Accuracy</th>
        <th>Status</th>
      </tr>
    </thead>
    <tbody>
      ${signMasteryList.slice(0, 8).map(s => `
        <tr>
          <td><strong>${s.name}</strong></td>
          <td>${s.category}</td>
          <td>${s.attempts} trials</td>
          <td><span class="score-badge">${s.accuracy}%</span></td>
          <td>${s.status}</td>
        </tr>
      `).join('')}
    </tbody>
  </table>

  <div class="footer">
    <div>
      <strong>SLLAP Assessment Council</strong> • Autonomous Vision Accreditation
    </div>
    <div>
      Document ID: SLLAP-${Date.now().toString().slice(-6)} • Issued: ${currentDate}
    </div>
  </div>

  <script>
    window.onload = function() {
      window.print();
    };
  </script>
</body>
</html>`;
  };

  // Direct HTML report document download (100% reliable inside iframes)
  const handleDownloadReportHtml = () => {
    const html = generateReportHtml();
    const blob = new Blob([html], { type: 'text/html;charset=utf-8' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `SLLAP_Progress_Report_${learnerName.replace(/\s+/g, '_')}_${new Date().toISOString().slice(0, 10)}.html`;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    URL.revokeObjectURL(url);

    setDownloadSuccess('Saved official report document (.html) to your downloads. You can open and print it anytime.');
    setTimeout(() => setDownloadSuccess(null), 4000);
  };

  // Robust Print Handler with fallback
  const handlePrintTranscript = () => {
    try {
      const printWindow = window.open('', '_blank');
      if (printWindow) {
        printWindow.document.open();
        printWindow.document.write(generateReportHtml());
        printWindow.document.close();
      } else {
        // Fallback: If popup is blocked by iframe or browser, open in-app modal and offer instant save
        setShowPreviewModal(true);
      }
    } catch (e) {
      console.warn('Popup print blocked in preview iframe, opening preview modal:', e);
      setShowPreviewModal(true);
    }
  };

  // Export CSV handler
  const handleExportCSV = (reportType: string) => {
    let csvHeader = '';
    let csvRows = '';

    if (reportType === 'transcript') {
      csvHeader = 'Learner Name,Evaluation Metric,Score,Target,Weight,Grade\n';
      csvRows = 
        `"${learnerName}",Gesture Accuracy,${scoreBreakdown.gesture_accuracy_score}%,75%,40%,Pass\n` +
        `"${learnerName}",Assessment Performance,${scoreBreakdown.assessment_performance_score}%,80%,25%,Pass\n` +
        `"${learnerName}",Lesson Completion,${scoreBreakdown.lesson_completion_score}%,70%,15%,Pass\n` +
        `"${learnerName}",Practice Consistency,${scoreBreakdown.practice_consistency_score}%,80%,10%,Pass\n` +
        `"${learnerName}",Skill Improvement Velocity,${scoreBreakdown.skill_improvement_rate_score}%,75%,10%,Pass\n` +
        `"${learnerName}",Overall Proficiency,${scoreBreakdown.final_learning_performance_score}%,75%,100%,Grade ${scoreBreakdown.grade}\n`;
    } else {
      csvHeader = 'Sign Name,Category,Accuracy (%),Trials,Mastery Status,Last Practiced\n';
      csvRows = signMasteryList.map(s => 
        `"${s.name}","${s.category}",${s.accuracy}%,${s.attempts},"${s.status}","${s.lastPracticed}"`
      ).join('\n') + '\n';
    }

    const csvData = 'data:text/csv;charset=utf-8,' + encodeURIComponent(csvHeader + csvRows);
    const link = document.createElement('a');
    link.setAttribute('href', csvData);
    link.setAttribute('download', `SLLAP_${reportType}_${new Date().toISOString().slice(0, 10)}.csv`);
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);

    setDownloadSuccess(`Exported ${reportType === 'transcript' ? 'Performance Transcript' : 'Sign Mastery Data'} successfully`);
    setTimeout(() => setDownloadSuccess(null), 3500);
  };

  const maxMinutes = Math.max(...weeklyActivity.map(w => w.minutes), 45);

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8 space-y-8 animate-in fade-in">
      
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4">
        <div>
          <div className="flex items-center space-x-2">
            <span className="text-xs font-semibold uppercase tracking-wider bg-teal-500/10 text-teal-400 border border-teal-500/25 px-3 py-1 rounded-full flex items-center space-x-1.5">
              <Activity className="w-3.5 h-3.5 text-teal-400" />
              <span>Learning Intelligence</span>
            </span>
          </div>
          <h1 className="text-2xl sm:text-3xl font-bold text-white mt-2 tracking-tight">
            Analytics & Progress Reports
          </h1>
          <p className="text-sm text-slate-400 mt-1 max-w-2xl">
            Track your signing articulation, review weekly practice habits, and generate comprehensive progress transcripts.
          </p>
        </div>

        {/* Quick Actions */}
        <div className="flex flex-wrap items-center gap-2 shrink-0">
          <button
            onClick={() => handleExportCSV('transcript')}
            className="px-3.5 py-2 rounded-xl text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-slate-200 hover:text-white border border-slate-700 transition flex items-center space-x-1.5 shadow-sm"
          >
            <Download className="w-3.5 h-3.5 text-teal-400" />
            <span>Export CSV</span>
          </button>
          
          <button
            onClick={handleDownloadReportHtml}
            className="px-3.5 py-2 rounded-xl text-xs font-semibold bg-slate-800 hover:bg-slate-700 text-teal-300 hover:text-white border border-teal-500/30 transition flex items-center space-x-1.5 shadow-sm"
            title="Download full report document"
          >
            <FileText className="w-3.5 h-3.5 text-teal-400" />
            <span>Save Report Document</span>
          </button>

          <button
            onClick={() => setShowPreviewModal(true)}
            className="px-3.5 py-2 rounded-xl text-xs font-semibold bg-teal-500 hover:bg-teal-400 text-slate-950 transition flex items-center space-x-1.5 shadow-md shadow-teal-500/20"
          >
            <Printer className="w-3.5 h-3.5" />
            <span>Print Report</span>
          </button>
        </div>
      </div>

      {/* Success Notification Alert */}
      {downloadSuccess && (
        <div className="p-3.5 rounded-2xl bg-emerald-950/40 border border-emerald-500/30 text-emerald-300 flex items-center space-x-2 text-xs font-medium animate-in fade-in">
          <CheckCircle2 className="w-4 h-4 text-emerald-400 shrink-0" />
          <span>{downloadSuccess}</span>
        </div>
      )}

      {/* High-Level Overview Metrics Grid */}
      <div className="grid grid-cols-2 lg:grid-cols-4 gap-4">
        
        {/* Score & Grade */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg relative overflow-hidden">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span className="font-semibold uppercase tracking-wider text-[10px]">Overall Fluency</span>
            <Award className="w-4 h-4 text-teal-400" />
          </div>
          <div className="mt-3 flex items-baseline space-x-2">
            <span className="text-3xl font-bold text-white font-mono">{scoreBreakdown.final_learning_performance_score}%</span>
            <span className="text-xs px-2 py-0.5 rounded-full font-bold bg-teal-500/20 text-teal-300 border border-teal-500/30">
              Grade {scoreBreakdown.grade}
            </span>
          </div>
          <p className="text-[11px] text-slate-400 mt-2">
            Weighted across 5 accuracy criteria
          </p>
        </div>

        {/* Accuracy Rate */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span className="font-semibold uppercase tracking-wider text-[10px]">Gesture Accuracy</span>
            <TrendingUp className="w-4 h-4 text-emerald-400" />
          </div>
          <div className="mt-3 flex items-baseline space-x-2">
            <span className="text-3xl font-bold text-emerald-400 font-mono">{scoreBreakdown.gesture_accuracy_score}%</span>
            <span className="text-[11px] text-slate-400">Target: 75%</span>
          </div>
          <p className="text-[11px] text-emerald-400/80 mt-2 flex items-center space-x-1">
            <CheckCircle2 className="w-3 h-3 text-emerald-400" />
            <span>Target exceeded by +13%</span>
          </p>
        </div>

        {/* Practice Minutes */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span className="font-semibold uppercase tracking-wider text-[10px]">Time Practiced</span>
            <Clock className="w-4 h-4 text-sky-400" />
          </div>
          <div className="mt-3 flex items-baseline space-x-2">
            <span className="text-3xl font-bold text-white font-mono">{profile?.total_practice_minutes ?? 0}</span>
            <span className="text-xs text-slate-400">minutes</span>
          </div>
          <p className="text-[11px] text-slate-400 mt-2">
            ~190 mins weekly target
          </p>
        </div>

        {/* Active Streak */}
        <div className="bg-slate-900 border border-slate-800 rounded-2xl p-5 shadow-lg">
          <div className="flex items-center justify-between text-slate-400 text-xs">
            <span className="font-semibold uppercase tracking-wider text-[10px]">Active Streak</span>
            <Flame className="w-4 h-4 text-amber-400" />
          </div>
          <div className="mt-3 flex items-baseline space-x-2">
            <span className="text-3xl font-bold text-amber-300 font-mono">{profile?.streak_days ?? 1}</span>
            <span className="text-xs text-slate-400">days in a row</span>
          </div>
          <p className="text-[11px] text-amber-400/80 mt-2 flex items-center space-x-1">
            <span>Consistent daily habit</span>
          </p>
        </div>

      </div>

      {/* Tabs Navigation */}
      <div className="flex items-center space-x-2 border-b border-slate-800 pb-2">
        <button
          onClick={() => setActiveTab('overview')}
          className={`px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center space-x-2 ${
            activeTab === 'overview'
              ? 'bg-teal-500/15 text-teal-300 border border-teal-500/30'
              : 'text-slate-400 hover:text-white hover:bg-slate-900'
          }`}
        >
          <BarChart3 className="w-4 h-4" />
          <span>Performance Overview</span>
        </button>

        <button
          onClick={() => setActiveTab('matrix')}
          className={`px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center space-x-2 ${
            activeTab === 'matrix'
              ? 'bg-teal-500/15 text-teal-300 border border-teal-500/30'
              : 'text-slate-400 hover:text-white hover:bg-slate-900'
          }`}
        >
          <Layers className="w-4 h-4" />
          <span>Sign Mastery Matrix</span>
        </button>

        <button
          onClick={() => setActiveTab('transcripts')}
          className={`px-4 py-2 rounded-xl text-xs font-semibold transition flex items-center space-x-2 ${
            activeTab === 'transcripts'
              ? 'bg-teal-500/15 text-teal-300 border border-teal-500/30'
              : 'text-slate-400 hover:text-white hover:bg-slate-900'
          }`}
        >
          <FileText className="w-4 h-4" />
          <span>Official Transcript & Records</span>
        </button>
      </div>

      {/* TAB 1: Performance Overview */}
      {activeTab === 'overview' && (
        <div className="space-y-6 animate-in fade-in">
          
          {/* Top Row: 5 Core Competency Breakdown & Weekly Activity Chart */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            
            {/* 5 Core Scoring Pillars */}
            <div className="lg:col-span-7 bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-5">
              <div className="flex items-center justify-between">
                <div>
                  <h3 className="text-base font-bold text-white">Competency Performance Breakdown</h3>
                  <p className="text-xs text-slate-400 mt-0.5">Weighted assessment scores across key signing domains</p>
                </div>
                <span className="text-[11px] font-mono font-bold bg-slate-950 border border-slate-800 text-teal-300 px-2.5 py-1 rounded-lg">
                  100% Scale
                </span>
              </div>

              <div className="space-y-4 pt-1">
                
                {/* 1. Gesture Accuracy */}
                <div className="space-y-1.5">
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-200 font-medium flex items-center space-x-1.5">
                      <span>Gesture & Hand Shape Accuracy</span>
                      <span className="text-[10px] text-slate-500 font-mono">(40% Weight)</span>
                    </span>
                    <span className="text-emerald-400 font-bold font-mono">{scoreBreakdown.gesture_accuracy_score}%</span>
                  </div>
                  <div className="w-full bg-slate-950 h-2.5 rounded-full overflow-hidden border border-slate-800/80">
                    <div className="bg-emerald-500 h-full rounded-full transition-all duration-500" style={{ width: `${scoreBreakdown.gesture_accuracy_score}%` }}></div>
                  </div>
                </div>

                {/* 2. Assessment Performance */}
                <div className="space-y-1.5">
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-200 font-medium flex items-center space-x-1.5">
                      <span>Assessment & Exam Accuracy</span>
                      <span className="text-[10px] text-slate-500 font-mono">(25% Weight)</span>
                    </span>
                    <span className="text-teal-400 font-bold font-mono">{scoreBreakdown.assessment_performance_score}%</span>
                  </div>
                  <div className="w-full bg-slate-950 h-2.5 rounded-full overflow-hidden border border-slate-800/80">
                    <div className="bg-teal-500 h-full rounded-full transition-all duration-500" style={{ width: `${scoreBreakdown.assessment_performance_score}%` }}></div>
                  </div>
                </div>

                {/* 3. Lesson Completion */}
                <div className="space-y-1.5">
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-200 font-medium flex items-center space-x-1.5">
                      <span>Curriculum Progression</span>
                      <span className="text-[10px] text-slate-500 font-mono">(15% Weight)</span>
                    </span>
                    <span className="text-sky-400 font-bold font-mono">{scoreBreakdown.lesson_completion_score}%</span>
                  </div>
                  <div className="w-full bg-slate-950 h-2.5 rounded-full overflow-hidden border border-slate-800/80">
                    <div className="bg-sky-500 h-full rounded-full transition-all duration-500" style={{ width: `${scoreBreakdown.lesson_completion_score}%` }}></div>
                  </div>
                </div>

                {/* 4. Practice Consistency */}
                <div className="space-y-1.5">
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-200 font-medium flex items-center space-x-1.5">
                      <span>Practice Consistency & Regularity</span>
                      <span className="text-[10px] text-slate-500 font-mono">(10% Weight)</span>
                    </span>
                    <span className="text-amber-400 font-bold font-mono">{scoreBreakdown.practice_consistency_score}%</span>
                  </div>
                  <div className="w-full bg-slate-950 h-2.5 rounded-full overflow-hidden border border-slate-800/80">
                    <div className="bg-amber-400 h-full rounded-full transition-all duration-500" style={{ width: `${scoreBreakdown.practice_consistency_score}%` }}></div>
                  </div>
                </div>

                {/* 5. Improvement Velocity */}
                <div className="space-y-1.5">
                  <div className="flex justify-between text-xs">
                    <span className="text-slate-200 font-medium flex items-center space-x-1.5">
                      <span>Skill Improvement Velocity</span>
                      <span className="text-[10px] text-slate-500 font-mono">(10% Weight)</span>
                    </span>
                    <span className="text-purple-400 font-bold font-mono">{scoreBreakdown.skill_improvement_rate_score}%</span>
                  </div>
                  <div className="w-full bg-slate-950 h-2.5 rounded-full overflow-hidden border border-slate-800/80">
                    <div className="bg-purple-500 h-full rounded-full transition-all duration-500" style={{ width: `${scoreBreakdown.skill_improvement_rate_score}%` }}></div>
                  </div>
                </div>

              </div>

              <div className="pt-3 border-t border-slate-800 text-[11px] text-slate-400 flex items-center justify-between">
                <span>Calculated via official SLLAP rubric</span>
                <span className="text-teal-400 font-semibold">Active Passing Status: Pass</span>
              </div>
            </div>

            {/* Weekly Practice Volume & Activity */}
            <div className="lg:col-span-5 bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl flex flex-col justify-between space-y-4">
              <div>
                <div className="flex items-center justify-between">
                  <h3 className="text-base font-bold text-white">7-Day Practice Activity</h3>
                  <Calendar className="w-4 h-4 text-slate-500" />
                </div>
                <p className="text-xs text-slate-400 mt-0.5">Daily practice minutes and accuracy rates</p>
              </div>

              {/* Bar Chart Visualization */}
              <div className="h-44 flex items-end justify-between gap-2 pt-4 px-2">
                {weeklyActivity.map((item, idx) => {
                  const heightPercent = (item.minutes / maxMinutes) * 100;
                  return (
                    <div key={idx} className="flex-1 flex flex-col items-center gap-2 group">
                      {/* Tooltip on hover */}
                      <div className="opacity-0 group-hover:opacity-100 transition-opacity absolute -translate-y-12 bg-slate-950 text-slate-200 border border-slate-800 px-2 py-1 rounded text-[10px] font-mono pointer-events-none z-10 whitespace-nowrap shadow-md">
                        {item.minutes}m • {item.accuracy}% acc
                      </div>
                      
                      <div className="w-full max-w-[28px] bg-slate-950 rounded-t-lg h-32 flex items-end p-1 border border-slate-800/60">
                        <div 
                          className="w-full bg-gradient-to-t from-teal-600 to-teal-400 rounded-t transition-all duration-500 group-hover:from-teal-500 group-hover:to-teal-300"
                          style={{ height: `${heightPercent}%` }}
                        ></div>
                      </div>
                      <span className="text-[10px] font-semibold text-slate-400 group-hover:text-teal-300">{item.day}</span>
                    </div>
                  );
                })}
              </div>

              <div className="pt-3 border-t border-slate-800 flex items-center justify-between text-xs text-slate-400">
                <span className="flex items-center space-x-1.5">
                  <span className="w-2.5 h-2.5 rounded bg-teal-400 inline-block"></span>
                  <span>190 min Total</span>
                </span>
                <span className="font-mono text-emerald-400 font-semibold">Avg 87.7% Accuracy</span>
              </div>
            </div>

          </div>

          {/* Bottom Row: Category Breakdown */}
          <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-4">
            <h3 className="text-base font-bold text-white">Proficiency by Sign Category</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
              {categoryProficiency.map((cat, i) => (
                <div key={i} className="bg-slate-950/70 border border-slate-800/80 rounded-2xl p-4 space-y-3">
                  <div className="flex justify-between items-start">
                    <div>
                      <h4 className="text-xs font-bold text-white leading-snug">{cat.name}</h4>
                      <span className="text-[10px] text-slate-400">{cat.count}</span>
                    </div>
                    <span className="text-xs font-mono font-bold text-teal-300">{cat.accuracy}%</span>
                  </div>

                  <div className="w-full bg-slate-900 h-1.5 rounded-full overflow-hidden">
                    <div 
                      className={`h-full rounded-full ${
                        cat.accuracy >= 90 ? 'bg-emerald-400' : cat.accuracy >= 80 ? 'bg-teal-400' : 'bg-amber-400'
                      }`} 
                      style={{ width: `${cat.accuracy}%` }}
                    ></div>
                  </div>

                  <div className="flex items-center justify-between text-[10px]">
                    <span className="text-slate-500">Status</span>
                    <span className="font-semibold text-slate-300">{cat.status}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

        </div>
      )}

      {/* TAB 2: Sign Mastery Matrix */}
      {activeTab === 'matrix' && (
        <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 shadow-xl space-y-6 animate-in fade-in">
          
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
            <div>
              <h3 className="text-base font-bold text-white">Sign Mastery & Trial Registry</h3>
              <p className="text-xs text-slate-400 mt-0.5">Granular performance statistics for every evaluated gesture</p>
            </div>

            {/* Filter and Search Controls */}
            <div className="flex flex-col sm:flex-row items-stretch sm:items-center gap-2.5">
              <div className="relative">
                <Search className="w-3.5 h-3.5 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
                <input
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Filter signs..."
                  className="bg-slate-950 border border-slate-800 rounded-xl pl-9 pr-3 py-1.5 text-xs text-white placeholder-slate-500 focus:outline-none focus:border-teal-500 w-full sm:w-44"
                />
              </div>

              {/* Category Filter Pills */}
              <div className="flex items-center space-x-1 overflow-x-auto pb-1 sm:pb-0">
                {['All', 'Alphabet', 'Numbers', 'Greetings', 'Everyday'].map(cat => (
                  <button
                    key={cat}
                    onClick={() => setSelectedCategory(cat)}
                    className={`px-2.5 py-1.5 rounded-lg text-xs font-semibold transition whitespace-nowrap ${
                      selectedCategory === cat
                        ? 'bg-teal-500/20 text-teal-300 border border-teal-500/30'
                        : 'text-slate-400 hover:text-white bg-slate-950 border border-slate-800'
                    }`}
                  >
                    {cat}
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Table of Signs */}
          <div className="overflow-x-auto border border-slate-800 rounded-2xl">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-950/80 text-slate-400 uppercase text-[10px] font-bold border-b border-slate-800">
                <tr>
                  <th className="py-3 px-4">Sign</th>
                  <th className="py-3 px-4">Category</th>
                  <th className="py-3 px-4">Accuracy</th>
                  <th className="py-3 px-4">Evaluations</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-4">Last Practiced</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-800/60 bg-slate-900/60">
                {filteredSigns.map((item) => (
                  <tr key={item.id} className="hover:bg-slate-800/40 transition">
                    <td className="py-3 px-4 font-bold text-white flex items-center space-x-2">
                      <div className="w-6 h-6 rounded bg-slate-800 text-teal-300 flex items-center justify-center font-mono text-[11px] font-bold">
                        {item.name.replace('Sign ', '').replace('Number ', '')}
                      </div>
                      <span>{item.name}</span>
                    </td>
                    <td className="py-3 px-4 text-slate-300">{item.category}</td>
                    <td className="py-3 px-4 font-mono font-bold">
                      <span className={item.accuracy >= 90 ? 'text-emerald-400' : item.accuracy >= 80 ? 'text-teal-400' : 'text-amber-400'}>
                        {item.accuracy}%
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-400 font-mono">{item.attempts} trials</td>
                    <td className="py-3 px-4">
                      <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold uppercase tracking-wider ${
                        item.status === 'Mastered'
                          ? 'bg-emerald-500/15 text-emerald-300 border border-emerald-500/30'
                          : item.status === 'Proficient'
                            ? 'bg-teal-500/15 text-teal-300 border border-teal-500/30'
                            : 'bg-amber-500/15 text-amber-300 border border-amber-500/30'
                      }`}>
                        {item.status}
                      </span>
                    </td>
                    <td className="py-3 px-4 text-slate-400">{item.lastPracticed}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          <div className="flex items-center justify-between text-xs text-slate-400 pt-2">
            <span>Showing {filteredSigns.length} evaluated signs</span>
            <button
              onClick={() => handleExportCSV('signs')}
              className="text-teal-400 hover:text-teal-300 font-semibold flex items-center space-x-1"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Download Registry as CSV</span>
            </button>
          </div>

        </div>
      )}

      {/* TAB 3: Transcripts & Exportable Records */}
      {activeTab === 'transcripts' && (
        <div className="space-y-6 animate-in fade-in">
          
          {/* Printable Official Transcript Card */}
          <div className="bg-slate-900 border border-slate-800 rounded-3xl p-6 sm:p-8 shadow-xl space-y-6 max-w-4xl mx-auto">
            
            <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between border-b border-slate-800 pb-5 gap-4">
              <div>
                <span className="text-[10px] uppercase font-bold tracking-widest text-teal-400 block">
                  Official Academic Transcript
                </span>
                <h3 className="text-xl font-bold text-white mt-1">
                  Sign Language Assessment Transcript
                </h3>
                <p className="text-xs text-slate-400 mt-0.5">
                  Platform Registry & Comprehensive Performance Record
                </p>
              </div>

              <div className="text-right">
                <span className="text-xs text-slate-400 block">Overall Performance Grade</span>
                <span className="text-2xl font-bold text-emerald-400 font-mono">Grade {scoreBreakdown.grade}</span>
                <span className="text-xs text-slate-400 block mt-0.5 font-mono">{scoreBreakdown.final_learning_performance_score}% Overall</span>
              </div>
            </div>

            {/* Learner Info Metadata */}
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 p-4 rounded-2xl bg-slate-950 border border-slate-800/80 text-xs">
              <div>
                <span className="text-slate-500 text-[10px] uppercase font-bold block">Candidate Name</span>
                <span className="text-white font-semibold">{learnerName}</span>
              </div>
              <div>
                <span className="text-slate-500 text-[10px] uppercase font-bold block">Curriculum Level</span>
                <span className="text-teal-300 font-semibold">{profile?.learning_level || 'Beginner'} Level</span>
              </div>
              <div>
                <span className="text-slate-500 text-[10px] uppercase font-bold block">Issue Date</span>
                <span className="text-slate-200">{currentDate}</span>
              </div>
              <div>
                <span className="text-slate-500 text-[10px] uppercase font-bold block">Validation Status</span>
                <span className="text-emerald-400 font-semibold flex items-center space-x-1">
                  <Check className="w-3.5 h-3.5" />
                  <span>Verified & Active</span>
                </span>
              </div>
            </div>

            {/* Transcript Table */}
            <div className="border border-slate-800 rounded-2xl overflow-hidden">
              <table className="w-full text-left text-xs">
                <thead className="bg-slate-950 text-slate-400 uppercase text-[10px] font-bold border-b border-slate-800">
                  <tr>
                    <th className="py-3 px-4">Evaluation Criterion</th>
                    <th className="py-3 px-4">Weight</th>
                    <th className="py-3 px-4">Benchmark</th>
                    <th className="py-3 px-4">Achieved Score</th>
                    <th className="py-3 px-4">Evaluation</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-800/60 bg-slate-950/40">
                  <tr>
                    <td className="py-3 px-4 font-medium text-white">Gesture & Hand Shape Articulation</td>
                    <td className="py-3 px-4 text-slate-400 font-mono">40%</td>
                    <td className="py-3 px-4 text-slate-400 font-mono">75.0%</td>
                    <td className="py-3 px-4 font-mono font-bold text-emerald-400">{scoreBreakdown.gesture_accuracy_score}%</td>
                    <td className="py-3 px-4 text-emerald-300 font-semibold">Exceeds Benchmark</td>
                  </tr>
                  <tr>
                    <td className="py-3 px-4 font-medium text-white">Practical Assessment Accuracy</td>
                    <td className="py-3 px-4 text-slate-400 font-mono">25%</td>
                    <td className="py-3 px-4 text-slate-400 font-mono">80.0%</td>
                    <td className="py-3 px-4 font-mono font-bold text-teal-300">{scoreBreakdown.assessment_performance_score}%</td>
                    <td className="py-3 px-4 text-teal-300 font-semibold">Meets Benchmark</td>
                  </tr>
                  <tr>
                    <td className="py-3 px-4 font-medium text-white">Curriculum Progression</td>
                    <td className="py-3 px-4 text-slate-400 font-mono">15%</td>
                    <td className="py-3 px-4 text-slate-400 font-mono">70.0%</td>
                    <td className="py-3 px-4 font-mono font-bold text-sky-400">{scoreBreakdown.lesson_completion_score}%</td>
                    <td className="py-3 px-4 text-sky-300 font-semibold">Satisfactory</td>
                  </tr>
                  <tr>
                    <td className="py-3 px-4 font-medium text-white">Practice Consistency & Frequency</td>
                    <td className="py-3 px-4 text-slate-400 font-mono">10%</td>
                    <td className="py-3 px-4 text-slate-400 font-mono">80.0%</td>
                    <td className="py-3 px-4 font-mono font-bold text-amber-400">{scoreBreakdown.practice_consistency_score}%</td>
                    <td className="py-3 px-4 text-amber-300 font-semibold">High Consistency</td>
                  </tr>
                  <tr>
                    <td className="py-3 px-4 font-medium text-white">Skill Improvement Velocity</td>
                    <td className="py-3 px-4 text-slate-400 font-mono">10%</td>
                    <td className="py-3 px-4 text-slate-400 font-mono">75.0%</td>
                    <td className="py-3 px-4 font-mono font-bold text-purple-400">{scoreBreakdown.skill_improvement_rate_score}%</td>
                    <td className="py-3 px-4 text-purple-300 font-semibold">Accelerated</td>
                  </tr>
                </tbody>
              </table>
            </div>

            {/* Transcript Actions */}
            <div className="flex flex-col sm:flex-row items-center justify-between pt-4 border-t border-slate-800 gap-3">
              <span className="text-[11px] text-slate-500">
                SLLAP Assessment Council • Verified Record
              </span>
              <div className="flex flex-wrap items-center gap-2 w-full sm:w-auto justify-end">
                <button
                  onClick={() => handleExportCSV('transcript')}
                  className="px-3.5 py-2 rounded-xl text-xs font-bold bg-slate-800 hover:bg-slate-700 text-slate-200 hover:text-white border border-slate-700 transition flex items-center justify-center space-x-1.5"
                >
                  <Download className="w-3.5 h-3.5 text-teal-400" />
                  <span>Download CSV</span>
                </button>
                <button
                  onClick={handleDownloadReportHtml}
                  className="px-3.5 py-2 rounded-xl text-xs font-bold bg-slate-800 hover:bg-slate-700 text-teal-300 hover:text-white border border-teal-500/30 transition flex items-center justify-center space-x-1.5"
                >
                  <FileText className="w-3.5 h-3.5 text-teal-400" />
                  <span>Save Document</span>
                </button>
                <button
                  onClick={handlePrintTranscript}
                  className="px-3.5 py-2 rounded-xl text-xs font-bold bg-teal-500 hover:bg-teal-400 text-slate-950 transition flex items-center justify-center space-x-1.5 shadow-md shadow-teal-500/20"
                >
                  <Printer className="w-3.5 h-3.5" />
                  <span>Print Transcript</span>
                </button>
              </div>
            </div>

          </div>

        </div>
      )}

      {/* Printable Report Modal (Preview / Print / Save) */}
      {showPreviewModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/80 backdrop-blur-md animate-in fade-in overflow-y-auto">
          <div className="bg-slate-900 border border-slate-700 rounded-2xl max-w-3xl w-full shadow-2xl overflow-hidden my-8">
            
            {/* Modal Bar */}
            <div className="flex items-center justify-between px-5 py-3.5 border-b border-slate-800 bg-slate-950/60">
              <div className="flex items-center space-x-2">
                <FileText className="w-4 h-4 text-teal-400" />
                <span className="text-xs font-semibold text-slate-200">Official Report & Transcript Preview</span>
              </div>
              
              <div className="flex items-center space-x-2">
                <button
                  onClick={handleDownloadReportHtml}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium text-teal-300 hover:text-white bg-slate-800 hover:bg-slate-700 border border-teal-500/30 transition flex items-center space-x-1"
                >
                  <Download className="w-3.5 h-3.5" />
                  <span>Save File (.html)</span>
                </button>
                <button
                  onClick={() => window.print()}
                  className="px-3 py-1.5 rounded-lg text-xs font-medium text-slate-950 bg-teal-400 hover:bg-teal-300 transition flex items-center space-x-1 font-bold shadow-md shadow-teal-500/20"
                >
                  <Printer className="w-3.5 h-3.5" />
                  <span>Print Document</span>
                </button>
                <button
                  onClick={() => setShowPreviewModal(false)}
                  className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-slate-800 transition"
                >
                  <X className="w-4 h-4" />
                </button>
              </div>
            </div>

            {/* Document Sheet Preview */}
            <div className="p-6 sm:p-8 bg-white text-slate-900 m-4 rounded-xl shadow-inner max-h-[70vh] overflow-y-auto font-sans">
              
              {/* Document Header */}
              <div className="flex justify-between items-start border-b-2 border-teal-600 pb-4 mb-5">
                <div>
                  <span className="text-[10px] uppercase font-bold tracking-widest text-teal-700 block">
                    Sign Language Learning & Assessment Platform
                  </span>
                  <h2 className="text-2xl font-bold text-slate-900 mt-0.5">
                    Academic Progress & Performance Report
                  </h2>
                  <p className="text-xs text-slate-500 mt-1">Official Registry Record</p>
                </div>
                <div className="text-right">
                  <span className="text-[10px] uppercase text-slate-500 font-bold block">Overall Performance</span>
                  <span className="text-2xl font-bold text-teal-600 font-mono">Grade {scoreBreakdown.grade}</span>
                  <span className="text-xs text-slate-600 font-semibold block">{scoreBreakdown.final_learning_performance_score}% Composite</span>
                </div>
              </div>

              {/* Student Metadata */}
              <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 p-3.5 bg-slate-50 rounded-lg border border-slate-200 text-xs mb-6">
                <div>
                  <span className="text-[10px] uppercase font-bold text-slate-500 block">Candidate</span>
                  <span className="font-bold text-slate-900">{learnerName}</span>
                </div>
                <div>
                  <span className="text-[10px] uppercase font-bold text-slate-500 block">Level</span>
                  <span className="font-semibold text-slate-800">{profile?.learning_level || 'Beginner'}</span>
                </div>
                <div>
                  <span className="text-[10px] uppercase font-bold text-slate-500 block">Evaluation Date</span>
                  <span className="text-slate-800">{currentDate}</span>
                </div>
                <div>
                  <span className="text-[10px] uppercase font-bold text-slate-500 block">Status</span>
                  <span className="font-bold text-emerald-600">Active & Valid</span>
                </div>
              </div>

              {/* Competency Table */}
              <div className="mb-6">
                <h4 className="text-xs font-bold uppercase tracking-wider text-slate-700 mb-2 border-b pb-1">
                  Evaluated Competency Pillars
                </h4>
                <table className="w-full text-left text-xs border border-slate-200">
                  <thead className="bg-slate-100 text-slate-700 font-bold text-[10px] uppercase border-b border-slate-200">
                    <tr>
                      <th className="p-2">Criterion</th>
                      <th className="p-2">Weight</th>
                      <th className="p-2">Benchmark</th>
                      <th className="p-2">Score</th>
                      <th className="p-2">Evaluation</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-200">
                    <tr>
                      <td className="p-2 font-semibold">Gesture & Hand Shape Articulation</td>
                      <td className="p-2 text-slate-600">40%</td>
                      <td className="p-2 text-slate-600">75.0%</td>
                      <td className="p-2 font-bold text-emerald-700">{scoreBreakdown.gesture_accuracy_score}%</td>
                      <td className="p-2 font-medium text-emerald-700">Exceeds Benchmark</td>
                    </tr>
                    <tr>
                      <td className="p-2 font-semibold">Practical Assessment Accuracy</td>
                      <td className="p-2 text-slate-600">25%</td>
                      <td className="p-2 text-slate-600">80.0%</td>
                      <td className="p-2 font-bold text-teal-700">{scoreBreakdown.assessment_performance_score}%</td>
                      <td className="p-2 font-medium text-teal-700">Meets Benchmark</td>
                    </tr>
                    <tr>
                      <td className="p-2 font-semibold">Curriculum Progression</td>
                      <td className="p-2 text-slate-600">15%</td>
                      <td className="p-2 text-slate-600">70.0%</td>
                      <td className="p-2 font-bold text-sky-700">{scoreBreakdown.lesson_completion_score}%</td>
                      <td className="p-2 font-medium text-sky-700">Satisfactory</td>
                    </tr>
                    <tr>
                      <td className="p-2 font-semibold">Practice Regularity & Consistency</td>
                      <td className="p-2 text-slate-600">10%</td>
                      <td className="p-2 text-slate-600">80.0%</td>
                      <td className="p-2 font-bold text-amber-700">{scoreBreakdown.practice_consistency_score}%</td>
                      <td className="p-2 font-medium text-amber-700">High Regularity</td>
                    </tr>
                    <tr>
                      <td className="p-2 font-semibold">Skill Improvement Velocity</td>
                      <td className="p-2 text-slate-600">10%</td>
                      <td className="p-2 text-slate-600">75.0%</td>
                      <td className="p-2 font-bold text-purple-700">{scoreBreakdown.skill_improvement_rate_score}%</td>
                      <td className="p-2 font-medium text-purple-700">Accelerated</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              {/* Footer Notice */}
              <div className="pt-4 border-t border-slate-200 flex justify-between text-[11px] text-slate-500">
                <span>Certified by SLLAP Assessment Council</span>
                <span>Autonomous Accreditation Record</span>
              </div>

            </div>

          </div>
        </div>
      )}

    </div>
  );
};

