import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import {
    BookOpen,
    Users,
    Award,
    FileCheck,
    Plus,
    FolderKanban,
    TrendingUp
} from "lucide-react";

function InstructorDashboard() {
    const navigate = useNavigate();
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetchDashboard();
    }, []);

    const fetchDashboard = async () => {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/instructor/dashboard", {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const result = await res.json();
                setData(result);
            }
        } catch (err) {
            console.error("Instructor dashboard error:", err);
        } finally {
            setLoading(false);
        }
    };

    if (loading) {
        return (
            <MainLayout>
                <div className="py-20 text-center text-slate-500 font-medium">Loading instructor workspace...</div>
            </MainLayout>
        );
    }

    return (
        <MainLayout>
            <div className="space-y-8 max-w-7xl mx-auto pb-12 font-sans">
                {/* Header */}
                <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
                    <div>
                        <h1 className="text-3xl font-black text-slate-900 tracking-tight">Instructor Dashboard</h1>
                        <p className="text-slate-500 text-sm mt-1">
                            Welcome back, <span className="font-bold text-slate-800">{data?.instructor_name}</span>. Manage curriculum and track learner performance.
                        </p>
                    </div>

                    <button
                        onClick={() => navigate("/instructor/courses")}
                        className="px-5 py-3 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-xl shadow-lg shadow-blue-600/20 flex items-center gap-2 uppercase tracking-wider transition-all cursor-pointer"
                    >
                        <Plus className="w-4 h-4" />
                        <span>Manage Courses</span>
                    </button>
                </div>

                {/* Metric Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
                    <div className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm space-y-3">
                        <div className="p-3 bg-blue-50 text-blue-600 rounded-2xl w-fit">
                            <BookOpen className="w-5 h-5" />
                        </div>
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Assigned Courses</span>
                            <span className="text-3xl font-black text-slate-900">{data?.total_courses || 0}</span>
                        </div>
                    </div>

                    <div className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm space-y-3">
                        <div className="p-3 bg-purple-50 text-purple-600 rounded-2xl w-fit">
                            <Users className="w-5 h-5" />
                        </div>
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Enrolled Learners</span>
                            <span className="text-3xl font-black text-slate-900">{data?.total_enrolled_learners || 0}</span>
                        </div>
                    </div>

                    <div className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm space-y-3">
                        <div className="p-3 bg-amber-50 text-amber-600 rounded-2xl w-fit">
                            <FileCheck className="w-5 h-5" />
                        </div>
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Assessment Exams</span>
                            <span className="text-3xl font-black text-slate-900">{data?.assessment_attempts || 0}</span>
                        </div>
                    </div>

                    <div className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm space-y-3">
                        <div className="p-3 bg-emerald-50 text-emerald-600 rounded-2xl w-fit">
                            <Award className="w-5 h-5" />
                        </div>
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Certificates Issued</span>
                            <span className="text-3xl font-black text-slate-900">{data?.certificates_issued || 0}</span>
                        </div>
                    </div>
                </div>

                {/* Course List Preview */}
                <div className="bg-white rounded-3xl border border-slate-200 p-8 shadow-sm space-y-6">
                    <div className="flex justify-between items-center">
                        <h3 className="text-lg font-bold text-slate-900">Active Curriculum</h3>
                        <button
                            onClick={() => navigate("/instructor/courses")}
                            className="text-xs font-bold text-blue-600 hover:text-blue-700"
                        >
                            View All Courses →
                        </button>
                    </div>

                    <div className="divide-y divide-slate-100">
                        {data?.courses?.map(c => (
                            <div key={c.course_id} className="py-4 flex items-center justify-between">
                                <div className="space-y-1">
                                    <h4 className="text-sm font-bold text-slate-900">{c.title}</h4>
                                    <span className="text-xs text-slate-500 font-medium">
                                        Difficulty: {c.difficulty} | Passing Threshold: {c.passing_score}%
                                    </span>
                                </div>

                                <div className="flex items-center gap-3">
                                    <span className={`px-3 py-1 rounded-full text-[10px] font-extrabold uppercase ${
                                        c.is_published ? "bg-emerald-50 text-emerald-700" : "bg-slate-100 text-slate-600"
                                    }`}>
                                        {c.is_published ? "PUBLISHED" : "DRAFT"}
                                    </span>
                                    <button
                                        onClick={() => navigate(`/instructor/courses/${c.course_id}/edit`)}
                                        className="px-4 py-2 bg-slate-100 hover:bg-slate-200 text-slate-800 text-xs font-bold rounded-xl transition-all"
                                    >
                                        Edit Content
                                    </button>
                                </div>
                            </div>
                        ))}
                    </div>
                </div>
            </div>
        </MainLayout>
    );
}

export default InstructorDashboard;
