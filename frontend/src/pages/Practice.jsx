import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import { Play, Sparkles, AlertCircle, Award, RotateCcw, ArrowRight, BookOpen, GraduationCap, CheckCircle2 } from "lucide-react";

function Practice() {
    const navigate = useNavigate();
    const [perfData, setPerfData] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        const fetchPracticeData = async () => {
            try {
                const token = localStorage.getItem("token");
                const headers = {};
                if (token) headers["Authorization"] = `Bearer ${token}`;

                const response = await fetch("http://127.0.0.1:8000/reports/performance", { headers });
                if (response.ok) {
                    const data = await response.json();
                    setPerfData(data);
                }
            } catch (err) {
                console.warn("Could not load practice hub data:", err);
            } finally {
                setLoading(false);
            }
        };

        fetchPracticeData();
    }, []);

    const hasData = perfData && perfData.total_attempts > 0;
    const weakList = perfData ? perfData.weak_alphabets || [] : [];
    const perfMap = perfData ? perfData.alphabet_performance || {} : {};

    return (
        <MainLayout>
            <div className="p-6 max-w-7xl mx-auto space-y-6 font-sans">

                {/* TOP CARDS: PRACTICE HUB + START NEW PRACTICE + LESSONS */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                    {/* 1. Practice Hub Hero Card */}
                    <div className="md:col-span-2 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 shadow-sm flex flex-col justify-between space-y-4 transition-colors">
                        <div>
                            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-50 dark:bg-blue-950/50 border border-blue-200 dark:border-blue-800 text-blue-700 dark:text-blue-300 text-xs font-bold mb-3">
                                <Sparkles className="w-3.5 h-3.5" />
                                <span>AI-Powered Real-Time Recognition</span>
                            </div>
                            <h1 className="text-2xl md:text-3xl font-black text-slate-900 dark:text-white tracking-tight">Practice Hub</h1>
                            <p className="text-slate-600 dark:text-slate-400 text-sm mt-1 max-w-xl">
                                Train your American Sign Language gestures with instant computer vision feedback and temporal stability tracking.
                            </p>
                        </div>

                        <div className="pt-2 flex flex-wrap items-center gap-3">
                            <button
                                onClick={() => navigate("/practice-setup")}
                                className="bg-blue-600 hover:bg-blue-700 text-white font-bold px-6 py-3 rounded-xl shadow-lg shadow-blue-600/20 transition-all flex items-center gap-2 text-sm uppercase tracking-wider cursor-pointer"
                            >
                                <Play size={16} />
                                <span>Start New Practice</span>
                            </button>
                            <button
                                onClick={() => navigate("/live-practice?alphabet=A", { state: { alphabet: "A" } })}
                                className="bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 text-slate-800 dark:text-slate-200 font-bold px-5 py-3 rounded-xl transition-all text-sm cursor-pointer"
                            >
                                Quick Practice (A–Z)
                            </button>
                        </div>
                    </div>

                    {/* 2. Lessons Card (Visually Consistent) */}
                    <div className="bg-gradient-to-br from-indigo-900 to-slate-900 text-white rounded-3xl p-6 shadow-xl flex flex-col justify-between space-y-4 border border-indigo-800/40">
                        <div className="space-y-3">
                            <div className="w-10 h-10 rounded-xl bg-white/10 border border-white/20 flex items-center justify-center text-indigo-300">
                                <BookOpen className="w-5 h-5" />
                            </div>
                            <div>
                                <h3 className="text-xl font-bold tracking-tight text-white">Structured Lessons</h3>
                                <p className="text-indigo-200/80 text-xs mt-1 leading-relaxed">
                                    Study alphabet modules with reference images, videos, and landmark diagrams before practicing.
                                </p>
                            </div>
                        </div>

                        <button
                            onClick={() => navigate("/lessons")}
                            className="w-full bg-white hover:bg-indigo-50 text-indigo-950 font-bold py-3 px-4 rounded-xl text-xs uppercase tracking-wider flex items-center justify-center gap-2 transition-all shadow-md cursor-pointer"
                        >
                            <span>View Lessons</span>
                            <ArrowRight size={14} />
                        </button>
                    </div>
                </div>

                {/* PRACTICE REVISION & RECOMMENDATION CARDS */}
                <div className="grid md:grid-cols-2 gap-6">

                    {/* RECOMMENDED REVISION ALPHABETS */}
                    <div className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-6 shadow-sm space-y-4 transition-colors">
                        <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
                            <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                                <AlertCircle size={18} className="text-amber-600 dark:text-amber-400" />
                                <span>Alphabets Needing Revision</span>
                            </h3>
                            <span className="text-xs font-semibold text-slate-400">
                                {weakList.length} requiring focus
                            </span>
                        </div>

                        {!hasData ? (
                            <div className="p-6 text-center text-slate-400 text-sm">
                                Complete practice sessions to discover weak gestures.
                            </div>
                        ) : weakList.length === 0 ? (
                            <div className="p-6 text-center text-green-700 dark:text-green-300 bg-green-50 dark:bg-green-950/40 rounded-2xl text-sm font-semibold border border-green-200 dark:border-green-800">
                                ✓ Excellent! All your practiced alphabets have &ge;70% accuracy.
                            </div>
                        ) : (
                            <div className="grid grid-cols-2 gap-3">
                                {weakList.map((letter) => {
                                    const item = perfMap[letter];
                                    return (
                                        <div
                                            key={letter}
                                            className="p-3.5 bg-amber-50/70 dark:bg-amber-950/30 border border-amber-200 dark:border-amber-800/60 rounded-2xl flex items-center justify-between transition-all hover:scale-[1.02]"
                                        >
                                            <div>
                                                <span className="font-black text-amber-900 dark:text-amber-300 text-base block">Alphabet {letter}</span>
                                                <span className="text-xs text-amber-700 dark:text-amber-400 font-medium">
                                                    {item ? `${item.accuracy}% accuracy` : "Revision needed"}
                                                </span>
                                            </div>
                                            <button
                                                onClick={() => navigate(`/live-practice?alphabet=${letter}`, { state: { alphabet: letter } })}
                                                className="bg-amber-600 hover:bg-amber-700 text-white p-2 rounded-xl text-xs font-bold transition-colors cursor-pointer"
                                                title={`Practice gesture ${letter}`}
                                            >
                                                <Play size={14} />
                                            </button>
                                        </div>
                                    );
                                })}
                            </div>
                        )}
                    </div>

                    {/* TOP ACCURACY ALPHABETS */}
                    <div className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-6 shadow-sm space-y-4 transition-colors">
                        <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3">
                            <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
                                <Award size={18} className="text-emerald-600 dark:text-emerald-400" />
                                <span>Highest Accuracy Alphabets</span>
                            </h3>
                        </div>

                        {!hasData ? (
                            <div className="p-6 text-center text-slate-400 text-sm">
                                Practice sessions will populate your top masteries.
                            </div>
                        ) : (
                            <div className="space-y-2.5">
                                {Object.entries(perfMap)
                                    .sort((a, b) => b[1].accuracy - a[1].accuracy)
                                    .slice(0, 4)
                                    .map(([letter, item]) => (
                                        <div
                                            key={letter}
                                            className="p-3 bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 rounded-2xl flex items-center justify-between"
                                        >
                                            <div className="flex items-center gap-3">
                                                <span className="w-8 h-8 rounded-xl bg-emerald-100 dark:bg-emerald-950/60 text-emerald-800 dark:text-emerald-300 font-extrabold flex items-center justify-center text-sm">
                                                    {letter}
                                                </span>
                                                <span className="text-sm font-bold text-slate-800 dark:text-slate-200">Alphabet {letter}</span>
                                            </div>
                                            <div className="flex items-center gap-3">
                                                <span className="text-xs text-slate-500 dark:text-slate-400 font-medium">{item.attempts} attempts</span>
                                                <span className="text-sm font-extrabold text-emerald-600 dark:text-emerald-400">{item.accuracy}%</span>
                                            </div>
                                        </div>
                                    ))}
                            </div>
                        )}
                    </div>

                </div>

                {/* PRACTICE SESSIONS BREAKDOWN */}
                <div className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-6 shadow-sm transition-colors">
                    <div className="flex items-center justify-between border-b border-slate-100 dark:border-slate-800 pb-3 mb-4">
                        <h3 className="text-lg font-bold text-slate-900 dark:text-white">Stored Practice History Summary</h3>
                        {hasData && (
                            <span className="text-xs font-bold text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-950/40 px-3 py-1 rounded-full border border-blue-200 dark:border-blue-800">
                                {perfData.total_attempts} Recorded Attempts
                            </span>
                        )}
                    </div>

                    {!hasData ? (
                        <div className="py-12 text-center max-w-sm mx-auto">
                            <div className="w-14 h-14 bg-slate-100 dark:bg-slate-800 text-slate-400 rounded-2xl flex items-center justify-center mx-auto mb-3">
                                <Play size={24} />
                            </div>
                            <h4 className="text-base font-bold text-slate-800 dark:text-slate-200">No practice sessions recorded yet</h4>
                            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 mb-4">
                                Click below to start your first webcam practice session and build your learning history.
                            </p>
                            <button
                                onClick={() => navigate("/practice-setup")}
                                className="bg-blue-600 text-white text-xs font-bold px-5 py-2.5 rounded-xl shadow hover:bg-blue-700 transition-colors cursor-pointer"
                            >
                                Start Your First Practice
                            </button>
                        </div>
                    ) : (
                        <div className="grid md:grid-cols-3 gap-4">
                            <div className="p-4 bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-2xl">
                                <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Total Attempts</span>
                                <span className="text-2xl font-black text-slate-900 dark:text-white mt-1 block">{perfData.total_attempts}</span>
                            </div>
                            <div className="p-4 bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-2xl">
                                <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Correct Attempts</span>
                                <span className="text-2xl font-black text-emerald-600 dark:text-emerald-400 mt-1 block">{perfData.correct}</span>
                            </div>
                            <div className="p-4 bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-2xl">
                                <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Incorrect Attempts</span>
                                <span className="text-2xl font-black text-red-600 dark:text-red-400 mt-1 block">{perfData.incorrect}</span>
                            </div>
                        </div>
                    )}
                </div>

            </div>
        </MainLayout>
    );
}

export default Practice;