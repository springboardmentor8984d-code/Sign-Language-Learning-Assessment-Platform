import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import { downloadCertificatePdf } from "../services/certificateService";
import {
    Award,
    Download,
    CheckCircle2,
    Calendar,
    FileText,
    ShieldCheck,
    BookOpen
} from "lucide-react";

function Certificates() {
    const navigate = useNavigate();
    const [certificates, setCertificates] = useState([]);
    const [loading, setLoading] = useState(true);
    const [downloadingCode, setDownloadingCode] = useState(null);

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
            console.error("Failed to fetch certificates:", err);
        } finally {
            setLoading(false);
        }
    };

    const handleDownload = async (certCode) => {
        setDownloadingCode(certCode);
        try {
            await downloadCertificatePdf(certCode);
        } finally {
            setDownloadingCode(null);
        }
    };

    return (
        <MainLayout>
            <div className="space-y-8 max-w-7xl mx-auto pb-12 font-sans">
                {/* Header */}
                <div className="bg-gradient-to-r from-slate-900 via-indigo-950 to-slate-900 rounded-3xl p-8 text-white shadow-xl relative overflow-hidden">
                    <div className="relative z-10 max-w-2xl">
                        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-amber-500/20 text-amber-300 text-xs font-bold uppercase tracking-wider mb-4 border border-amber-400/30">
                            <Award className="w-3.5 h-3.5" /> Official Certification Credentials
                        </div>
                        <h1 className="text-3xl sm:text-4xl font-black tracking-tight">
                            My Certificates History
                        </h1>
                        <p className="text-slate-300 text-sm mt-3 leading-relaxed">
                            View and download your earned SignLearn AI certificates in high-resolution PDF format.
                        </p>
                    </div>
                </div>

                {loading ? (
                    <div className="py-20 text-center text-slate-500 font-medium">Loading certificates...</div>
                ) : certificates.length === 0 ? (
                    <div className="py-16 text-center bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-8 space-y-4">
                        <Award className="w-12 h-12 text-slate-300 dark:text-slate-600 mx-auto" />
                        <h3 className="text-lg font-bold text-slate-800 dark:text-slate-200">No certificates earned yet</h3>
                        <p className="text-sm text-slate-500 dark:text-slate-400 max-w-md mx-auto">
                            Complete courses and pass formal assessments (score &ge; 70%) to earn verifiable ASL certificates.
                        </p>
                        <button
                            onClick={() => navigate("/courses")}
                            className="px-6 py-3 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-xl shadow-md uppercase tracking-wider transition-all cursor-pointer inline-flex items-center gap-2"
                        >
                            <BookOpen className="w-4 h-4" /> Browse Courses
                        </button>
                    </div>
                ) : (
                    <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                        {certificates.map(cert => (
                            <div
                                key={cert.certificate_id}
                                className="bg-white dark:bg-slate-900 rounded-3xl border border-slate-200 dark:border-slate-800 p-8 shadow-sm hover:shadow-xl transition-all flex flex-col justify-between space-y-6 relative overflow-hidden"
                            >
                                <div className="space-y-4">
                                    <div className="flex justify-between items-start">
                                        <span className="px-3.5 py-1 bg-amber-50 dark:bg-amber-950/40 text-amber-800 dark:text-amber-300 border border-amber-200 dark:border-amber-800 rounded-full text-xs font-black uppercase tracking-wider">
                                            Level: {cert.cert_level}
                                        </span>
                                        <ShieldCheck className="w-6 h-6 text-blue-600 dark:text-blue-400" />
                                    </div>

                                    <div>
                                        <h3 className="text-2xl font-black text-slate-900 dark:text-white leading-tight">
                                            {cert.course_name}
                                        </h3>
                                        <p className="text-xs text-slate-500 dark:text-slate-400 font-medium mt-1">
                                            Issued to: <span className="font-bold text-slate-800 dark:text-slate-200">{cert.full_name}</span>
                                        </p>
                                    </div>

                                    <div className="grid grid-cols-2 gap-3 text-xs bg-slate-50 dark:bg-slate-800/80 p-4 rounded-2xl border border-slate-100 dark:border-slate-700">
                                        <div>
                                            <span className="text-slate-400 font-bold block uppercase text-[10px]">Assessment Score</span>
                                            <span className="text-base font-black text-emerald-600 dark:text-emerald-400">{cert.score_percentage}%</span>
                                        </div>
                                        <div>
                                            <span className="text-slate-400 font-bold block uppercase text-[10px]">Certificate ID</span>
                                            <span className="text-xs font-mono font-bold text-slate-700 dark:text-slate-300">{cert.cert_code}</span>
                                        </div>
                                    </div>
                                </div>

                                <div className="pt-2 border-t border-slate-100 dark:border-slate-800 flex items-center justify-between gap-4">
                                    <div className="flex items-center gap-2 text-xs text-slate-400 dark:text-slate-500">
                                        <Calendar className="w-3.5 h-3.5" />
                                        <span>{cert.issued_at ? new Date(cert.issued_at).toLocaleDateString() : "—"}</span>
                                    </div>

                                    <button
                                        onClick={() => handleDownload(cert.cert_code)}
                                        disabled={downloadingCode === cert.cert_code}
                                        className="px-5 py-2.5 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-xl shadow-md shadow-blue-600/20 flex items-center gap-2 transition-all cursor-pointer disabled:opacity-50"
                                    >
                                        <Download className="w-4 h-4" />
                                        <span>{downloadingCode === cert.cert_code ? "Downloading..." : "Download PDF"}</span>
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

export default Certificates;
