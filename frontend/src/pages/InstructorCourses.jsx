import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import {
    Plus,
    FolderKanban,
    BookOpen,
    Edit,
    CheckCircle2,
    XCircle,
    Clock,
    Award,
    X,
    FileCheck,
    Settings,
    Save,
    Archive
} from "lucide-react";

function InstructorCourses() {
    const navigate = useNavigate();
    const [courses, setCourses] = useState([]);
    const [loading, setLoading] = useState(true);
    const [showModal, setShowModal] = useState(false);

    // Form state for creating course
    const [title, setTitle] = useState("");
    const [description, setDescription] = useState("");
    const [difficulty, setDifficulty] = useState("BEGINNER");
    const [durationHours, setDurationHours] = useState(4.0);
    const [passingScore, setPassingScore] = useState(70.0);
    const [isPublished, setIsPublished] = useState(true);

    // Certificate Template Modal state
    const [templateCourse, setTemplateCourse] = useState(null);
    const [templateLoading, setTemplateLoading] = useState(false);
    const [templateSaving, setTemplateSaving] = useState(false);
    const [templateMsg, setTemplateMsg] = useState("");
    const [templateForm, setTemplateForm] = useState({
        title: "Certificate of Completion",
        subtitle: "Sign Language Learning & Assessment Platform",
        statement_text: "This certificate is proudly presented to",
        cert_level: "BEGINNER",
        layout_style: "CLASSIC_ACADEMIC",
        trainer_name: "",
        trainer_title: "Lead ASL Instructor",
        admin_name: "",
        admin_title: "Platform Administrator",
        footer_text: "SignLearn AI — Sign Language Learning & Assessment Platform",
        is_active: true
    });

    // Assessment Management Modal state
    const [assessmentCourse, setAssessmentCourse] = useState(null);
    const [assessmentData, setAssessmentData] = useState(null);
    const [assessmentLoading, setAssessmentLoading] = useState(false);
    const [assessmentSaving, setAssessmentSaving] = useState(false);
    const [assessmentMsg, setAssessmentMsg] = useState("");
    const [assessmentError, setAssessmentError] = useState("");
    const [newQuestionSign, setNewQuestionSign] = useState("");

    useEffect(() => {
        fetchCourses();
    }, []);

    const fetchCourses = async () => {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/courses", {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setCourses(data);
            }
        } catch (err) {
            console.error("Failed to fetch courses:", err);
        } finally {
            setLoading(false);
        }
    };

    const handleCreateCourse = async (e) => {
        e.preventDefault();
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/courses", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({
                    title,
                    description,
                    difficulty,
                    duration_hours: parseFloat(durationHours),
                    passing_score: parseFloat(passingScore),
                    is_published: isPublished
                })
            });

            if (res.ok) {
                setShowModal(false);
                setTitle("");
                setDescription("");
                fetchCourses();
            }
        } catch (err) {
            console.error("Failed to create course:", err);
        }
    };

    // ─── Certificate Template Management ──────────────────────────────
    const openCertificateTemplateModal = async (course) => {
        setTemplateCourse(course);
        setTemplateMsg("");
        setTemplateLoading(true);
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/certificates/templates/course/${course.course_id}`, {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setTemplateForm({
                    title: data.title || "Certificate of Completion",
                    subtitle: data.subtitle || "Sign Language Learning & Assessment Platform",
                    statement_text: data.statement_text || "This certificate is proudly presented to",
                    cert_level: data.cert_level || course.difficulty || "BEGINNER",
                    layout_style: data.layout_style || "CLASSIC_ACADEMIC",
                    trainer_name: data.trainer_name || "",
                    trainer_title: data.trainer_title || "Lead ASL Instructor",
                    admin_name: data.admin_name || "",
                    admin_title: data.admin_title || "Platform Administrator",
                    footer_text: data.footer_text || "SignLearn AI — Sign Language Learning & Assessment Platform",
                    is_active: data.is_active !== undefined ? data.is_active : true
                });
            }
        } catch (err) {
            console.error("Failed to load certificate template:", err);
        } finally {
            setTemplateLoading(false);
        }
    };

    const handleSaveCertificateTemplate = async (e) => {
        e.preventDefault();
        if (!templateCourse) return;
        setTemplateSaving(true);
        setTemplateMsg("");
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/certificates/templates", {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({
                    course_id: templateCourse.course_id,
                    ...templateForm
                })
            });
            if (res.ok) {
                setTemplateMsg("Certificate template configured successfully!");
                setTimeout(() => {
                    setTemplateCourse(null);
                    fetchCourses();
                }, 1200);
            } else {
                const err = await res.json();
                alert(err.detail || "Failed to save template.");
            }
        } catch (err) {
            console.error("Template save error:", err);
        } finally {
            setTemplateSaving(false);
        }
    };

    // ─── Assessment Management ─────────────────────────────────────────
    const openAssessmentModal = async (course) => {
        setAssessmentCourse(course);
        setAssessmentMsg("");
        setAssessmentError("");
        setAssessmentLoading(true);
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/instructor/courses/${course.course_id}/assessments`, {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                if (data.length > 0) {
                    setAssessmentData(data[0]);
                } else {
                    setAssessmentData({
                        assessment_id: null,
                        title: `${course.title} Final Assessment`,
                        total_questions: 10,
                        passing_score: course.passing_score || 70.0,
                        max_attempts: 3,
                        time_limit_minutes: 0,
                        questions: []
                    });
                }
            }
        } catch (err) {
            console.error("Failed to load assessments:", err);
        } finally {
            setAssessmentLoading(false);
        }
    };

    const handleSaveAssessment = async (e) => {
        e.preventDefault();
        if (!assessmentCourse || !assessmentData) return;
        setAssessmentSaving(true);
        setAssessmentMsg("");
        setAssessmentError("");

        const attemptsVal = parseInt(assessmentData.max_attempts, 10);
        if (isNaN(attemptsVal) || attemptsVal < 0) {
            setAssessmentError("Maximum attempts cannot be negative (use 0 for unlimited).");
            setAssessmentSaving(false);
            return;
        }

        try {
            const token = localStorage.getItem("token");
            let res;
            if (assessmentData.assessment_id) {
                res = await fetch(`http://127.0.0.1:8000/instructor/assessments/${assessmentData.assessment_id}`, {
                    method: "PUT",
                    headers: {
                        "Content-Type": "application/json",
                        "Authorization": `Bearer ${token}`
                    },
                    body: JSON.stringify({
                        title: assessmentData.title,
                        total_questions: parseInt(assessmentData.total_questions, 10) || 10,
                        passing_score: parseFloat(assessmentData.passing_score) || 70,
                        max_attempts: attemptsVal,
                        time_limit_minutes: parseInt(assessmentData.time_limit_minutes, 10) || 0
                    })
                });
            } else {
                res = await fetch(`http://127.0.0.1:8000/instructor/courses/${assessmentCourse.course_id}/assessments`, {
                    method: "POST",
                    headers: {
                        "Content-Type": "application/json",
                        "Authorization": `Bearer ${token}`
                    },
                    body: JSON.stringify({
                        title: assessmentData.title,
                        total_questions: parseInt(assessmentData.total_questions, 10) || 10,
                        passing_score: parseFloat(assessmentData.passing_score) || 70,
                        max_attempts: attemptsVal,
                        time_limit_minutes: parseInt(assessmentData.time_limit_minutes, 10) || 0
                    })
                });
            }

            if (res.ok) {
                setAssessmentMsg("Assessment configuration updated successfully!");
                setTimeout(() => {
                    openAssessmentModal(assessmentCourse);
                }, 1000);
            } else {
                const errData = await res.json();
                setAssessmentError(errData.detail || "Failed to save assessment.");
            }
        } catch (err) {
            setAssessmentError("Network error occurred.");
        } finally {
            setAssessmentSaving(false);
        }
    };

    const handleAddQuestion = async () => {
        if (!newQuestionSign || !assessmentData?.assessment_id) return;
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/instructor/assessments/${assessmentData.assessment_id}/questions`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({
                    sign_letter: newQuestionSign.trim().toUpperCase(),
                    order_index: (assessmentData.questions?.length || 0) + 1
                })
            });
            if (res.ok) {
                setNewQuestionSign("");
                openAssessmentModal(assessmentCourse);
            }
        } catch (err) {
            console.error("Add question error:", err);
        }
    };

    const handleDeleteQuestion = async (qId) => {
        if (!assessmentData?.assessment_id) return;
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/instructor/assessments/${assessmentData.assessment_id}/questions/${qId}`, {
                method: "DELETE",
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                openAssessmentModal(assessmentCourse);
            }
        } catch (err) {
            console.error("Delete question error:", err);
        }
    };

    return (
        <MainLayout>
            <div className="space-y-8 max-w-7xl mx-auto pb-12 font-sans">
                {/* Header */}
                <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
                    <div>
                        <h1 className="text-3xl font-black text-slate-900 dark:text-white tracking-tight">Course Management</h1>
                        <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">Create curriculum, configure course certificate templates, and manage assessments.</p>
                    </div>

                    <button
                        onClick={() => setShowModal(true)}
                        className="px-5 py-3 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-xl shadow-lg shadow-blue-600/20 flex items-center gap-2 uppercase tracking-wider transition-all cursor-pointer"
                    >
                        <Plus className="w-4 h-4" />
                        <span>Create New Course</span>
                    </button>
                </div>

                {/* Course Cards Grid */}
                {loading ? (
                    <div className="py-20 text-center text-slate-500 font-medium">Loading courses...</div>
                ) : courses.length === 0 ? (
                    <div className="py-16 text-center bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-8 space-y-4">
                        <FolderKanban className="w-12 h-12 text-slate-300 mx-auto" />
                        <h3 className="text-lg font-bold text-slate-800 dark:text-slate-200">No courses created yet</h3>
                        <p className="text-sm text-slate-500 max-w-md mx-auto">
                            Click 'Create New Course' to start building your sign language curriculum.
                        </p>
                    </div>
                ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                        {courses.map(course => (
                            <div
                                key={course.course_id}
                                className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-6 shadow-sm hover:shadow-xl transition-all flex flex-col justify-between space-y-5"
                            >
                                <div className="space-y-4">
                                    <div className="flex justify-between items-start">
                                        <span className="px-3 py-1 bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 rounded-full text-[11px] font-bold uppercase tracking-wider">
                                            {course.difficulty}
                                        </span>
                                        <span className={`px-3 py-1 rounded-full text-[10px] font-extrabold uppercase ${
                                            course.is_published ? "bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300" : "bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300"
                                        }`}>
                                            {course.is_published ? "PUBLISHED" : "DRAFT"}
                                        </span>
                                    </div>

                                    <h3 className="text-xl font-bold text-slate-900 dark:text-white leading-tight">
                                        {course.title}
                                    </h3>

                                    <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-2">{course.description}</p>

                                    <div className="grid grid-cols-2 gap-2 text-xs text-slate-600 dark:text-slate-400 pt-2 border-t border-slate-100 dark:border-slate-800">
                                        <div className="flex items-center gap-1.5">
                                            <BookOpen className="w-4 h-4 text-blue-600 dark:text-blue-400" />
                                            <span>{course.total_modules} Modules</span>
                                        </div>
                                        <div className="flex items-center gap-1.5">
                                            <Award className="w-4 h-4 text-amber-600 dark:text-amber-400" />
                                            <span>Passing: {course.passing_score}%</span>
                                        </div>
                                    </div>

                                    {/* Action Links for Certificate Template & Assessment */}
                                    <div className="grid grid-cols-2 gap-2 pt-2 border-t border-slate-100 dark:border-slate-800">
                                        <button
                                            onClick={() => openCertificateTemplateModal(course)}
                                            className="px-3 py-2 bg-indigo-50 dark:bg-indigo-950/40 hover:bg-indigo-100 text-indigo-700 dark:text-indigo-300 border border-indigo-200 dark:border-indigo-800 rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 transition-all cursor-pointer"
                                        >
                                            <Award className="w-3.5 h-3.5" />
                                            <span>Certificate</span>
                                        </button>

                                        <button
                                            onClick={() => openAssessmentModal(course)}
                                            className="px-3 py-2 bg-amber-50 dark:bg-amber-950/40 hover:bg-amber-100 text-amber-800 dark:text-amber-300 border border-amber-200 dark:border-amber-800 rounded-xl text-xs font-bold flex items-center justify-center gap-1.5 transition-all cursor-pointer"
                                        >
                                            <FileCheck className="w-3.5 h-3.5" />
                                            <span>Assessment</span>
                                        </button>
                                    </div>
                                </div>

                                <div className="pt-2 flex gap-3">
                                    <button
                                        onClick={() => navigate(`/instructor/courses/${course.course_id}/edit`)}
                                        className="w-full bg-slate-900 dark:bg-blue-600 hover:bg-slate-800 text-white font-bold py-2.5 rounded-xl text-xs flex items-center justify-center gap-2 transition-all cursor-pointer"
                                    >
                                        <Edit className="w-4 h-4" />
                                        <span>Edit Course Syllabus</span>
                                    </button>
                                </div>
                            </div>
                        ))}
                    </div>
                )}

                {/* ─── CERTIFICATE TEMPLATE CONFIGURATION MODAL ─────────── */}
                {templateCourse && (
                    <div className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
                        <div className="bg-white dark:bg-slate-900 rounded-3xl p-8 max-w-2xl w-full border border-slate-200 dark:border-slate-800 shadow-2xl space-y-6 max-h-[90vh] overflow-y-auto animate-fade-slide-down">
                            <div className="flex justify-between items-center border-b border-slate-100 dark:border-slate-800 pb-4">
                                <div>
                                    <span className="text-xs font-bold text-indigo-600 uppercase tracking-wider">Course Certificate Configuration</span>
                                    <h3 className="text-xl font-bold text-slate-900 dark:text-white mt-0.5">{templateCourse.title}</h3>
                                </div>
                                <button onClick={() => setTemplateCourse(null)} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 cursor-pointer">
                                    <X className="w-5 h-5" />
                                </button>
                            </div>

                            {templateMsg && (
                                <div className="p-3.5 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300 text-xs font-bold rounded-xl flex items-center gap-2">
                                    <CheckCircle2 className="w-4 h-4" />
                                    <span>{templateMsg}</span>
                                </div>
                            )}

                            {templateLoading ? (
                                <div className="py-12 text-center text-slate-500 font-medium">Loading certificate template...</div>
                            ) : (
                                <form onSubmit={handleSaveCertificateTemplate} className="space-y-4">
                                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                        <div>
                                            <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Certificate Title</label>
                                            <input
                                                type="text"
                                                required
                                                value={templateForm.title}
                                                onChange={(e) => setTemplateForm({ ...templateForm, title: e.target.value })}
                                                className="w-full p-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white"
                                            />
                                        </div>

                                        <div>
                                            <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Subtitle</label>
                                            <input
                                                type="text"
                                                value={templateForm.subtitle}
                                                onChange={(e) => setTemplateForm({ ...templateForm, subtitle: e.target.value })}
                                                className="w-full p-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white"
                                            />
                                        </div>
                                    </div>

                                    <div>
                                        <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Presentation Statement</label>
                                        <input
                                            type="text"
                                            value={templateForm.statement_text}
                                            onChange={(e) => setTemplateForm({ ...templateForm, statement_text: e.target.value })}
                                            className="w-full p-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white"
                                        />
                                    </div>

                                    <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                                        <div>
                                            <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Certification Level</label>
                                            <select
                                                value={templateForm.cert_level}
                                                onChange={(e) => setTemplateForm({ ...templateForm, cert_level: e.target.value })}
                                                className="w-full p-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-bold text-slate-900 dark:text-white"
                                            >
                                                <option value="BEGINNER">BEGINNER</option>
                                                <option value="INTERMEDIATE">INTERMEDIATE</option>
                                                <option value="ADVANCED">ADVANCED</option>
                                                <option value="PROFESSIONAL">PROFESSIONAL</option>
                                            </select>
                                        </div>

                                        <div>
                                            <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Layout Style</label>
                                            <select
                                                value={templateForm.layout_style}
                                                onChange={(e) => setTemplateForm({ ...templateForm, layout_style: e.target.value })}
                                                className="w-full p-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-bold text-slate-900 dark:text-white"
                                            >
                                                <option value="CLASSIC_ACADEMIC">Classic Academic</option>
                                                <option value="MODERN_DISTINCTION">Modern Distinction</option>
                                                <option value="ELEGANT_NAVY">Elegant Navy</option>
                                            </select>
                                        </div>
                                    </div>

                                    <div className="p-4 bg-slate-50 dark:bg-slate-800/80 rounded-2xl border border-slate-200 dark:border-slate-700 space-y-3">
                                        <span className="text-xs font-bold text-slate-500 uppercase tracking-wider block">Signatory Configuration</span>

                                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                                            <div>
                                                <label className="text-[11px] font-bold text-slate-600 dark:text-slate-400 block mb-1">Trainer Signatory Name (Optional override)</label>
                                                <input
                                                    type="text"
                                                    placeholder="Auto-loaded from instructor"
                                                    value={templateForm.trainer_name}
                                                    onChange={(e) => setTemplateForm({ ...templateForm, trainer_name: e.target.value })}
                                                    className="w-full p-2 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-xs font-medium text-slate-900 dark:text-white"
                                                />
                                            </div>

                                            <div>
                                                <label className="text-[11px] font-bold text-slate-600 dark:text-slate-400 block mb-1">Trainer Title</label>
                                                <input
                                                    type="text"
                                                    value={templateForm.trainer_title}
                                                    onChange={(e) => setTemplateForm({ ...templateForm, trainer_title: e.target.value })}
                                                    className="w-full p-2 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-xs font-medium text-slate-900 dark:text-white"
                                                />
                                            </div>
                                        </div>

                                        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                                            <div>
                                                <label className="text-[11px] font-bold text-slate-600 dark:text-slate-400 block mb-1">Admin Signatory Name (Optional override)</label>
                                                <input
                                                    type="text"
                                                    placeholder="Auto-loaded from admin user"
                                                    value={templateForm.admin_name}
                                                    onChange={(e) => setTemplateForm({ ...templateForm, admin_name: e.target.value })}
                                                    className="w-full p-2 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-xs font-medium text-slate-900 dark:text-white"
                                                />
                                            </div>

                                            <div>
                                                <label className="text-[11px] font-bold text-slate-600 dark:text-slate-400 block mb-1">Admin Title</label>
                                                <input
                                                    type="text"
                                                    value={templateForm.admin_title}
                                                    onChange={(e) => setTemplateForm({ ...templateForm, admin_title: e.target.value })}
                                                    className="w-full p-2 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-700 rounded-lg text-xs font-medium text-slate-900 dark:text-white"
                                                />
                                            </div>
                                        </div>
                                    </div>

                                    <div>
                                        <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Footer Text</label>
                                        <input
                                            type="text"
                                            value={templateForm.footer_text}
                                            onChange={(e) => setTemplateForm({ ...templateForm, footer_text: e.target.value })}
                                            className="w-full p-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white"
                                        />
                                    </div>

                                    <div className="flex justify-end gap-3 pt-2">
                                        <button
                                            type="button"
                                            onClick={() => setTemplateCourse(null)}
                                            className="px-5 py-2.5 border border-slate-200 dark:border-slate-700 rounded-xl text-xs font-bold text-slate-700 dark:text-slate-300 hover:bg-slate-50 transition-all cursor-pointer"
                                        >
                                            Cancel
                                        </button>
                                        <button
                                            type="submit"
                                            disabled={templateSaving}
                                            className="px-6 py-2.5 bg-indigo-600 hover:bg-indigo-700 text-white rounded-xl text-xs font-bold uppercase tracking-wider flex items-center gap-2 shadow transition-all cursor-pointer"
                                        >
                                            <Save className="w-4 h-4" />
                                            <span>{templateSaving ? "Saving..." : "Save Template"}</span>
                                        </button>
                                    </div>
                                </form>
                            )}
                        </div>
                    </div>
                )}

                {/* ─── ASSESSMENT MANAGEMENT MODAL ──────────────────────── */}
                {assessmentCourse && (
                    <div className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
                        <div className="bg-white dark:bg-slate-900 rounded-3xl p-8 max-w-2xl w-full border border-slate-200 dark:border-slate-800 shadow-2xl space-y-6 max-h-[90vh] overflow-y-auto animate-fade-slide-down">
                            <div className="flex justify-between items-center border-b border-slate-100 dark:border-slate-800 pb-4">
                                <div>
                                    <span className="text-xs font-bold text-amber-600 uppercase tracking-wider">Final Assessment Configuration</span>
                                    <h3 className="text-xl font-bold text-slate-900 dark:text-white mt-0.5">{assessmentCourse.title}</h3>
                                </div>
                                <button onClick={() => setAssessmentCourse(null)} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 cursor-pointer">
                                    <X className="w-5 h-5" />
                                </button>
                            </div>

                            {assessmentMsg && (
                                <div className="p-3.5 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300 text-xs font-bold rounded-xl flex items-center gap-2">
                                    <CheckCircle2 className="w-4 h-4" />
                                    <span>{assessmentMsg}</span>
                                </div>
                            )}

                            {assessmentError && (
                                <div className="p-3.5 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-xs font-bold rounded-xl">
                                    {assessmentError}
                                </div>
                            )}

                            {assessmentLoading ? (
                                <div className="py-12 text-center text-slate-500 font-medium">Loading assessment configuration...</div>
                            ) : assessmentData ? (
                                <div className="space-y-6">
                                    <form onSubmit={handleSaveAssessment} className="space-y-4">
                                        <div>
                                            <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Assessment Title</label>
                                            <input
                                                type="text"
                                                required
                                                value={assessmentData.title}
                                                onChange={(e) => setAssessmentData({ ...assessmentData, title: e.target.value })}
                                                className="w-full p-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white"
                                            />
                                        </div>

                                        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                                            <div>
                                                <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">
                                                    Allowed Attempts (0=Unlimited)
                                                </label>
                                                <input
                                                    type="number"
                                                    min="0"
                                                    max="50"
                                                    required
                                                    value={assessmentData.max_attempts}
                                                    onChange={(e) => setAssessmentData({ ...assessmentData, max_attempts: e.target.value })}
                                                    className="w-full p-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-black text-blue-600 dark:text-blue-400"
                                                />
                                                <span className="text-[10px] text-slate-400 mt-1 block">Increase/decrease attempts allowed</span>
                                            </div>

                                            <div>
                                                <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Passing Score (%)</label>
                                                <input
                                                    type="number"
                                                    min="1"
                                                    max="100"
                                                    required
                                                    value={assessmentData.passing_score}
                                                    onChange={(e) => setAssessmentData({ ...assessmentData, passing_score: e.target.value })}
                                                    className="w-full p-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-bold text-slate-900 dark:text-white"
                                                />
                                            </div>

                                            <div>
                                                <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Total Questions</label>
                                                <input
                                                    type="number"
                                                    min="1"
                                                    value={assessmentData.total_questions}
                                                    onChange={(e) => setAssessmentData({ ...assessmentData, total_questions: e.target.value })}
                                                    className="w-full p-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-bold text-slate-900 dark:text-white"
                                                />
                                            </div>
                                        </div>

                                        <div className="flex justify-end gap-2 pt-2">
                                            <button
                                                type="submit"
                                                disabled={assessmentSaving}
                                                className="px-6 py-2.5 bg-amber-600 hover:bg-amber-700 text-white font-bold text-xs rounded-xl shadow uppercase tracking-wider flex items-center gap-2 cursor-pointer"
                                            >
                                                <Save className="w-4 h-4" />
                                                <span>{assessmentSaving ? "Saving..." : "Save Configuration"}</span>
                                            </button>
                                        </div>
                                    </form>

                                    {/* Question Letters List */}
                                    {assessmentData.assessment_id && (
                                        <div className="pt-4 border-t border-slate-100 dark:border-slate-800 space-y-4">
                                            <div className="flex justify-between items-center">
                                                <h4 className="text-sm font-bold text-slate-900 dark:text-white">Sign Questions List</h4>
                                                <div className="flex gap-2">
                                                    <input
                                                        type="text"
                                                        placeholder="Sign (e.g. A)"
                                                        maxLength={2}
                                                        value={newQuestionSign}
                                                        onChange={(e) => setNewQuestionSign(e.target.value)}
                                                        className="w-24 p-1.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-lg text-xs font-bold text-center"
                                                    />
                                                    <button
                                                        type="button"
                                                        onClick={handleAddQuestion}
                                                        className="px-3 py-1.5 bg-blue-600 text-white rounded-lg text-xs font-bold flex items-center gap-1 cursor-pointer"
                                                    >
                                                        <Plus className="w-3.5 h-3.5" /> Add
                                                    </button>
                                                </div>
                                            </div>

                                            <div className="flex flex-wrap gap-2">
                                                {assessmentData.questions && assessmentData.questions.length > 0 ? (
                                                    assessmentData.questions.map((q, idx) => (
                                                        <div key={q.question_id} className="px-3 py-1.5 bg-slate-100 dark:bg-slate-800 text-slate-800 dark:text-slate-200 rounded-xl text-xs font-bold flex items-center gap-2 border border-slate-200 dark:border-slate-700">
                                                            <span>Q{idx + 1}: Sign '{q.sign_letter}'</span>
                                                            <button
                                                                onClick={() => handleDeleteQuestion(q.question_id)}
                                                                className="text-red-500 hover:text-red-700 cursor-pointer"
                                                            >
                                                                <X className="w-3.5 h-3.5" />
                                                            </button>
                                                        </div>
                                                    ))
                                                ) : (
                                                    <p className="text-xs text-slate-500 italic">No specific questions defined yet.</p>
                                                )}
                                            </div>
                                        </div>
                                    )}
                                </div>
                            ) : null}
                        </div>
                    </div>
                )}

                {/* Create Course Modal */}
                {showModal && (
                    <div className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
                        <div className="bg-white dark:bg-slate-900 rounded-3xl p-8 max-w-lg w-full border border-slate-200 dark:border-slate-800 shadow-2xl space-y-6 animate-fade-slide-down">
                            <div className="flex justify-between items-center border-b border-slate-100 dark:border-slate-800 pb-4">
                                <h3 className="text-xl font-bold text-slate-900 dark:text-white">Create New Course</h3>
                                <button onClick={() => setShowModal(false)} className="text-slate-400 hover:text-slate-600 dark:hover:text-slate-200">
                                    <X className="w-5 h-5" />
                                </button>
                            </div>

                            <form onSubmit={handleCreateCourse} className="space-y-4">
                                <div>
                                    <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Course Title</label>
                                    <input
                                        type="text"
                                        required
                                        placeholder="e.g. ASL Intermediate Course"
                                        value={title}
                                        onChange={(e) => setTitle(e.target.value)}
                                        className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-600"
                                    />
                                </div>

                                <div>
                                    <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Description</label>
                                    <textarea
                                        rows={3}
                                        placeholder="Describe the learning objectives and signs taught..."
                                        value={description}
                                        onChange={(e) => setDescription(e.target.value)}
                                        className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-600"
                                    />
                                </div>

                                <div className="grid grid-cols-2 gap-4">
                                    <div>
                                        <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Difficulty</label>
                                        <select
                                            value={difficulty}
                                            onChange={(e) => setDifficulty(e.target.value)}
                                            className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white"
                                        >
                                            <option value="BEGINNER">BEGINNER</option>
                                            <option value="INTERMEDIATE">INTERMEDIATE</option>
                                            <option value="ADVANCED">ADVANCED</option>
                                        </select>
                                    </div>

                                    <div>
                                        <label className="text-xs font-bold text-slate-700 dark:text-slate-300 block mb-1">Passing Score (%)</label>
                                        <input
                                            type="number"
                                            value={passingScore}
                                            onChange={(e) => setPassingScore(e.target.value)}
                                            className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white"
                                        />
                                    </div>
                                </div>

                                <div className="flex items-center gap-2 pt-2">
                                    <input
                                        type="checkbox"
                                        id="pub_inst"
                                        checked={isPublished}
                                        onChange={(e) => setIsPublished(e.target.checked)}
                                        className="w-4 h-4 text-blue-600 rounded"
                                    />
                                    <label htmlFor="pub_inst" className="text-xs font-bold text-slate-700 dark:text-slate-300">Publish course immediately to catalog</label>
                                </div>

                                <button
                                    type="submit"
                                    className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-3.5 rounded-xl text-xs uppercase tracking-wider shadow-lg transition-all cursor-pointer"
                                >
                                    Create Course
                                </button>
                            </form>
                        </div>
                    </div>
                )}
            </div>
        </MainLayout>
    );
}

export default InstructorCourses;
