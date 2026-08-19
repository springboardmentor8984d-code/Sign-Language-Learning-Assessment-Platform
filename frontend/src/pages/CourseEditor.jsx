import { useEffect, useState } from "react";
import { useParams, useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import {
    ArrowLeft,
    Plus,
    FolderKanban,
    BookOpen,
    CheckCircle2,
    X
} from "lucide-react";

function CourseEditor() {
    const { id } = useParams();
    const navigate = useNavigate();

    const [course, setCourse] = useState(null);
    const [loading, setLoading] = useState(true);

    const [showModuleModal, setShowModuleModal] = useState(false);
    const [moduleTitle, setModuleTitle] = useState("");
    const [moduleDesc, setModuleDesc] = useState("");

    const [showLessonModal, setShowLessonModal] = useState(false);
    const [targetModuleId, setTargetModuleId] = useState(null);
    const [lessonTitle, setLessonTitle] = useState("");
    const [lessonContent, setLessonContent] = useState("");
    const [lessonSign, setLessonSign] = useState("");

    useEffect(() => {
        fetchCourse();
    }, [id]);

    const fetchCourse = async () => {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/courses/${id}`, {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setCourse(data);
            }
        } catch (err) {
            console.error("Failed to fetch course:", err);
        } finally {
            setLoading(false);
        }
    };

    const handleAddModule = async (e) => {
        e.preventDefault();
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/instructor/courses/${id}/modules`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({
                    title: moduleTitle,
                    description: moduleDesc,
                    order_index: (course.modules?.length || 0) + 1
                })
            });

            if (res.ok) {
                setShowModuleModal(false);
                setModuleTitle("");
                setModuleDesc("");
                fetchCourse();
            }
        } catch (err) {
            console.error("Failed to add module:", err);
        }
    };

    const handleAddLesson = async (e) => {
        e.preventDefault();
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/instructor/modules/${targetModuleId}/lessons`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${token}`
                },
                body: JSON.stringify({
                    title: lessonTitle,
                    content: lessonContent,
                    sign_letter: lessonSign ? lessonSign.toUpperCase() : null,
                    order_index: 1
                })
            });

            if (res.ok) {
                setShowLessonModal(false);
                setLessonTitle("");
                setLessonContent("");
                setLessonSign("");
                fetchCourse();
            }
        } catch (err) {
            console.error("Failed to add lesson:", err);
        }
    };

    if (loading) {
        return (
            <MainLayout>
                <div className="py-20 text-center text-slate-500 font-medium">Loading course editor...</div>
            </MainLayout>
        );
    }

    return (
        <MainLayout>
            <div className="space-y-8 max-w-5xl mx-auto pb-12 font-sans">
                {/* Navigation Header */}
                <button
                    onClick={() => navigate("/instructor/courses")}
                    className="inline-flex items-center gap-2 text-xs font-bold text-slate-600 hover:text-slate-900 transition-colors"
                >
                    <ArrowLeft className="w-4 h-4" /> Back to Course Management
                </button>

                <div className="flex justify-between items-center bg-white p-6 rounded-3xl border border-slate-200 shadow-sm">
                    <div>
                        <span className="text-xs font-bold text-blue-600 uppercase tracking-wider">Course Syllabus Editor</span>
                        <h1 className="text-2xl font-bold text-slate-900 mt-1">{course?.title}</h1>
                    </div>

                    <button
                        onClick={() => setShowModuleModal(true)}
                        className="px-4 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-xl shadow-md flex items-center gap-2 uppercase tracking-wider transition-all cursor-pointer"
                    >
                        <Plus className="w-4 h-4" />
                        <span>Add Module</span>
                    </button>
                </div>

                {/* Modules & Lessons List */}
                <div className="space-y-6">
                    {course?.modules?.map(mod => (
                        <div key={mod.module_id} className="bg-white rounded-3xl border border-slate-200 p-6 shadow-sm space-y-4">
                            <div className="flex justify-between items-center border-b border-slate-100 pb-3">
                                <div>
                                    <h3 className="text-base font-bold text-slate-900">{mod.title}</h3>
                                    <p className="text-xs text-slate-500">{mod.description}</p>
                                </div>

                                <button
                                    onClick={() => { setTargetModuleId(mod.module_id); setShowLessonModal(true); }}
                                    className="px-3 py-1.5 bg-slate-100 hover:bg-slate-200 text-slate-800 font-bold text-xs rounded-lg transition-all flex items-center gap-1"
                                >
                                    <Plus className="w-3.5 h-3.5" /> Add Lesson
                                </button>
                            </div>

                            <div className="divide-y divide-slate-100">
                                {mod.lessons?.map(les => (
                                    <div key={les.lesson_id} className="py-3 flex justify-between items-center text-xs">
                                        <div className="space-y-0.5">
                                            <span className="font-bold text-slate-900">{les.title}</span>
                                            <p className="text-slate-500 line-clamp-1">{les.content}</p>
                                        </div>

                                        {les.sign_letter && (
                                            <span className="px-2.5 py-1 bg-blue-50 text-blue-700 rounded text-[10px] font-mono font-bold">
                                                ASL Sign: {les.sign_letter}
                                            </span>
                                        )}
                                    </div>
                                ))}
                            </div>
                        </div>
                    ))}
                </div>

                {/* Add Module Modal */}
                {showModuleModal && (
                    <div className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
                        <div className="bg-white rounded-3xl p-6 max-w-md w-full border border-slate-200 shadow-2xl space-y-4">
                            <div className="flex justify-between items-center border-b border-slate-100 pb-3">
                                <h3 className="text-lg font-bold text-slate-900">Add Module</h3>
                                <button onClick={() => setShowModuleModal(false)}><X className="w-5 h-5 text-slate-400" /></button>
                            </div>

                            <form onSubmit={handleAddModule} className="space-y-3">
                                <input
                                    type="text"
                                    required
                                    placeholder="Module Title (e.g. Module 5: Phrases)"
                                    value={moduleTitle}
                                    onChange={(e) => setModuleTitle(e.target.value)}
                                    className="w-full p-3 bg-slate-50 border rounded-xl text-sm font-medium"
                                />
                                <textarea
                                    rows={2}
                                    placeholder="Description..."
                                    value={moduleDesc}
                                    onChange={(e) => setModuleDesc(e.target.value)}
                                    className="w-full p-3 bg-slate-50 border rounded-xl text-sm font-medium"
                                />
                                <button type="submit" className="w-full bg-blue-600 text-white font-bold py-3 rounded-xl text-xs uppercase">Save Module</button>
                            </form>
                        </div>
                    </div>
                )}

                {/* Add Lesson Modal */}
                {showLessonModal && (
                    <div className="fixed inset-0 bg-slate-950/70 backdrop-blur-sm z-50 flex items-center justify-center p-4">
                        <div className="bg-white rounded-3xl p-6 max-w-md w-full border border-slate-200 shadow-2xl space-y-4">
                            <div className="flex justify-between items-center border-b border-slate-100 pb-3">
                                <h3 className="text-lg font-bold text-slate-900">Add Lesson</h3>
                                <button onClick={() => setShowLessonModal(false)}><X className="w-5 h-5 text-slate-400" /></button>
                            </div>

                            <form onSubmit={handleAddLesson} className="space-y-3">
                                <input
                                    type="text"
                                    required
                                    placeholder="Lesson Title"
                                    value={lessonTitle}
                                    onChange={(e) => setLessonTitle(e.target.value)}
                                    className="w-full p-3 bg-slate-50 border rounded-xl text-sm font-medium"
                                />
                                <textarea
                                    rows={3}
                                    placeholder="Lesson Content & Instructions..."
                                    value={lessonContent}
                                    onChange={(e) => setLessonContent(e.target.value)}
                                    className="w-full p-3 bg-slate-50 border rounded-xl text-sm font-medium"
                                />
                                <input
                                    type="text"
                                    placeholder="Associated Sign Letter (e.g. A)"
                                    maxLength={2}
                                    value={lessonSign}
                                    onChange={(e) => setLessonSign(e.target.value)}
                                    className="w-full p-3 bg-slate-50 border rounded-xl text-sm font-medium"
                                />
                                <button type="submit" className="w-full bg-blue-600 text-white font-bold py-3 rounded-xl text-xs uppercase">Save Lesson</button>
                            </form>
                        </div>
                    </div>
                )}
            </div>
        </MainLayout>
    );
}

export default CourseEditor;
