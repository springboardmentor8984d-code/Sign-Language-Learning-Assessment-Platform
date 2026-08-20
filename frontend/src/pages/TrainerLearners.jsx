import { useEffect, useState } from "react";
import MainLayout from "../layouts/MainLayout";
import {
    Users,
    Search,
    Award,
    AlertCircle,
    CheckCircle2,
    Activity,
    HeartHandshake
} from "lucide-react";

function TrainerLearners() {
    const [learners, setLearners] = useState([]);
    const [loading, setLoading] = useState(true);
    const [search, setSearch] = useState("");

    useEffect(() => {
        fetchLearners();
    }, []);

    const fetchLearners = async () => {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/trainer/learners", {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setLearners(data);
            }
        } catch (err) {
            console.error("Failed to fetch trainer learners:", err);
        } finally {
            setLoading(false);
        }
    };

    const filtered = learners.filter(l =>
        l.full_name.toLowerCase().includes(search.toLowerCase()) ||
        l.email.toLowerCase().includes(search.toLowerCase())
    );

    return (
        <MainLayout>
            <div className="space-y-8 max-w-7xl mx-auto pb-12 font-sans">
                {/* Header */}
                <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
                    <div>
                        <h1 className="text-3xl font-black text-slate-900 tracking-tight">Learner Support & Accessibility</h1>
                        <p className="text-slate-500 text-sm mt-1">Review individual practice analytics, accuracy, and weak sign alphabets.</p>
                    </div>

                    <div className="relative w-full sm:w-72">
                        <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                        <input
                            type="text"
                            placeholder="Filter by learner name or email..."
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                            className="w-full pl-10 pr-4 py-2.5 bg-white border border-slate-200 rounded-xl text-sm font-medium focus:outline-none focus:ring-2 focus:ring-emerald-600"
                        />
                    </div>
                </div>

                {/* Table */}
                {loading ? (
                    <div className="py-20 text-center text-slate-500 font-medium">Loading learner diagnostics...</div>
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
                                        <th className="py-4 px-6">Learner Profile</th>
                                        <th className="py-4 px-6">Practice Attempts</th>
                                        <th className="py-4 px-6">Accuracy %</th>
                                        <th className="py-4 px-6">Avg Confidence</th>
                                        <th className="py-4 px-6">Identified Weak Alphabets</th>
                                        <th className="py-4 px-6">Certificates</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-slate-100">
                                    {filtered.map(item => (
                                        <tr key={item.user_id} className="hover:bg-slate-50/50 transition-colors">
                                            <td className="py-4 px-6">
                                                <div className="font-bold text-slate-900">{item.full_name}</div>
                                                <div className="text-[11px] text-slate-400">{item.email}</div>
                                            </td>
                                            <td className="py-4 px-6 font-bold text-slate-700">
                                                {item.total_attempts} attempts
                                            </td>
                                            <td className="py-4 px-6 font-black text-slate-900">
                                                <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${
                                                    item.accuracy >= 70 ? "bg-emerald-50 text-emerald-700" : "bg-amber-50 text-amber-700"
                                                }`}>
                                                    {item.accuracy}%
                                                </span>
                                            </td>
                                            <td className="py-4 px-6 font-bold text-slate-700">
                                                {item.average_confidence}%
                                            </td>
                                            <td className="py-4 px-6">
                                                {item.weak_alphabets?.length > 0 ? (
                                                    <div className="flex flex-wrap gap-1">
                                                        {item.weak_alphabets.map(s => (
                                                            <span key={s} className="px-2 py-0.5 bg-red-50 text-red-700 font-mono font-bold rounded text-[10px] border border-red-200">
                                                                {s}
                                                            </span>
                                                        ))}
                                                    </div>
                                                ) : (
                                                    <span className="text-slate-300">None detected</span>
                                                )}
                                            </td>
                                            <td className="py-4 px-6 font-bold">
                                                {item.certificates_count > 0 ? (
                                                    <span className="text-emerald-600 flex items-center gap-1">
                                                        <Award className="w-3.5 h-3.5" /> {item.certificates_count} Earned
                                                    </span>
                                                ) : (
                                                    <span className="text-slate-300">0 Earned</span>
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

export default TrainerLearners;
