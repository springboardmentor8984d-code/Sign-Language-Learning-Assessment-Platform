import { useEffect, useState } from "react";
import { useLocation, useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import { ChartColumn, Award, AlertCircle, RefreshCw, ArrowLeft, Play } from "lucide-react";

const ALPHABETS = [
    "A", "B", "C", "D", "E", "F", "G", "H", "I", "J",
    "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T",
    "U", "V", "W", "X", "Y", "Z"
];

function Progress() {
    const location = useLocation();
    const navigate = useNavigate();

    const [perfData, setPerfData] = useState(null);
    const [loading, setLoading] = useState(true);

    // Passed state from a finished Live Practice session (if any)
    const sessionState = location.state;

    useEffect(() => {
        const fetchProgressData = async () => {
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
                console.warn("Could not load progress performance data:", err);
            } finally {
                setLoading(false);
            }
        };

        fetchProgressData();
    }, []);

    const hasData = perfData && perfData.total_attempts > 0;
    const perfMap = perfData ? perfData.alphabet_performance || {} : {};

    return (
        <MainLayout>
            <div className="p-6 max-w-7xl mx-auto space-y-6">

                {/* HEADER */}
                <div className="flex flex-wrap items-center justify-between gap-4">
                    <div>
                        <h1 className="text-3xl font-bold text-slate-900">Learner Progress & Analytics</h1>
                        <p className="text-slate-600 text-sm mt-1">
                            Track your overall sign language mastery, gesture accuracy trends, and alphabet progression
                        </p>
                    </div>

                    <div className="flex items-center gap-3">
                        <button
                            onClick={() => navigate("/practice-setup")}
                            className="bg-blue-600 hover:bg-blue-700 text-white font-bold px-4 py-2.5 rounded-lg text-sm transition-colors flex items-center gap-2 shadow-sm"
                        >
                            <Play size={16} />
                            <span>Practice Now</span>
                        </button>
                    </div>
                </div>

                {/* RECENT SESSION SUMMARY CARD (If redirected from Live Practice) */}
                {sessionState && (
                    <div className="bg-gradient-to-r from-blue-50 to-indigo-50 border border-blue-200 rounded-xl p-5 shadow-sm space-y-3">
                        <div className="flex items-center justify-between">
                            <span className="text-xs font-extrabold text-blue-700 uppercase tracking-wider">
                                Recent Practice Session Summary
                            </span>
                            <span className="text-xs font-bold text-blue-900 bg-blue-100 px-3 py-1 rounded-full">
                                Completed: {sessionState.completedAlphabets || 1} / {sessionState.totalAlphabets || 26}
                            </span>
                        </div>

                        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 pt-1">
                            <div>
                                <span className="text-xs text-slate-500 font-semibold block">Attempts</span>
                                <span className="text-xl font-extrabold text-slate-900">{sessionState.attempts || 0}</span>
                            </div>
                            <div>
                                <span className="text-xs text-slate-500 font-semibold block">Correct</span>
                                <span className="text-xl font-extrabold text-green-600">{sessionState.correctAttempts || 0}</span>
                            </div>
                            <div>
                                <span className="text-xs text-slate-500 font-semibold block">Incorrect</span>
                                <span className="text-xl font-extrabold text-red-600">{sessionState.incorrectAttempts || 0}</span>
                            </div>
                            <div>
                                <span className="text-xs text-slate-500 font-semibold block">Session Accuracy</span>
                                <span className="text-xl font-extrabold text-blue-600">
                                    {(sessionState.accuracy || 0).toFixed(1)}%
                                </span>
                            </div>
                        </div>
                    </div>
                )}

                {/* OVERALL PERFORMANCE CARDS */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-5">
                    <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
                        <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Total Attempts</span>
                        <span className="text-3xl font-extrabold text-slate-900 mt-2 block">
                            {loading ? "..." : perfData ? perfData.total_attempts : 0}
                        </span>
                    </div>

                    <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
                        <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Overall Accuracy</span>
                        <span className="text-3xl font-extrabold text-emerald-600 mt-2 block">
                            {loading ? "..." : perfData ? `${perfData.accuracy}%` : "0%"}
                        </span>
                    </div>

                    <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
                        <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Avg Confidence</span>
                        <span className="text-3xl font-extrabold text-indigo-600 mt-2 block">
                            {loading ? "..." : perfData ? `${(perfData.average_confidence * 100).toFixed(1)}%` : "0%"}
                        </span>
                    </div>

                    <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
                        <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Inference Speed</span>
                        <span className="text-3xl font-extrabold text-purple-600 mt-2 block">
                            {loading ? "..." : perfData ? `${perfData.average_inference_time_ms} ms` : "0 ms"}
                        </span>
                    </div>
                </div>

                {/* DETAILED ALPHABET MASTERY BREAKDOWN */}
                <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-4">
                    <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                        <h3 className="text-lg font-bold text-slate-900">Alphabet Accuracy Breakdown</h3>
                        <span className="text-xs text-slate-500 font-medium">Updated automatically from persistent attempt records</span>
                    </div>

                    {!hasData ? (
                        <div className="py-12 text-center text-slate-400 text-sm">
                            No practice attempts recorded yet. Start practicing to generate progress charts.
                        </div>
                    ) : (
                        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-4">
                            {ALPHABETS.map((letter) => {
                                const item = perfMap[letter];
                                const attempts = item ? item.attempts : 0;
                                const accuracy = item ? item.accuracy : 0;

                                return (
                                    <div key={letter} className="p-3 bg-slate-50 border border-slate-200 rounded-xl space-y-2">
                                        <div className="flex items-center justify-between text-sm">
                                            <span className="font-extrabold text-slate-900 text-base">Alphabet {letter}</span>
                                            <span className="text-xs font-bold text-slate-600">{accuracy}%</span>
                                        </div>

                                        {/* Accuracy Progress Bar */}
                                        <div className="w-full bg-slate-200 rounded-full h-2 overflow-hidden">
                                            <div
                                                className={`h-full rounded-full transition-all duration-300 ${
                                                    accuracy >= 85 ? "bg-emerald-500" : accuracy >= 70 ? "bg-blue-500" : accuracy > 0 ? "bg-amber-500" : "bg-slate-300"
                                                }`}
                                                style={{ width: `${Math.min(accuracy, 100)}%` }}
                                            />
                                        </div>

                                        <div className="flex justify-between items-center text-[10px] text-slate-500 font-semibold">
                                            <span>Attempts: {attempts}</span>
                                            <span>
                                                {attempts === 0 ? "Not Attempted" : accuracy >= 85 ? "Mastered" : accuracy >= 70 ? "Proficient" : "Needs Practice"}
                                            </span>
                                        </div>
                                    </div>
                                );
                            })}
                        </div>
                    )}
                </div>

            </div>
        </MainLayout>
    );
}

export default Progress;