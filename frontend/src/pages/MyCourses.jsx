import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import {
    GraduationCap,
    BookOpen,
    Clock,
    Award,
    CheckCircle2,
    ArrowRight
} from "lucide-react";

function MyCourses() {
    const navigate = useNavigate();
    const [myCourses, setMyCourses] = useState([]);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetchMyCourses();
    }, []);

    const fetchMyCourses = async () => {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/courses/my-courses", {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setMyCourses(data);
            }
        } catch (err) {
            console.error("Failed to fetch my courses:", err);
        } finally {
            setLoading(false);
        }
    };

    return (
        <MainLayout>
            <div className="space-y-8 max-w-7xl mx-auto pb-12 font-sans">
                {/* Header */}
                <div>
                    <h1 className="text-3xl font-black text-slate-900 dark:text-white tracking-tight">My Enrolled Courses</h1>
                    <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">Track your progress and continue learning ASL.</p>
                </div>

                {loading ? (
                    <div className="py-20 text-center text-slate-500 font-medium">Loading your enrolled courses...</div>
                ) : myCourses.length === 0 ? (
                    <div className="py-16 text-center bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-8 space-y-4">
                        <GraduationCap className="w-12 h-12 text-slate-300 dark:text-slate-600 mx-auto" />
                        <h3 className="text-lg font-bold text-slate-800 dark:text-slate-200">You haven't enrolled in any courses yet</h3>
                        <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md mx-auto">
                            Browse our course catalog to find ASL learning modules with real-time AI recognition and certification.
                        </p>
                        <button
                            onClick={() => navigate("/courses")}
                            className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-xl shadow-md uppercase tracking-wider transition-all cursor-pointer inline-flex items-center gap-2"
                        >
                            <BookOpen className="w-4 h-4" /> Browse Courses
                        </button>
                    </div>
                ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                        {myCourses.map(course => (
                            <div
                                key={course.enrollment_id}
                                onClick={() => navigate(`/courses/${course.course_id}`)}
                                className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 shadow-sm hover:shadow-xl transition-all cursor-pointer flex flex-col justify-between overflow-hidden group hover:-translate-y-1"
                            >
                                <div className="p-6 space-y-4">
                                    <div className="flex justify-between items-start">
                                        <span className="px-3 py-1 bg-slate-100 dark:bg-slate-800 text-slate-700 dark:text-slate-300 rounded-full text-[11px] font-bold uppercase tracking-wider">
                                            {course.difficulty}
                                        </span>
                                        {course.status === "COMPLETED" && (
                                            <span className="px-3 py-1 bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border border-emerald-200 dark:border-emerald-800 rounded-full text-[11px] font-bold flex items-center gap-1">
                                                <CheckCircle2 className="w-3.5 h-3.5" /> Completed
                                            </span>
                                        )}
                                    </div>

                                    <h3 className="text-xl font-bold text-slate-900 dark:text-white group-hover:text-blue-600 dark:group-hover:text-blue-400 transition-colors">
                                        {course.title}
                                    </h3>

                                    <p className="text-xs text-slate-500 dark:text-slate-400 line-clamp-2">{course.description}</p>

                                    <div className="space-y-2 pt-2 border-t border-slate-100 dark:border-slate-800">
                                        <div className="flex justify-between text-xs font-bold">
                                            <span className="text-slate-600 dark:text-slate-300">Course Progress</span>
                                            <span className="text-blue-600 dark:text-blue-400">{course.progress_percentage}%</span>
                                        </div>
                                        <div className="w-full bg-slate-100 dark:bg-slate-800 rounded-full h-2 overflow-hidden">
                                            <div
                                                className="bg-blue-600 dark:bg-blue-500 h-2 rounded-full transition-all"
                                                style={{ width: `${course.progress_percentage}%` }}
                                            />
                                        </div>
                                        <div className="flex justify-between text-[11px] text-slate-400 dark:text-slate-500">
                                            <span>{course.completed_lessons} of {course.total_lessons} lessons done</span>
                                        </div>
                                    </div>
                                </div>

                                <div className="p-6 pt-0">
                                    <button
                                        onClick={(e) => { e.stopPropagation(); navigate(`/courses/${course.course_id}`); }}
                                        className="w-full bg-slate-900 dark:bg-blue-600 hover:bg-slate-800 text-white font-bold py-3 rounded-xl text-xs flex items-center justify-center gap-2 transition-all cursor-pointer"
                                    >
                                        <span>Continue Course</span>
                                        <ArrowRight className="w-4 h-4" />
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

export default MyCourses;
