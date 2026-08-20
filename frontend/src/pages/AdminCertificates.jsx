import { useEffect, useState } from "react";
import MainLayout from "../layouts/MainLayout";
import { downloadCertificatePdf } from "../services/certificateService";
import {
    Award,
    Download,
    ShieldCheck,
    Search,
    Users,
    CheckCircle2,
    Sparkles,
    GraduationCap
} from "lucide-react";

function AdminCertificates() {
    const [certificates, setCertificates] = useState([]);
    const [loading, setLoading] = useState(true);
    const [search, setSearch] = useState("");

    useEffect(() => {
        fetchCertificates();
    }, []);

    const fetchCertificates = async () => {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/certificates", {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setCertificates(data);
            }
        } catch (err) {
            console.error("Failed to fetch admin certificates:", err);
        } finally {
            setLoading(false);
        }
    };

    const handleDownload = async (certCode) => {
        await downloadCertificatePdf(certCode);
    };

    // Calculate real metrics
    const totalIssued = certificates.length;
    const totalCertifiedLearners = new Set(certificates.map(c => c.full_name)).size;
    const beginnerCount = certificates.filter(c => c.cert_level === "BEGINNER").length;
    const intermediateCount = certificates.filter(c => c.cert_level === "INTERMEDIATE").length;
    const advancedCount = certificates.filter(c => c.cert_level === "ADVANCED").length;
    const professionalCount = certificates.filter(c => c.cert_level === "PROFESSIONAL").length;

    const filtered = certificates.filter(c =>
        (c.full_name || "").toLowerCase().includes(search.toLowerCase()) ||
        (c.course_name || "").toLowerCase().includes(search.toLowerCase()) ||
        (c.cert_code || "").toLowerCase().includes(search.toLowerCase())
    );

    const getLevelBadge = (level) => {
        if (level === "PROFESSIONAL") return "bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-300 border-purple-200 dark:border-purple-800";
        if (level === "ADVANCED") return "bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-800";
        if (level === "INTERMEDIATE") return "bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800";
        return "bg-amber-50 dark:bg-amber-950/40 text-amber-700 dark:text-amber-300 border-amber-200 dark:border-amber-800";
    };

    return (
        <MainLayout>
            <div className="space-y-8 max-w-7xl mx-auto pb-12 font-sans">
                {/* Header */}
                <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
                    <div>
                        <h1 className="text-3xl font-black text-slate-900 dark:text-white tracking-tight">Platform Certificates Log</h1>
                        <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">Audit and download all official certificates issued across SignLearn AI.</p>
                    </div>

                    <div className="relative w-full sm:w-72">
                        <Search className="w-4 h-4 absolute left-3.5 top-1/2 -translate-y-1/2 text-slate-400" />
                        <input
                            type="text"
                            placeholder="Filter by name, course, or ID..."
                            value={search}
                            onChange={(e) => setSearch(e.target.value)}
                            className="w-full pl-10 pr-4 py-2.5 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl text-sm font-medium text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-600"
                        />
                    </div>
                </div>

                {/* Summary Metrics Cards */}
                <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-4">
                    <div className="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm">
                        <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">Total Issued</span>
                        <span className="text-2xl font-black text-slate-900 dark:text-white mt-1 block">{totalIssued}</span>
                    </div>

                    <div className="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm">
                        <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">Certified Learners</span>
                        <span className="text-2xl font-black text-blue-600 dark:text-blue-400 mt-1 block">{totalCertifiedLearners}</span>
                    </div>

                    <div className="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm">
                        <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">Beginner</span>
                        <span className="text-2xl font-black text-amber-600 dark:text-amber-400 mt-1 block">{beginnerCount}</span>
                    </div>

                    <div className="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm">
                        <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">Intermediate</span>
                        <span className="text-2xl font-black text-emerald-600 dark:text-emerald-400 mt-1 block">{intermediateCount}</span>
                    </div>

                    <div className="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm">
                        <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">Advanced</span>
                        <span className="text-2xl font-black text-indigo-600 dark:text-indigo-400 mt-1 block">{advancedCount}</span>
                    </div>

                    <div className="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm">
                        <span className="text-[11px] font-bold text-slate-400 uppercase tracking-wider block">Professional</span>
                        <span className="text-2xl font-black text-purple-600 dark:text-purple-400 mt-1 block">{professionalCount}</span>
                    </div>
                </div>

                {/* Table */}
                {loading ? (
                    <div className="py-20 text-center text-slate-500 font-medium">Loading certificate logs...</div>
                ) : filtered.length === 0 ? (
                    <div className="py-16 text-center bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-8 space-y-4">
                        <Award className="w-12 h-12 text-slate-300 dark:text-slate-600 mx-auto" />
                        <h3 className="text-lg font-bold text-slate-800 dark:text-slate-200">No certificates found</h3>
                        <p className="text-xs text-slate-500">Learner assessment completions will automatically log verifiable certificates here.</p>
                    </div>
                ) : (
                    <div className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 overflow-hidden shadow-sm transition-colors">
                        <div className="overflow-x-auto">
                            <table className="w-full text-left text-xs font-medium text-slate-600 dark:text-slate-300">
                                <thead className="bg-slate-50 dark:bg-slate-800/60 border-b border-slate-200 dark:border-slate-800 text-slate-400 font-bold uppercase tracking-wider text-[10px]">
                                    <tr>
                                        <th className="py-4 px-6">Certificate ID</th>
                                        <th className="py-4 px-6">Learner Name</th>
                                        <th className="py-4 px-6">Course Name</th>
                                        <th className="py-4 px-6">Certification Level</th>
                                        <th className="py-4 px-6">Score</th>
                                        <th className="py-4 px-6">Issue Date</th>
                                        <th className="py-4 px-6">Status</th>
                                        <th className="py-4 px-6 text-center">Action</th>
                                    </tr>
                                </thead>
                                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                                    {filtered.map(c => (
                                        <tr key={c.certificate_id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/40 transition-colors">
                                            <td className="py-4 px-6 font-mono font-bold text-blue-600 dark:text-blue-400">
                                                {c.cert_code}
                                            </td>
                                            <td className="py-4 px-6 font-bold text-slate-900 dark:text-white">
                                                {c.full_name}
                                            </td>
                                            <td className="py-4 px-6 text-slate-800 dark:text-slate-200 font-bold">
                                                {c.course_name}
                                            </td>
                                            <td className="py-4 px-6">
                                                <span className={`px-2.5 py-1 rounded-full text-[10px] font-extrabold uppercase border ${getLevelBadge(c.cert_level)}`}>
                                                    {c.cert_level}
                                                </span>
                                            </td>
                                            <td className="py-4 px-6 font-black text-emerald-600 dark:text-emerald-400">
                                                {c.score_percentage}%
                                            </td>
                                            <td className="py-4 px-6 text-slate-500 dark:text-slate-400">
                                                {c.issued_at ? new Date(c.issued_at).toLocaleDateString() : "—"}
                                            </td>
                                            <td className="py-4 px-6">
                                                <span className="px-2 py-0.5 bg-emerald-100 dark:bg-emerald-950/60 text-emerald-700 dark:text-emerald-300 rounded text-[10px] font-bold uppercase">
                                                    ISSUED
                                                </span>
                                            </td>
                                            <td className="py-4 px-6 text-center">
                                                <button
                                                    onClick={() => handleDownload(c.cert_code)}
                                                    className="px-3 py-1.5 bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border border-blue-200 dark:border-blue-800 font-bold text-xs rounded-lg hover:bg-blue-100 dark:hover:bg-blue-900/60 inline-flex items-center gap-1 cursor-pointer transition-colors"
                                                >
                                                    <Download className="w-3.5 h-3.5" /> PDF
                                                </button>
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

export default AdminCertificates;
