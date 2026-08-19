import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import { downloadCertificatePdf } from "../services/certificateService";
import {
    BookOpen,
    CheckCircle2,
    Play,
    Award,
    Clock,
    ArrowLeft,
    Hand,
    FileCheck,
    ChevronRight,
    Lock,
    Download,
    ShieldCheck,
    Sparkles
} from "lucide-react";

function CourseDetail() {
    const { id } = useParams();
    const navigate = useNavigate();

    const [course, setCourse] = useState(null);
    const [loading, setLoading] = useState(true);
    const [activeLesson, setActiveLesson] = useState(null);
    const [completing, setCompleting] = useState(false);

    useEffect(() => {
        fetchCourseDetail();
    }, [id]);

    const fetchCourseDetail = async () => {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/courses/${id}`, {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setCourse(data);
                // Set first lesson active if available and not already set
                if (!activeLesson && data.modules && data.modules.length > 0 && data.modules[0].lessons.length > 0) {
                    setActiveLesson(data.modules[0].lessons[0]);
                } else if (activeLesson) {
                    // Refresh activeLesson status
                    for (const m of data.modules || []) {
                        const found = m.lessons.find(l => l.lesson_id === activeLesson.lesson_id);
                        if (found) {
                            setActiveLesson(found);
                            break;
                        }
                    }
                }
            }
        } catch (err) {
            console.error("Failed to fetch course details:", err);
        } finally {
            setLoading(false);
        }
    };

    const handleEnroll = async () => {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/courses/${id}/enroll`, {
                method: "POST",
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                fetchCourseDetail();
            }
        } catch (err) {
            console.error("Enrollment failed:", err);
        }
    };

    const handleCompleteLesson = async (lessonId) => {
        setCompleting(true);
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/courses/lessons/${lessonId}/complete`, {
                method: "POST",
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                await fetchCourseDetail();
            }
        } catch (err) {
            console.error("Failed to complete lesson:", err);
        } finally {
            setCompleting(false);
        }
    };

    const [certLoading, setCertLoading] = useState(false);

    const handleDownloadCertificate = async (certCode) => {
        if (certCode) {
            setCertLoading(true);
            try {
                await downloadCertificatePdf(certCode);
            } finally {
                setCertLoading(false);
            }
            return;
        }

        // If eligible but record not yet created, generate on-demand
        setCertLoading(true);
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/certificates/generate/course/${id}`, {
                method: "POST",
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                await fetchCourseDetail();
                if (data.cert_code) {
                    await downloadCertificatePdf(data.cert_code);
                }
            } else {
                const errData = await res.json();
                alert(errData.detail || "Certificate not yet available.");
            }
        } catch (err) {
            console.error("Failed to generate certificate:", err);
        } finally {
            setCertLoading(false);
        }
    };

    if (loading) {
        return (
            <MainLayout>
                <div className="py-20 text-center text-slate-500 font-medium">Loading course contents...</div>
            </MainLayout>
        );
    }

    if (!course) {
        return (
            <MainLayout>
                <div className="py-20 text-center text-slate-500 font-medium">Course not found.</div>
            </MainLayout>
        );
    }

    return (
        <MainLayout>
            <div className="space-y-8 max-w-7xl mx-auto pb-12 font-sans">
                {/* Top Navigation */}
                <button
                    onClick={() => navigate("/courses")}
                    className="inline-flex items-center gap-2 text-xs font-bold text-slate-600 dark:text-slate-400 hover:text-slate-900 dark:hover:text-white transition-colors cursor-pointer"
                >
                    <ArrowLeft className="w-4 h-4" /> Back to Courses
                </button>

                {/* Course Header Banner */}
                <div className="bg-gradient-to-r from-slate-950 via-indigo-950 to-slate-900 rounded-3xl p-8 text-white shadow-xl relative overflow-hidden">
                    <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-6 relative z-10">
                        <div className="space-y-3 max-w-3xl">
                            <div className="flex items-center gap-2">
                                <span className="px-3 py-1 bg-blue-500/20 text-blue-300 rounded-full text-xs font-bold uppercase tracking-wider border border-blue-400/30">
                                    {course.difficulty}
                                </span>
                                {course.is_enrolled && (
                                    <span className="px-3 py-1 bg-emerald-500/20 text-emerald-300 rounded-full text-xs font-bold uppercase tracking-wider border border-emerald-400/30 flex items-center gap-1">
                                        <CheckCircle2 className="w-3.5 h-3.5" /> Enrolled
                                    </span>
                                )}
                            </div>
                            <h1 className="text-3xl sm:text-4xl font-black tracking-tight">{course.title}</h1>
                            <p className="text-slate-300 text-sm leading-relaxed">{course.description}</p>

                            <div className="flex flex-wrap items-center gap-6 text-xs text-slate-300 pt-2">
                                <div className="flex items-center gap-2">
                                    <BookOpen className="w-4 h-4 text-blue-400" />
                                    <span>{course.total_lessons} Lessons Total</span>
                                </div>
                                <div className="flex items-center gap-2">
                                    <Clock className="w-4 h-4 text-emerald-400" />
                                    <span>{course.duration_hours} Hours Est. Duration</span>
                                </div>
                                <div className="flex items-center gap-2">
                                    <Award className="w-4 h-4 text-amber-400" />
                                    <span>Passing Score: {course.passing_score}%</span>
                                </div>
                            </div>
                        </div>

                        {/* Enroll / Assessment / Certificate Box */}
                        <div className="bg-white/10 backdrop-blur-md p-6 rounded-2xl border border-white/15 w-full md:w-auto min-w-[260px] text-center space-y-4">
                            {course.is_enrolled ? (
                                <>
                                    <div>
                                        <span className="text-xs font-bold text-slate-300 block mb-1">Course Progress</span>
                                        <span className="text-3xl font-black text-white">{course.progress_percentage}%</span>
                                        <span className="text-[11px] text-slate-300 block mt-0.5">
                                            {course.completed_lessons} of {course.total_lessons} lessons completed
                                        </span>
                                    </div>
                                    <div className="w-full bg-slate-800 rounded-full h-2 overflow-hidden">
                                        <div
                                            className="bg-emerald-400 h-2 rounded-full transition-all"
                                            style={{ width: `${course.progress_percentage}%` }}
                                        />
                                    </div>

                                    {/* Final Assessment Action */}
                                    {course.assessment && (
                                        <button
                                            onClick={() => navigate(`/assessments/${course.assessment.assessment_id}/exam`)}
                                            className="w-full bg-amber-500 hover:bg-amber-600 text-slate-950 font-black py-3 px-4 rounded-xl text-xs uppercase tracking-wider flex items-center justify-center gap-2 shadow-lg transition-all cursor-pointer"
                                        >
                                            <FileCheck className="w-4 h-4" />
                                            <span>Take Final Assessment</span>
                                        </button>
                                    )}

                                    {/* Download Certificate or Eligibility / Locked State */}
                                    {course.certificate ? (
                                        <button
                                            onClick={() => handleDownloadCertificate(course.certificate.cert_code)}
                                            className="w-full bg-emerald-500 hover:bg-emerald-600 text-white font-black py-3 px-4 rounded-xl text-xs uppercase tracking-wider flex items-center justify-center gap-2 shadow-lg transition-all cursor-pointer"
                                        >
                                            <Download className="w-4 h-4" />
                                            <span>Download Certificate</span>
                                        </button>
                                    ) : course.is_eligible_for_certificate ? (
                                        <button
                                            onClick={() => handleDownloadCertificate(null)}
                                            disabled={certLoading}
                                            className="w-full bg-emerald-500 hover:bg-emerald-600 text-white font-black py-3 px-4 rounded-xl text-xs uppercase tracking-wider flex items-center justify-center gap-2 shadow-lg transition-all cursor-pointer"
                                        >
                                            <Download className="w-4 h-4" />
                                            <span>{certLoading ? "Generating PDF..." : "Claim & Download Certificate"}</span>
                                        </button>
                                    ) : (
                                        <div className="bg-slate-900/60 border border-slate-700/60 p-3 rounded-xl space-y-1 text-left">
                                            <div className="flex items-center gap-1.5 text-amber-400 font-bold text-xs uppercase tracking-wider">
                                                <Lock className="w-3.5 h-3.5" />
                                                <span>Certificate Locked</span>
                                            </div>
                                            <p className="text-[11px] text-slate-300 leading-tight">
                                                Complete the course and pass the final assessment to receive your certificate.
                                            </p>
                                        </div>
                                    )}
                                </>
                            ) : (
                                <button
                                    onClick={handleEnroll}
                                    className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-3.5 px-6 rounded-xl text-xs uppercase tracking-wider shadow-lg shadow-blue-600/30 transition-all cursor-pointer"
                                >
                                    Enroll in Course Now
                                </button>
                            )}
                        </div>
                    </div>
                </div>

                {/* Modules & Lesson Viewer Layout */}
                <div className="grid grid-cols-1 lg:grid-cols-12 gap-8">
                    {/* Left: Module Syllabus */}
                    <div className="lg:col-span-5 space-y-4">
                        <h3 className="text-lg font-bold text-slate-900 dark:text-white">Course Syllabus</h3>

                        <div className="space-y-4">
                            {!course.modules || course.modules.length === 0 ? (
                                <div className="p-8 text-center text-slate-500 dark:text-slate-400 bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 text-sm font-medium">
                                    No modules available for this course yet.
                                </div>
                            ) : (
                                course.modules.map((mod) => (
                                    <div key={mod.module_id} className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 overflow-hidden shadow-sm transition-colors">
                                        <div className="p-4 bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800">
                                            <h4 className="text-sm font-bold text-slate-900 dark:text-white">{mod.title}</h4>
                                            {mod.description && <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{mod.description}</p>}
                                        </div>

                                        <div className="divide-y divide-slate-100 dark:divide-slate-800">
                                            {mod.lessons.map(les => {
                                                const isActive = activeLesson?.lesson_id === les.lesson_id;
                                                return (
                                                    <div
                                                        key={les.lesson_id}
                                                        onClick={() => setActiveLesson(les)}
                                                        className={`p-3.5 flex items-center justify-between cursor-pointer transition-colors ${
                                                            isActive
                                                                ? "bg-blue-50/80 dark:bg-blue-950/40 border-l-4 border-blue-600"
                                                                : "hover:bg-slate-50 dark:hover:bg-slate-800/40"
                                                        }`}
                                                    >
                                                        <div className="flex items-center gap-3">
                                                            {les.is_completed ? (
                                                                <CheckCircle2 className="w-4 h-4 text-emerald-600 dark:text-emerald-400 flex-shrink-0" />
                                                            ) : (
                                                                <div className="w-4 h-4 rounded-full border-2 border-slate-300 dark:border-slate-600 flex-shrink-0" />
                                                            )}
                                                            <span className={`text-xs font-bold ${isActive ? "text-blue-900 dark:text-blue-300" : "text-slate-700 dark:text-slate-300"}`}>
                                                                {les.title}
                                                            </span>
                                                        </div>
                                                        {les.sign_letter && (
                                                            <span className="px-2 py-0.5 bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300 rounded text-[10px] font-mono font-bold">
                                                                ASL: {les.sign_letter}
                                                            </span>
                                                        )}
                                                    </div>
                                                );
                                            })}
                                        </div>
                                    </div>
                                ))
                            )}
                        </div>
                    </div>

                    {/* Right: Active Lesson Workspace */}
                    <div className="lg:col-span-7 space-y-6">
                        {activeLesson ? (
                            <div className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-8 shadow-sm space-y-6 sticky top-6 transition-colors">
                                <div className="flex justify-between items-start border-b border-slate-100 dark:border-slate-800 pb-4">
                                    <div>
                                        <span className="text-xs font-bold text-blue-600 dark:text-blue-400 uppercase tracking-wider">Lesson Detail</span>
                                        <h2 className="text-2xl font-bold text-slate-900 dark:text-white mt-1">{activeLesson.title}</h2>
                                    </div>

                                    {course.is_enrolled && (
                                        <button
                                            onClick={() => handleCompleteLesson(activeLesson.lesson_id)}
                                            disabled={completing}
                                            className={`px-4 py-2 rounded-xl text-xs font-bold transition-all flex items-center gap-2 cursor-pointer ${
                                                activeLesson.is_completed
                                                    ? "bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800"
                                                    : "bg-blue-600 hover:bg-blue-700 text-white shadow-md shadow-blue-600/20"
                                            }`}
                                        >
                                            <CheckCircle2 className="w-4 h-4" />
                                            <span>{activeLesson.is_completed ? "Completed ✓" : completing ? "Updating..." : "Mark as Complete"}</span>
                                        </button>
                                    )}
                                </div>

                                {activeLesson.image_url && (
                                    <div className="flex justify-center p-4 bg-slate-50 dark:bg-slate-800/50 rounded-2xl border border-slate-100 dark:border-slate-800">
                                        <img
                                            src={activeLesson.image_url}
                                            alt={activeLesson.title}
                                            className="max-h-64 object-contain rounded-xl"
                                        />
                                    </div>
                                )}

                                <div className="text-slate-700 dark:text-slate-300 text-sm leading-relaxed whitespace-pre-wrap">
                                    <p>{activeLesson.content}</p>
                                </div>

                                {activeLesson.sign_letter && (
                                    <div className="bg-gradient-to-r from-blue-50 to-indigo-50 dark:from-blue-950/40 dark:to-indigo-950/40 border border-blue-200 dark:border-blue-800/60 p-6 rounded-2xl flex flex-col sm:flex-row items-center justify-between gap-4">
                                        <div>
                                            <h4 className="text-sm font-bold text-slate-900 dark:text-white">Practice Sign Letter '{activeLesson.sign_letter}'</h4>
                                            <p className="text-xs text-slate-600 dark:text-slate-400 mt-0.5">Use our real-time AI webcam practice tool to refine this gesture.</p>
                                        </div>
                                        <button
                                            onClick={() => navigate(`/live-practice?alphabet=${activeLesson.sign_letter}`, { state: { alphabet: activeLesson.sign_letter } })}
                                            className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-xl shadow-md flex items-center gap-2 transition-all flex-shrink-0 cursor-pointer"
                                        >
                                            <Hand className="w-4 h-4" />
                                            <span>Start Practice</span>
                                        </button>
                                    </div>
                                )}
                            </div>
                        ) : (
                            <div className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-12 text-center text-slate-500">
                                Select a lesson from the syllabus to view its content.
                            </div>
                        )}
                    </div>

                </div>
            </div>
        </MainLayout>
    );
}

export default CourseDetail;
