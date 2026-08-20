import { useEffect, useState } from "react";
import MainLayout from "../layouts/MainLayout";
import {
    Users,
    BookOpen,
    Award,
    Activity,
    CheckCircle2,
    TrendingUp,
    BarChart3,
    RefreshCw,
    AlertCircle,
    GraduationCap,
    UserCheck,
    HeartHandshake,
    ShieldAlert
} from "lucide-react";

function AdminReports() {
    const [report, setReport] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");

    const fetchReport = async () => {
        setLoading(true);
        setError("");
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/admin/reports", {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                setReport(await res.json());
            } else {
                setError("Failed to load platform report.");
            }
        } catch {
            setError("Unable to connect to server.");
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => { fetchReport(); }, []);

    const StatCard = ({ icon: Icon, label, value, color = "blue", sub }) => {
        const getColorStyle = () => {
            if (color === "purple") return "bg-purple-50 dark:bg-purple-950/40 text-purple-600 dark:text-purple-400";
            if (color === "emerald") return "bg-emerald-50 dark:bg-emerald-950/40 text-emerald-600 dark:text-emerald-400";
            if (color === "red") return "bg-red-50 dark:bg-red-950/40 text-red-600 dark:text-red-400";
            if (color === "amber") return "bg-amber-50 dark:bg-amber-950/40 text-amber-600 dark:text-amber-400";
            if (color === "indigo") return "bg-indigo-50 dark:bg-indigo-950/40 text-indigo-600 dark:text-indigo-400";
            return "bg-blue-50 dark:bg-blue-950/40 text-blue-600 dark:text-blue-400";
        };

        return (
            <div className="bg-white dark:bg-slate-900 p-6 rounded-3xl border border-slate-200 dark:border-slate-800 shadow-sm space-y-3 transition-colors">
                <div className={`p-3 rounded-2xl w-fit ${getColorStyle()}`}>
                    <Icon className="w-5 h-5" />
                </div>
                <div>
                    <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">{label}</span>
                    <span className="text-3xl font-black text-slate-900 dark:text-white">{value ?? 0}</span>
                    {sub && <span className="text-xs text-slate-500 dark:text-slate-400 mt-0.5 block">{sub}</span>}
                </div>
            </div>
        );
    };

    if (loading) {
        return (
            <MainLayout>
                <div className="py-20 text-center text-slate-500">
                    <RefreshCw className="animate-spin w-8 h-8 mx-auto mb-3 text-blue-600" />
                    <p className="font-medium">Loading platform report...</p>
                </div>
            </MainLayout>
        );
    }

    if (error) {
        return (
            <MainLayout>
                <div className="p-6 max-w-2xl mx-auto">
                    <div className="bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 p-5 rounded-2xl flex items-center gap-3">
                        <AlertCircle className="w-5 h-5 flex-shrink-0" />
                        <span className="font-medium">{error}</span>
                        <button onClick={fetchReport} className="ml-auto font-bold underline text-sm cursor-pointer">Retry</button>
                    </div>
                </div>
            </MainLayout>
        );
    }

    return (
        <MainLayout>
            <div className="space-y-8 max-w-7xl mx-auto pb-12 font-sans">

                {/* Header */}
                <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
                    <div>
                        <h1 className="text-3xl font-black text-slate-900 dark:text-white tracking-tight">Platform Reports</h1>
                        <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">Comprehensive, real-time analytics across all platform activity.</p>
                    </div>
                    <button
                        onClick={fetchReport}
                        className="flex items-center gap-2 px-4 py-2.5 bg-slate-100 dark:bg-slate-800 hover:bg-slate-200 dark:hover:bg-slate-700 rounded-xl text-sm font-bold text-slate-700 dark:text-slate-200 transition-all cursor-pointer"
                    >
                        <RefreshCw className="w-4 h-4" />
                        Refresh
                    </button>
                </div>

                {/* ── USERS SECTION ── */}
                <div className="space-y-4">
                    <h2 className="text-lg font-bold text-slate-800 dark:text-slate-200 flex items-center gap-2">
                        <Users className="w-5 h-5 text-blue-600 dark:text-blue-400" /> User Overview
                    </h2>
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
                        <StatCard icon={GraduationCap} label="Total Learners" value={report?.users_by_role?.LEARNER} color="blue" />
                        <StatCard icon={UserCheck} label="Instructors" value={report?.users_by_role?.INSTRUCTOR} color="purple" />
                        <StatCard icon={HeartHandshake} label="Accessibility Trainers" value={report?.users_by_role?.ACCESSIBILITY_TRAINER} color="emerald" />
                        <StatCard icon={ShieldAlert} label="Administrators" value={report?.users_by_role?.ADMIN} color="red" />
                    </div>
                    <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-4 shadow-sm">
                        <p className="text-xs font-bold text-slate-400 uppercase tracking-wider mb-2">Total Platform Users</p>
                        <p className="text-4xl font-black text-slate-900 dark:text-white">{report?.total_users ?? 0}</p>
                    </div>
                </div>

                {/* ── COURSES & ENROLLMENTS SECTION ── */}
                <div className="space-y-4">
                    <h2 className="text-lg font-bold text-slate-800 dark:text-slate-200 flex items-center gap-2">
                        <BookOpen className="w-5 h-5 text-indigo-600 dark:text-indigo-400" /> Courses & Enrollments
                    </h2>
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
                        <StatCard icon={BookOpen} label="Total Courses" value={report?.total_courses} color="indigo" />
                        <StatCard icon={CheckCircle2} label="Published" value={report?.published_courses} color="emerald" />
                        <StatCard icon={BarChart3} label="Draft Courses" value={report?.draft_courses} color="amber" />
                        <StatCard icon={Users} label="Total Enrollments" value={report?.total_enrollments} color="blue" sub={`${report?.completed_enrollments ?? 0} completed`} />
                    </div>

                    {/* Top Enrolled Courses */}
                    {report?.top_enrolled_courses?.length > 0 && (
                        <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden">
                            <div className="p-5 border-b border-slate-100 dark:border-slate-800">
                                <h3 className="text-sm font-bold text-slate-900 dark:text-white">Top Enrolled Courses</h3>
                            </div>
                            <div className="divide-y divide-slate-100 dark:divide-slate-800">
                                {report.top_enrolled_courses.map((c, i) => (
                                    <div key={c.course_id} className="flex items-center justify-between px-6 py-3">
                                        <div className="flex items-center gap-3">
                                            <span className="w-6 h-6 flex items-center justify-center bg-blue-100 dark:bg-blue-950/60 text-blue-700 dark:text-blue-300 text-xs font-black rounded-full">{i + 1}</span>
                                            <span className="text-sm font-semibold text-slate-800 dark:text-slate-200">{c.title}</span>
                                        </div>
                                        <span className="text-xs font-bold bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 px-3 py-1 rounded-full">{c.enrollments} enrolled</span>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                </div>

                {/* ── PRACTICE SECTION ── */}
                <div className="space-y-4">
                    <h2 className="text-lg font-bold text-slate-800 dark:text-slate-200 flex items-center gap-2">
                        <Activity className="w-5 h-5 text-emerald-600 dark:text-emerald-400" /> Practice & Recognition
                    </h2>
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
                        <StatCard icon={Activity} label="Practice Sessions" value={report?.total_practice_sessions} color="emerald" />
                        <StatCard icon={BarChart3} label="Practice Attempts" value={report?.total_practice_attempts} color="blue" />
                        <StatCard icon={TrendingUp} label="Overall Accuracy" value={`${report?.overall_accuracy ?? 0}%`} color="indigo" />
                        <StatCard icon={CheckCircle2} label="Avg Confidence" value={`${report?.average_confidence ?? 0}%`} color="emerald" />
                    </div>

                    {/* Most Practiced vs Most Missed */}
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-5">
                        {report?.most_practiced_letters?.length > 0 && (
                            <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden">
                                <div className="p-5 border-b border-slate-100 dark:border-slate-800">
                                    <h3 className="text-sm font-bold text-slate-900 dark:text-white">Most Practiced Signs</h3>
                                </div>
                                <div className="p-4 flex flex-wrap gap-2">
                                    {report.most_practiced_letters.map(item => (
                                        <div key={item.letter} className="flex items-center gap-2 bg-blue-50 dark:bg-blue-950/40 px-3 py-2 rounded-xl border border-blue-200 dark:border-blue-800">
                                            <span className="text-lg font-black text-blue-800 dark:text-blue-300">{item.letter}</span>
                                            <span className="text-xs text-blue-600 dark:text-blue-400 font-bold">{item.count}x</span>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}

                        {report?.most_missed_letters?.length > 0 && (
                            <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm overflow-hidden">
                                <div className="p-5 border-b border-slate-100 dark:border-slate-800">
                                    <h3 className="text-sm font-bold text-slate-900 dark:text-white">Most Missed Signs</h3>
                                </div>
                                <div className="p-4 flex flex-wrap gap-2">
                                    {report.most_missed_letters.map(item => (
                                        <div key={item.letter} className="flex items-center gap-2 bg-red-50 dark:bg-red-950/40 px-3 py-2 rounded-xl border border-red-200 dark:border-red-800">
                                            <span className="text-lg font-black text-red-800 dark:text-red-300">{item.letter}</span>
                                            <span className="text-xs text-red-600 dark:text-red-400 font-bold">{item.count}x</span>
                                        </div>
                                    ))}
                                </div>
                            </div>
                        )}
                    </div>
                </div>

                {/* ── ASSESSMENTS & CERTIFICATIONS SECTION ── */}
                <div className="space-y-4">
                    <h2 className="text-lg font-bold text-slate-800 dark:text-slate-200 flex items-center gap-2">
                        <Award className="w-5 h-5 text-amber-600 dark:text-amber-400" /> Assessments & Certifications
                    </h2>
                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
                        <StatCard icon={BarChart3} label="Total Assessment Attempts" value={report?.total_assessment_attempts} color="blue" />
                        <StatCard icon={CheckCircle2} label="Passed Assessments" value={report?.passed_assessments} color="emerald" />
                        <StatCard icon={Award} label="Total Certificates Issued" value={report?.total_certificates} color="amber" />
                        <StatCard icon={TrendingUp} label="Pass Rate" value={report?.total_assessment_attempts > 0 ? `${Math.round((report.passed_assessments / report.total_assessment_attempts) * 100)}%` : "N/A"} color="indigo" />
                    </div>

                    {/* Certification Level Breakdown */}
                    {report?.certificates_by_level && (
                        <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 p-6 shadow-sm">
                            <h3 className="text-sm font-bold text-slate-900 dark:text-white mb-4">Certification Level Breakdown</h3>
                            <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
                                {Object.entries(report.certificates_by_level).map(([level, count]) => (
                                    <div key={level} className="text-center space-y-1">
                                        <p className="text-2xl font-black text-slate-900 dark:text-white">{count}</p>
                                        <p className="text-xs font-bold text-slate-500 dark:text-slate-400 uppercase tracking-wide">{level}</p>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                </div>

            </div>
        </MainLayout>
    );
}

export default AdminReports;
