import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import { downloadCertificatePdf } from "../services/certificateService";
import {
    Play,
    BookOpen,
    ChartColumn,
    FileText,
    TrendingUp,
    CheckCircle2,
    AlertCircle,
    Award,
    Sparkles,
    ArrowRight,
    RefreshCw
} from "lucide-react";

const ALPHABETS = [
    "A", "B", "C", "D", "E", "F", "G", "H", "I", "J",
    "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T",
    "U", "V", "W", "X", "Y", "Z"
];

function Dashboard() {
    const navigate = useNavigate();

    const [stats, setStats] = useState({
        totalAttempts: 0,
        accuracy: 0,
        avgConfidence: 0,
        practiceSessions: 0,
        weakAlphabets: [],
        alphabetPerformance: {}
    });

    const [loading, setLoading] = useState(true);

    const [enrolledCourses, setEnrolledCourses] = useState([]);
    const [userCertificates, setUserCertificates] = useState([]);

    useEffect(() => {
        const fetchDashboardData = async () => {
            try {
                const token = localStorage.getItem("token");
                const headers = {};
                if (token) {
                    headers["Authorization"] = `Bearer ${token}`;
                }

                const response = await fetch("http://127.0.0.1:8000/reports/performance", { headers });
                if (response.ok) {
                    const data = await response.json();
                    setStats({
                        totalAttempts: data.total_attempts || 0,
                        accuracy: data.accuracy || 0,
                        avgConfidence: (data.average_confidence || 0) * 100,
                        practiceSessions: data.total_attempts > 0 ? Math.ceil(data.total_attempts / 5) : 0,
                        weakAlphabets: data.weak_alphabets || [],
                        alphabetPerformance: data.alphabet_performance || {}
                    });
                }

                // Fetch enrolled courses
                const resCourses = await fetch("http://127.0.0.1:8000/courses/my-courses", { headers });
                if (resCourses.ok) {
                    const dataC = await resCourses.json();
                    setEnrolledCourses(dataC);
                }

                // Fetch certificates
                const resCerts = await fetch("http://127.0.0.1:8000/certificates", { headers });
                if (resCerts.ok) {
                    const dataCert = await resCerts.json();
                    setUserCertificates(dataCert);
                }
            } catch (err) {
                console.warn("Could not fetch real dashboard stats:", err);
            } finally {
                setLoading(false);
            }
        };

        fetchDashboardData();
    }, []);

    // Derived mastery calculations from real data
    const perfKeys = Object.keys(stats.alphabetPerformance);
    const hasData = stats.totalAttempts > 0;

    // Strongest & Weakest lists
    const sortedAlphabets = perfKeys
        .map(letter => ({ letter, ...stats.alphabetPerformance[letter] }))
        .sort((a, b) => b.accuracy - a.accuracy);

    const strongest = sortedAlphabets.slice(0, 3);
    const needsWork = sortedAlphabets.filter(a => a.accuracy < 70).slice(0, 3);

    // Recommended alphabet calculation
    const recommendedLetter = stats.weakAlphabets.length > 0
        ? stats.weakAlphabets[0]
        : ALPHABETS.find(l => !perfKeys.includes(l)) || "A";

    return (
        <MainLayout>
            <div className="p-6 max-w-7xl mx-auto space-y-6">

                {/* WELCOME BANNER & PRIMARY ACTION */}
                <div className="bg-gradient-to-r from-blue-700 via-indigo-700 to-slate-900 rounded-2xl p-6 text-white shadow-lg flex flex-wrap items-center justify-between gap-6">
                    <div>
                        <div className="flex items-center gap-2 bg-blue-500/30 px-3 py-1 rounded-full w-fit text-xs font-semibold mb-2 backdrop-blur-sm border border-blue-400/30">
                            <Sparkles size={14} className="text-yellow-300" />
                            <span>Sign Language AI Platform</span>
                        </div>
                        <h1 className="text-3xl font-extrabold tracking-tight">
                            Welcome back, Learner!
                        </h1>
                        <p className="text-blue-100 text-sm mt-1 max-w-xl">
                            Continue your sign language learning journey with real-time AI computer vision feedback.
                        </p>
                    </div>

                    {/* Prominent Start Practice Button (Preserves existing PracticeSetup flow) */}
                    <button
                        onClick={() => navigate("/practice-setup")}
                        className="bg-white text-blue-700 hover:bg-blue-50 font-bold px-6 py-3.5 rounded-xl shadow-md transition-all flex items-center gap-2 text-base hover:scale-105 active:scale-95"
                    >
                        <Play size={20} className="fill-blue-700" />
                        <span>Start Practice</span>
                    </button>
                </div>

                {/* QUICK STATS GRID */}
                <div className="grid grid-cols-1 md:grid-cols-4 gap-5">
                    {/* Sessions */}
                    <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Total Sessions</span>
                            <span className="text-3xl font-extrabold text-slate-900 mt-1 block">
                                {loading ? "..." : stats.practiceSessions}
                            </span>
                        </div>
                        <div className="w-12 h-12 bg-blue-50 text-blue-600 rounded-xl flex items-center justify-center font-bold">
                            <Play size={22} />
                        </div>
                    </div>

                    {/* Attempts */}
                    <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Total Attempts</span>
                            <span className="text-3xl font-extrabold text-slate-900 mt-1 block">
                                {loading ? "..." : stats.totalAttempts}
                            </span>
                        </div>
                        <div className="w-12 h-12 bg-indigo-50 text-indigo-600 rounded-xl flex items-center justify-center font-bold">
                            <TrendingUp size={22} />
                        </div>
                    </div>

                    {/* Accuracy */}
                    <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Overall Accuracy</span>
                            <span className="text-3xl font-extrabold text-emerald-600 mt-1 block">
                                {loading ? "..." : `${stats.accuracy.toFixed(1)}%`}
                            </span>
                        </div>
                        <div className="w-12 h-12 bg-emerald-50 text-emerald-600 rounded-xl flex items-center justify-center font-bold">
                            <CheckCircle2 size={22} />
                        </div>
                    </div>

                    {/* Confidence */}
                    <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm flex items-center justify-between">
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Avg Confidence</span>
                            <span className="text-3xl font-extrabold text-purple-600 mt-1 block">
                                {loading ? "..." : `${stats.avgConfidence.toFixed(1)}%`}
                            </span>
                        </div>
                        <div className="w-12 h-12 bg-purple-50 text-purple-600 rounded-xl flex items-center justify-center font-bold">
                            <Award size={22} />
                        </div>
                    </div>
                </div>

                {/* COURSE & CERTIFICATION QUICK OVERVIEW WIDGETS */}
                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    {/* Enrolled Courses Widget */}
                    <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
                        <div className="flex justify-between items-center">
                            <div className="flex items-center gap-2">
                                <BookOpen className="w-5 h-5 text-blue-600" />
                                <h3 className="text-base font-bold text-slate-900">My Active Courses</h3>
                            </div>
                            <button
                                onClick={() => navigate("/courses")}
                                className="text-xs font-bold text-blue-600 hover:text-blue-700"
                            >
                                Browse All →
                            </button>
                        </div>

                        {enrolledCourses.length === 0 ? (
                            <div className="p-4 bg-slate-50 rounded-xl text-center text-xs text-slate-500">
                                You are not enrolled in any courses yet.{" "}
                                <button onClick={() => navigate("/courses")} className="text-blue-600 font-bold underline">Enroll now</button>
                            </div>
                        ) : (
                            <div className="space-y-3">
                                {enrolledCourses.slice(0, 2).map(c => (
                                    <div key={c.course_id} className="p-3 bg-slate-50 rounded-xl border border-slate-100 space-y-2">
                                        <div className="flex justify-between text-xs font-bold text-slate-900">
                                            <span>{c.title}</span>
                                            <span className="text-blue-600">{c.progress_percentage}%</span>
                                        </div>
                                        <div className="w-full bg-slate-200 rounded-full h-1.5 overflow-hidden">
                                            <div className="bg-blue-600 h-1.5 rounded-full" style={{ width: `${c.progress_percentage}%` }} />
                                        </div>
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>

                    {/* Earned Certificates Widget */}
                    <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
                        <div className="flex justify-between items-center">
                            <div className="flex items-center gap-2">
                                <Award className="w-5 h-5 text-amber-500" />
                                <h3 className="text-base font-bold text-slate-900">My Certificates</h3>
                            </div>
                            <button
                                onClick={() => navigate("/certificates")}
                                className="text-xs font-bold text-blue-600 hover:text-blue-700"
                            >
                                View History →
                            </button>
                        </div>

                        {userCertificates.length === 0 ? (
                            <div className="p-4 bg-slate-50 rounded-xl text-center text-xs text-slate-500">
                                Complete a course assessment to earn your official certificate.
                            </div>
                        ) : (
                            <div className="space-y-2">
                                {userCertificates.slice(0, 2).map(cert => (
                                    <div key={cert.certificate_id} className="p-3 bg-amber-50/60 border border-amber-200/60 rounded-xl flex items-center justify-between">
                                        <div>
                                            <span className="text-xs font-bold text-slate-900 block">{cert.course_name}</span>
                                            <span className="text-[10px] text-amber-800 font-bold uppercase">{cert.cert_level} Level • Score: {cert.score_percentage}%</span>
                                        </div>
                                        <button
                                            onClick={() => downloadCertificatePdf(cert.cert_code)}
                                            className="px-3 py-1 bg-amber-500 text-slate-950 font-bold text-[10px] rounded-lg shadow-sm cursor-pointer hover:bg-amber-400 transition-colors"
                                        >
                                            PDF
                                        </button>
                                    </div>
                                ))}
                            </div>
                        )}
                    </div>
                </div>

                {/* MAIN CONTENT GRID */}
                <div className="grid md:grid-cols-12 gap-6">

                    {/* LEFT WORKSPACE (8 cols): Mastery & Performance */}
                    <div className="md:col-span-8 space-y-6">

                        {/* A-Z MASTERY GRID */}
                        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
                            <div className="flex items-center justify-between pb-3 border-b border-slate-100 mb-4">
                                <div>
                                    <h3 className="text-base font-bold text-slate-900">Alphabet Mastery Overview</h3>
                                    <p className="text-xs text-slate-500">Real-time status based on your practice attempts</p>
                                </div>
                                <button
                                    onClick={() => navigate("/lessons")}
                                    className="text-xs font-bold text-blue-600 hover:text-blue-700 flex items-center gap-1"
                                >
                                    <span>View All Lessons</span>
                                    <ArrowRight size={14} />
                                </button>
                            </div>

                            {/* 26 Alphabets Grid */}
                            <div className="grid grid-cols-6 sm:grid-cols-9 gap-2">
                                {ALPHABETS.map((letter) => {
                                    const perf = stats.alphabetPerformance[letter];
                                    const status = !perf
                                        ? "Not Attempted"
                                        : perf.accuracy >= 85
                                        ? "Mastered"
                                        : perf.accuracy >= 70
                                        ? "Proficient"
                                        : "Needs Practice";

                                    const badgeColor = !perf
                                        ? "bg-slate-100 text-slate-400 border-slate-200"
                                        : status === "Mastered"
                                        ? "bg-emerald-100 text-emerald-700 border-emerald-300 font-bold"
                                        : status === "Proficient"
                                        ? "bg-blue-100 text-blue-700 border-blue-300 font-bold"
                                        : "bg-amber-100 text-amber-700 border-amber-300 font-bold";

                                    return (
                                        <div
                                            key={letter}
                                            onClick={() => navigate("/live-practice", { state: { alphabet: letter } })}
                                            className={`p-2 rounded-lg border text-center cursor-pointer transition-transform hover:scale-105 ${badgeColor}`}
                                            title={`${letter}: ${status} (${perf ? perf.accuracy + "%" : "0 attempts"})`}
                                        >
                                            <span className="text-lg font-extrabold block">{letter}</span>
                                            <span className="text-[9px] font-bold block truncate">
                                                {perf ? `${perf.accuracy}%` : "New"}
                                            </span>
                                        </div>
                                    );
                                })}
                            </div>
                        </div>

                        {/* RECENT PERFORMANCE & STRENGTHS */}
                        <div className="grid md:grid-cols-2 gap-6">
                            {/* Strongest */}
                            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
                                <h4 className="text-sm font-bold text-slate-800 uppercase tracking-wider mb-3 flex items-center gap-2">
                                    <Award size={16} className="text-emerald-600" />
                                    <span>Top Performing Signs</span>
                                </h4>

                                {!hasData ? (
                                    <p className="text-xs text-slate-400 py-4 text-center">No practice history recorded yet.</p>
                                ) : strongest.length === 0 ? (
                                    <p className="text-xs text-slate-400 py-4 text-center">Complete practice sessions to see top signs.</p>
                                ) : (
                                    <div className="space-y-3">
                                        {strongest.map((item) => (
                                            <div key={item.letter} className="flex items-center justify-between text-sm">
                                                <div className="flex items-center gap-3">
                                                    <span className="w-8 h-8 rounded-lg bg-emerald-50 text-emerald-700 font-bold flex items-center justify-center border border-emerald-200">
                                                        {item.letter}
                                                    </span>
                                                    <div>
                                                        <span className="font-bold text-slate-800">Alphabet {item.letter}</span>
                                                        <span className="text-xs text-slate-400 block">{item.attempts} attempts</span>
                                                    </div>
                                                </div>
                                                <span className="font-extrabold text-emerald-600">{item.accuracy}%</span>
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </div>

                            {/* Needs Improvement */}
                            <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
                                <h4 className="text-sm font-bold text-slate-800 uppercase tracking-wider mb-3 flex items-center gap-2">
                                    <AlertCircle size={16} className="text-amber-600" />
                                    <span>Recommended for Revision</span>
                                </h4>

                                {!hasData ? (
                                    <p className="text-xs text-slate-400 py-4 text-center">Start a session to identify revision signs.</p>
                                ) : needsWork.length === 0 ? (
                                    <p className="text-xs text-green-600 font-semibold py-4 text-center">All practiced signs are above 70% accuracy!</p>
                                ) : (
                                    <div className="space-y-3">
                                        {needsWork.map((item) => (
                                            <div key={item.letter} className="flex items-center justify-between text-sm">
                                                <div className="flex items-center gap-3">
                                                    <span className="w-8 h-8 rounded-lg bg-amber-50 text-amber-700 font-bold flex items-center justify-center border border-amber-200">
                                                        {item.letter}
                                                    </span>
                                                    <div>
                                                        <span className="font-bold text-slate-800">Alphabet {item.letter}</span>
                                                        <span className="text-xs text-slate-400 block">{item.attempts} attempts</span>
                                                    </div>
                                                </div>
                                                <span className="font-extrabold text-amber-600">{item.accuracy}%</span>
                                            </div>
                                        ))}
                                    </div>
                                )}
                            </div>
                        </div>

                    </div>

                    {/* RIGHT WORKSPACE (4 cols): Recommendations & Quick Actions */}
                    <div className="md:col-span-4 space-y-6">

                        {/* RECOMMENDED NEXT PRACTICE CARD */}
                        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm">
                            <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-3">
                                Personalized AI Recommendation
                            </h3>

                            <div className="bg-indigo-50 border border-indigo-100 rounded-xl p-4 text-center">
                                <span className="text-xs font-bold text-indigo-600 uppercase">Target Practice</span>
                                <span className="text-5xl font-black text-indigo-700 block my-1">{recommendedLetter}</span>
                                <p className="text-xs text-indigo-900 font-medium">
                                    {stats.weakAlphabets.includes(recommendedLetter)
                                        ? "Needs accuracy improvement (<70%)"
                                        : "New unpracticed alphabet in curriculum"}
                                </p>
                            </div>

                            <button
                                onClick={() => navigate("/live-practice", { state: { alphabet: recommendedLetter } })}
                                className="w-full mt-4 bg-indigo-600 hover:bg-indigo-700 text-white font-bold py-2.5 rounded-lg text-sm transition-colors flex items-center justify-center gap-2 shadow-sm"
                            >
                                <Play size={16} />
                                <span>Practice {recommendedLetter} Now</span>
                            </button>
                        </div>

                        {/* QUICK NAV ACTIONS */}
                        <div className="bg-white rounded-xl border border-slate-200 p-5 shadow-sm space-y-3">
                            <h3 className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">
                                Platform Quick Actions
                            </h3>

                            <button
                                onClick={() => navigate("/practice-setup")}
                                className="w-full flex items-center justify-between p-3 rounded-lg border border-slate-200 hover:bg-slate-50 transition-colors text-left"
                            >
                                <div className="flex items-center gap-3">
                                    <div className="w-8 h-8 rounded-lg bg-blue-100 text-blue-600 flex items-center justify-center">
                                        <Play size={16} />
                                    </div>
                                    <span className="text-sm font-bold text-slate-800">Start Practice Session</span>
                                </div>
                                <ArrowRight size={16} className="text-slate-400" />
                            </button>

                            <button
                                onClick={() => navigate("/lessons")}
                                className="w-full flex items-center justify-between p-3 rounded-lg border border-slate-200 hover:bg-slate-50 transition-colors text-left"
                            >
                                <div className="flex items-center gap-3">
                                    <div className="w-8 h-8 rounded-lg bg-indigo-100 text-indigo-600 flex items-center justify-center">
                                        <BookOpen size={16} />
                                    </div>
                                    <span className="text-sm font-bold text-slate-800">Browse Sign Lessons</span>
                                </div>
                                <ArrowRight size={16} className="text-slate-400" />
                            </button>

                            <button
                                onClick={() => navigate("/progress")}
                                className="w-full flex items-center justify-between p-3 rounded-lg border border-slate-200 hover:bg-slate-50 transition-colors text-left"
                            >
                                <div className="flex items-center gap-3">
                                    <div className="w-8 h-8 rounded-lg bg-purple-100 text-purple-600 flex items-center justify-center">
                                        <ChartColumn size={16} />
                                    </div>
                                    <span className="text-sm font-bold text-slate-800">View Progress Analytics</span>
                                </div>
                                <ArrowRight size={16} className="text-slate-400" />
                            </button>

                            <button
                                onClick={() => navigate("/reports")}
                                className="w-full flex items-center justify-between p-3 rounded-lg border border-slate-200 hover:bg-slate-50 transition-colors text-left"
                            >
                                <div className="flex items-center gap-3">
                                    <div className="w-8 h-8 rounded-lg bg-emerald-100 text-emerald-600 flex items-center justify-center">
                                        <FileText size={16} />
                                    </div>
                                    <span className="text-sm font-bold text-slate-800">Export Performance Reports</span>
                                </div>
                                <ArrowRight size={16} className="text-slate-400" />
                            </button>
                        </div>

                    </div>

                </div>

            </div>
        </MainLayout>
    );
}

export default Dashboard;