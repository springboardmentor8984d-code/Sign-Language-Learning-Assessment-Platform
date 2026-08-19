import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import {
    FileCheck,
    Award,
    Clock,
    CheckCircle2,
    XCircle,
    Play,
    AlertCircle,
    Sparkles
} from "lucide-react";

function Assessments() {
    const navigate = useNavigate();
    const [assessments, setAssessments] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetchAssessments();
    }, []);

    const fetchAssessments = async () => {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/assessments", {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setAssessments(data);
            }
        } catch (err) {
            console.error("Failed to fetch assessments:", err);
        } finally {
            setLoading(false);
        }
    };

    return (
        <MainLayout>
            <div className="space-y-8 max-w-7xl mx-auto pb-12 font-sans">
                {/* Banner */}
                <div className="bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 rounded-3xl p-8 text-white shadow-xl relative overflow-hidden">
                    <div className="relative z-10 max-w-2xl">
                        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-amber-500/20 text-amber-300 text-xs font-bold uppercase tracking-wider mb-4 border border-amber-400/30">
                            <Award className="w-3.5 h-3.5" /> Formal Assessment Engine
                        </div>
                        <h1 className="text-3xl sm:text-4xl font-black tracking-tight">
                            Course Certification Assessments
                        </h1>
                        <p className="text-slate-300 text-sm mt-3 leading-relaxed">
                            Take formal webcam-based sign language exams. Demonstrate your ASL accuracy to pass required thresholds and earn official certificates.
                        </p>
                    </div>
                </div>

                {loading ? (
                    <div className="py-20 text-center text-slate-500 font-medium">Loading assessments...</div>
                ) : assessments.length === 0 ? (
                    <div className="py-16 text-center bg-white rounded-3xl border border-slate-200 p-8 space-y-4">
                        <FileCheck className="w-12 h-12 text-slate-300 mx-auto" />
                        <h3 className="text-lg font-bold text-slate-800">No assessments available</h3>
                        <p className="text-sm text-slate-500 max-w-md mx-auto">
                            Enroll in a course to unlock its formal certification assessment.
                        </p>
                        <button
                            onClick={() => navigate("/courses")}
                            className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-xl shadow-md uppercase tracking-wider transition-all cursor-pointer"
                        >
                            Browse Courses
                        </button>
                    </div>
                ) : (
                    <div className="space-y-6">
                        {assessments.map(item => (
                            <div
                                key={item.assessment_id}
                                className="bg-white rounded-3xl border border-slate-200 p-8 shadow-sm hover:shadow-md transition-all flex flex-col md:flex-row justify-between items-start md:items-center gap-6"
                            >
                                <div className="space-y-3 max-w-2xl">
                                    <div className="flex items-center gap-2">
                                        <span className="px-3 py-1 bg-slate-100 text-slate-700 rounded-full text-[11px] font-bold uppercase tracking-wider">
                                            Course: {item.course_title}
                                        </span>
                                        {item.has_passed && (
                                            <span className="px-3 py-1 bg-emerald-50 text-emerald-700 border border-emerald-200 rounded-full text-[11px] font-bold flex items-center gap-1">
                                                <CheckCircle2 className="w-3.5 h-3.5" /> Passed
                                            </span>
                                        )}
                                    </div>

                                    <h2 className="text-2xl font-bold text-slate-900">{item.title}</h2>

                                    <div className="flex flex-wrap gap-6 text-xs text-slate-600">
                                        <div className="flex items-center gap-2">
                                            <FileCheck className="w-4 h-4 text-blue-600" />
                                            <span>{item.total_questions} Sign Questions</span>
                                        </div>
                                        <div className="flex items-center gap-2">
                                            <Award className="w-4 h-4 text-amber-600" />
                                            <span>Passing Score: {item.passing_score}%</span>
                                        </div>
                                        <div className="flex items-center gap-2">
                                            <Clock className="w-4 h-4 text-emerald-600" />
                                            <span>Attempts: {item.attempts_used} / {item.max_attempts || "Unlimited"}</span>
                                        </div>
                                    </div>
                                </div>

                                <div className="w-full md:w-auto min-w-[200px] text-right space-y-3">
                                    {item.best_score > 0 && (
                                        <div className="text-xs text-slate-500 font-bold">
                                            Best Score: <span className="text-blue-600 text-base font-black">{item.best_score}%</span>
                                        </div>
                                    )}

                                    <button
                                        onClick={() => navigate(`/assessments/${item.assessment_id}/exam`)}
                                        className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-3.5 px-6 rounded-xl text-xs uppercase tracking-wider shadow-lg shadow-blue-600/20 transition-all cursor-pointer flex items-center justify-center gap-2"
                                    >
                                        <Play className="w-4 h-4" />
                                        <span>Start Assessment</span>
                                    </button>
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </MainLayout>
    );
}

export default Assessments;
