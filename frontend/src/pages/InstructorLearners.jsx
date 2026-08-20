import { useEffect, useState } from "react";
import MainLayout from "../layouts/MainLayout";
import {
    Users,
    Award,
    CheckCircle2,
    Search,
    GraduationCap
} from "lucide-react";

function InstructorLearners() {
    const [learners, setLearners] = useState([]);
    const [loading, setLoading] = useState(true);
    const [search, setSearch] = useState("");

    useEffect(() => {
        fetchLearners();
    }, []);

    const fetchLearners = async () => {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/instructor/learners", {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setLearners(data);
            }
        } catch (err) {
            console.error("Failed to fetch instructor learners:", err);
        } finally {
            setLoading(false);
        }
    };

    const filtered = learners.filter(l =>
        l.learner_name.toLowerCase().includes(search.toLowerCase()) ||
        l.learner_email.toLowerCase().includes(search.toLowerCase()) ||
        l.course_title.toLowerCase().includes(search.toLowerCase())
    );

    return (
        <MainLayout>
            <div className="space-y-8 max-w-7xl mx-auto pb-12 font-sans">
                {/* Header */}
                <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
                    <div>
                        <h1 className="text-3xl font-black text-slate-900 tracking-tight">Enrolled Learners</h1>
                        <p className="text-slate-500 text-sm mt-1">Track learner progress and formal assessment scores across your courses.</p>
                    </div>

                    <div className="relative w-full sm:w-72">
                        <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                        <input
                            type="text"
                            placeholder="Filter by name or course..."
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                            className="w-full pl-10 pr-4 py-2.5 bg-white border border-slate-200 rounded-xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-blue-600"
                        />
                    </div>
                </div>

                {/* Table */}
                {loading ? (
                    <div className="py-20 text-center text-slate-500 font-medium">Loading learners...</div>
                ) : filtered.length === 0 ? (
                    <div className="py-16 text-center bg-white rounded-3xl border border-slate-200 p-8 space-y-4">
                        <Users className="w-12 h-12 text-slate-300 mx-auto" />
                        <h3 className="text-lg font-bold text-slate-800">No learners found</h3>
                    </div>
                ) : (
                    <div className="bg-white rounded-3xl border border-slate-200 overflow-hidden shadow-sm">
                        <div className="overflow-x-auto">
                            <table className="w-full text-left text-xs font-medium text-slate-600">
                                <thead className="bg-slate-50 border-b border-slate-200 text-slate-400 font-bold uppercase tracking-wider text-[10px]">
                                    <tr>
                                        <th className="py-4 px-6">Learner</th>
                                        <th className="py-4 px-6">Course Enrolled</th>
                                        <th className="py-4 px-6">Status</th>
                                        <th className="py-4 px-6">Exams Attempted</th>
                                        <th className="py-4 px-6">Best Score</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-slate-100">
                                    {filtered.map(item => (
                                        <tr key={item.enrollment_id} className="hover:bg-slate-50/50 transition-colors">
                                            <td className="py-4 px-6">
                                                <div className="font-bold text-slate-900">{item.learner_name}</div>
                                                <div className="text-[11px] text-slate-400">{item.learner_email}</div>
                                            </td>
                                            <td className="py-4 px-6 font-bold text-slate-800">
                                                {item.course_title}
                                            </td>
                                            <td className="py-4 px-6">
                                                <span className={`px-2.5 py-1 rounded-full text-[10px] font-extrabold uppercase ${
                                                    item.status === "COMPLETED"
                                                        ? "bg-emerald-50 text-emerald-700"
                                                        : "bg-blue-50 text-blue-700"
                                                }`}>
                                                    {item.status}
                                                </span>
                                            </td>
                                            <td className="py-4 px-6 font-bold text-slate-700">
                                                {item.assessment_attempts}
                                            </td>
                                            <td className="py-4 px-6 font-black text-slate-900">
                                                {item.best_assessment_score !== null ? (
                                                    <span className="text-emerald-600 font-extrabold">{item.best_assessment_score}%</span>
                                                ) : (
                                                    <span className="text-slate-300">Not taken</span>
                                                )}
                                            </td>
                                        </tr>
                                    ))}
                                </tbody>
                            </table>
                        </div>
                    </div>
                )}
            </div>
        </MainLayout>
    );
}

export default InstructorLearners;
