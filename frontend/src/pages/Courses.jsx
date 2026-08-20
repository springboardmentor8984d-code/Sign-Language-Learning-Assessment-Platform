import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import {
    BookOpen,
    Search,
    Clock,
    Award,
    Sparkles,
    CheckCircle2,
    ArrowRight,
    GraduationCap,
    Filter
} from "lucide-react";

function Courses() {
    const navigate = useNavigate();
    const [courses, setCourses] = useState([]);
    const [loading, setLoading] = useState(true);
    const [search, setSearch] = useState("");
    const [filterDifficulty, setFilterDifficulty] = useState("ALL");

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

    const handleEnroll = async (courseId, e) => {
        e.stopPropagation();
        try {
            const token = localStorage.getItem("token");
            const res = await fetch(`http://127.0.0.1:8000/courses/${courseId}/enroll`, {
                method: "POST",
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                fetchCourses();
                navigate(`/courses/${courseId}`);
            }
        } catch (err) {
            console.error("Enrollment failed:", err);
        }
    };

    const filtered = courses.filter(c => {
        const matchesSearch = c.title.toLowerCase().includes(search.toLowerCase()) ||
                              (c.description && c.description.toLowerCase().includes(search.toLowerCase()));
        const matchesDiff = filterDifficulty === "ALL" || c.difficulty === filterDifficulty;
        return matchesSearch && matchesDiff;
    });

    return (
        <MainLayout>
            <div className="space-y-8 max-w-7xl mx-auto pb-12 font-sans">
                {/* Banner */}
                <div className="bg-gradient-to-r from-slate-900 via-indigo-950 to-blue-900 rounded-3xl p-8 text-white shadow-xl relative overflow-hidden">
                    <div className="absolute top-0 right-0 w-96 h-96 bg-blue-500/10 rounded-full blur-3xl pointer-events-none" />
                    <div className="relative z-10 max-w-2xl">
                        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-blue-500/20 text-blue-300 text-xs font-bold uppercase tracking-wider mb-4 border border-blue-400/30">
                            <Sparkles className="w-3.5 h-3.5" /> Structured Sign Language Learning
                        </div>
                        <h1 className="text-3xl sm:text-4xl font-black tracking-tight leading-tight">
                            Explore Sign Language Courses
                        </h1>
                        <p className="text-slate-300 text-sm mt-3 leading-relaxed">
                            Master ASL with structured modules, real-time AI practice activities, formal assessments, and verifiable completion certificates.
                        </p>
                    </div>
                </div>

                {/* Filters & Search */}
                <div className="flex flex-col sm:flex-row gap-4 justify-between items-center bg-white p-4 rounded-2xl border border-slate-200 shadow-sm">
                    <div className="relative w-full sm:w-80">
                        <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                        <input
                            type="text"
                            placeholder="Search courses..."
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                            className="w-full pl-10 pr-4 py-2.5 bg-slate-50 border border-slate-200 rounded-xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-blue-600 focus:bg-white"
                        />
                    </div>

                    <div className="flex items-center gap-3 w-full sm:w-auto">
                        <Filter className="w-4 h-4 text-slate-500" />
                        <span className="text-xs font-bold text-slate-600 uppercase tracking-wider">Difficulty:</span>
                        <div className="flex gap-1.5">
                            {["ALL", "BEGINNER", "INTERMEDIATE", "ADVANCED"].map(level => (
                                <button
                                    key={level}
                                    onClick={() => setFilterDifficulty(level)}
                                    className={`px-3 py-1.5 rounded-lg text-xs font-bold transition-all ${
                                        filterDifficulty === level
                                            ? "bg-blue-600 text-white shadow-sm"
                                            : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                                    }`}
                                >
                                    {level}
                                </button>
                            ))}
                        </div>
                    </div>
                </div>

                {/* Course Grid */}
                {loading ? (
                    <div className="py-20 text-center text-slate-500 font-medium">Loading available courses...</div>
                ) : filtered.length === 0 ? (
                    <div className="py-16 text-center bg-white rounded-3xl border border-slate-200 p-8">
                        <BookOpen className="w-12 h-12 text-slate-300 mx-auto mb-3" />
                        <h3 className="text-lg font-bold text-slate-800">No courses match your filter</h3>
                        <p className="text-sm text-slate-500 mt-1">Try clearing search or difficulty filter.</p>
                    </div>
                ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                        {filtered.map(course => (
                            <div
                                key={course.course_id}
                                onClick={() => navigate(`/courses/${course.course_id}`)}
                                className="bg-white rounded-3xl border border-slate-200/90 shadow-sm hover:shadow-xl transition-all cursor-pointer flex flex-col justify-between overflow-hidden group hover:-translate-y-1"
                            >
                                <div>
                                    {/* Thumbnail Header */}
                                    <div className="h-44 bg-gradient-to-br from-indigo-900 to-slate-900 relative p-6 flex flex-col justify-between text-white overflow-hidden">
                                        <div className="flex justify-between items-start">
                                            <span className="px-3 py-1 bg-white/20 backdrop-blur-md rounded-full text-[11px] font-bold tracking-wider uppercase border border-white/20">
                                                {course.difficulty}
                                            </span>
                                            {course.has_assessment && (
                                                <span className="px-3 py-1 bg-amber-500/20 text-amber-300 backdrop-blur-md rounded-full text-[11px] font-bold border border-amber-400/30 flex items-center gap-1">
                                                    <Award className="w-3.5 h-3.5" /> Certification
                                                </span>
                                            )}
                                        </div>
                                        <div>
                                            <h3 className="text-xl font-bold text-white leading-tight group-hover:text-blue-300 transition-colors">
                                                {course.title}
                                            </h3>
                                        </div>
                                    </div>

                                    {/* Body Details */}
                                    <div className="p-6 space-y-4">
                                        <p className="text-slate-600 text-xs leading-relaxed line-clamp-3 font-normal">
                                            {course.description || "Comprehensive sign language curriculum designed for effective practice and AI assessment."}
                                        </p>

                                        <div className="grid grid-cols-2 gap-3 text-xs text-slate-600 pt-2 border-t border-slate-100">
                                            <div className="flex items-center gap-2">
                                                <BookOpen className="w-4 h-4 text-blue-600" />
                                                <span>{course.total_modules} Modules ({course.total_lessons} Lessons)</span>
                                            </div>
                                            <div className="flex items-center gap-2">
                                                <Clock className="w-4 h-4 text-emerald-600" />
                                                <span>{course.duration_hours} Hours Est.</span>
                                            </div>
                                        </div>
                                    </div>
                                </div>

                                {/* Action Footer */}
                                <div className="px-6 pb-6 pt-2">
                                    {course.is_enrolled ? (
                                        <div className="space-y-2">
                                            <div className="flex justify-between text-xs font-bold">
                                                <span className="text-blue-600 flex items-center gap-1">
                                                    <CheckCircle2 className="w-3.5 h-3.5" /> Enrolled
                                                </span>
                                                <span className="text-slate-500">{course.progress_percentage}%</span>
                                            </div>
                                            <div className="w-full bg-slate-100 rounded-full h-2 overflow-hidden">
                                                <div
                                                    className="bg-blue-600 h-2 rounded-full transition-all"
                                                    style={{ width: `${course.progress_percentage}%` }}
                                                />
                                            </div>
                                            <button
                                                onClick={(e) => { e.stopPropagation(); navigate(`/courses/${course.course_id}`); }}
                                                className="w-full mt-2 bg-slate-900 hover:bg-slate-800 text-white font-bold py-2.5 rounded-xl text-xs flex items-center justify-center gap-2 transition-all"
                                            >
                                                <span>Continue Course</span>
                                                <ArrowRight className="w-3.5 h-3.5" />
                                            </button>
                                        </div>
                                    ) : (
                                        <button
                                            onClick={(e) => handleEnroll(course.course_id, e)}
                                            className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-3 rounded-xl text-xs uppercase tracking-wider flex items-center justify-center gap-2 shadow-md shadow-blue-500/20 transition-all cursor-pointer"
                                        >
                                            <GraduationCap className="w-4 h-4" />
                                            <span>Enroll in Course</span>
                                        </button>
                                    )}
                                </div>
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </MainLayout>
    );
}

export default Courses;
