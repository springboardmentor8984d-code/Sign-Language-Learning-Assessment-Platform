import { useEffect, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import { downloadCertificatePdf } from "../services/certificateService";
import {
    CheckCircle2,
    XCircle,
    Award,
    Download,
    ArrowRight,
    RotateCcw,
    FileText,
    Sparkles,
    BookOpen,
    TrendingUp
} from "lucide-react";

function AssessmentResult() {
    const { state } = useLocation();
    const navigate = useNavigate();
    const { id } = useParams();

    const [result, setResult] = useState(state?.result || null);
    const [loading, setLoading] = useState(!state?.result);
    const [fetchError, setFetchError] = useState(false);
    const [downloading, setDownloading] = useState(false);

    useEffect(() => {
        if (!result && id) {
            fetchLatestResult();
        }
    }, [id, result]);

    const fetchLatestResult = async () => {
        setLoading(true);
        setFetchError(false);
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/assessments/${id}/latest-result`, {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setResult(data);
            } else {
                setFetchError(true);
            }
        } catch (err) {
            console.error("Failed to load latest assessment result:", err);
            setFetchError(true);
        } finally {
            setLoading(false);
        }
    };

    if (loading) {
        return (
            <MainLayout>
                <div className="py-20 text-center text-slate-500 font-medium">
                    <p>Loading assessment results...</p>
                </div>
            </MainLayout>
        );
    }

    if (fetchError || !result) {
        return (
            <MainLayout>
                <div className="py-20 text-center text-slate-500 font-medium space-y-4">
                    <p>No assessment result record found for this session.</p>
                    <button
                        onClick={() => navigate("/assessments")}
                        className="px-6 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-xl shadow cursor-pointer uppercase tracking-wider"
                    >
                        Back to Assessments
                    </button>
                </div>
            </MainLayout>
        );
    }

    const handleDownloadPdf = async () => {
        if (!result.certificate?.cert_code) {
            alert("Certificate not found.");
            return;
        }
        setDownloading(true);
        try {
            await downloadCertificatePdf(result.certificate.cert_code);
        } finally {
            setDownloading(false);
        }
    };

    const incorrectCount = (result.total_questions || 0) - (result.correct_answers || 0);

    return (
        <MainLayout>
            <div className="max-w-4xl mx-auto space-y-8 pb-12 font-sans">
                {/* Result Hero Card */}
                <div className={`rounded-3xl p-8 md:p-12 text-white shadow-2xl text-center space-y-6 relative overflow-hidden ${
                    result.passed
                        ? "bg-gradient-to-br from-slate-900 via-emerald-950 to-slate-900 border border-emerald-500/30"
                        : "bg-gradient-to-br from-slate-900 via-red-950 to-slate-900 border border-red-500/30"
                }`}>
                    <div className="w-20 h-20 rounded-3xl mx-auto flex items-center justify-center shadow-xl border border-white/20 backdrop-blur-md">
                        {result.passed ? (
                            <CheckCircle2 className="w-12 h-12 text-emerald-400" />
                        ) : (
                            <XCircle className="w-12 h-12 text-red-400" />
                        )}
                    </div>

                    <div className="space-y-2">
                        <span className={`inline-block px-4 py-1.5 rounded-full text-xs font-black uppercase tracking-widest border ${
                            result.passed
                                ? "bg-emerald-500/20 text-emerald-300 border-emerald-400/40"
                                : "bg-red-500/20 text-red-300 border-red-400/40"
                        }`}>
                            {result.passed ? "ASSESSMENT PASSED ✓" : "ASSESSMENT FAILED"}
                        </span>
                        
                        {result.course_title && (
                            <p className="text-xs text-slate-400 font-bold uppercase tracking-wider">{result.course_title}</p>
                        )}

                        <h1 className="text-4xl md:text-5xl font-black tracking-tight text-white">
                            Your Score: {result.score_percentage}%
                        </h1>
                        
                        <p className="text-slate-300 text-sm">
                            Required passing score: {result.passing_score}% &bull; {result.correct_answers} of {result.total_questions} questions correct
                        </p>
                    </div>

                    {/* Stats Breakdown Bar */}
                    <div className="grid grid-cols-3 gap-3 max-w-lg mx-auto pt-2">
                        <div className="bg-white/10 backdrop-blur-md p-3 rounded-2xl border border-white/10 text-center">
                            <span className="text-[10px] text-slate-300 font-bold uppercase block">Correct</span>
                            <span className="text-xl font-black text-emerald-300 mt-0.5 block">{result.correct_answers}</span>
                        </div>
                        <div className="bg-white/10 backdrop-blur-md p-3 rounded-2xl border border-white/10 text-center">
                            <span className="text-[10px] text-slate-300 font-bold uppercase block">Incorrect</span>
                            <span className="text-xl font-black text-red-300 mt-0.5 block">{incorrectCount}</span>
                        </div>
                        <div className="bg-white/10 backdrop-blur-md p-3 rounded-2xl border border-white/10 text-center">
                            <span className="text-[10px] text-slate-300 font-bold uppercase block">Accuracy</span>
                            <span className="text-xl font-black text-blue-300 mt-0.5 block">{result.score_percentage}%</span>
                        </div>
                    </div>

                    {/* Certificate Issued Banner */}
                    {result.passed && result.certificate && (
                        <div className="bg-white/10 backdrop-blur-md p-6 rounded-2xl border border-white/20 max-w-xl mx-auto text-center space-y-3">
                            <div className="flex items-center justify-center gap-2 text-amber-300 font-extrabold text-xs uppercase tracking-wider">
                                <Award className="w-4 h-4" /> Certificate Issued Successfully!
                            </div>
                            <div className="text-lg font-bold text-white">
                                Certification Level: <span className="text-emerald-300">{result.certificate.cert_level}</span>
                            </div>
                            <div className="text-xs text-slate-300 font-mono">
                                Certificate ID: {result.certificate.cert_code}
                            </div>

                            <button
                                onClick={handleDownloadPdf}
                                disabled={downloading}
                                className="w-full mt-2 bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white font-black py-3.5 px-6 rounded-xl text-xs uppercase tracking-wider shadow-lg flex items-center justify-center gap-2 transition-all cursor-pointer disabled:opacity-50"
                            >
                                <Download className="w-4 h-4" />
                                <span>{downloading ? "Downloading PDF..." : "Download Official Certificate (PDF)"}</span>
                            </button>
                        </div>
                    )}
                </div>

                {/* Per-Question Answer Breakdown */}
                {result.answers && result.answers.length > 0 && (
                    <div className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-8 shadow-sm space-y-6 transition-colors">
                        <h3 className="text-lg font-bold text-slate-900 dark:text-white">Question Performance Summary</h3>

                        <div className="divide-y divide-slate-100 dark:divide-slate-800">
                            {result.answers.map((ans, idx) => (
                                <div key={idx} className="py-4 flex items-center justify-between">
                                    <div className="flex items-center gap-3">
                                        {ans.is_correct ? (
                                            <CheckCircle2 className="w-5 h-5 text-emerald-600 dark:text-emerald-400 flex-shrink-0" />
                                        ) : (
                                            <XCircle className="w-5 h-5 text-red-600 dark:text-red-400 flex-shrink-0" />
                                        )}
                                        <div>
                                            <span className="text-xs font-bold text-slate-900 dark:text-white">
                                                Question {idx + 1}: Expected Sign '{ans.expected_sign}'
                                            </span>
                                            <div className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">
                                                Predicted: <span className="font-bold">{ans.predicted_sign}</span> ({(ans.confidence * 100).toFixed(0)}% confidence)
                                            </div>
                                        </div>
                                    </div>

                                    <span className={`px-3 py-1 rounded-full text-[10px] font-extrabold uppercase border ${
                                        ans.is_correct
                                            ? "bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800"
                                            : "bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300 border-red-200 dark:border-red-800"
                                    }`}>
                                        {ans.is_correct ? "CORRECT" : "INCORRECT"}
                                    </span>
                                </div>
                            ))}
                        </div>
                    </div>
                )}

                {/* Navigation Actions */}
                <div className="flex flex-col sm:flex-row gap-4">
                    <button
                        onClick={() => navigate(`/assessments/${id}/exam`)}
                        className="flex-1 bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-200 font-bold py-3.5 rounded-xl text-xs uppercase tracking-wider flex items-center justify-center gap-2 transition-all cursor-pointer"
                    >
                        <RotateCcw className="w-4 h-4" />
                        <span>Retake Assessment</span>
                    </button>

                    <button
                        onClick={() => navigate("/assessments")}
                        className="flex-1 bg-blue-600 hover:bg-blue-700 text-white font-bold py-3.5 rounded-xl text-xs uppercase tracking-wider flex items-center justify-center gap-2 transition-all shadow-lg shadow-blue-600/20 cursor-pointer"
                    >
                        <span>Back to Assessments</span>
                        <ArrowRight className="w-4 h-4" />
                    </button>
                </div>
            </div>
        </MainLayout>
    );
}

export default AssessmentResult;
