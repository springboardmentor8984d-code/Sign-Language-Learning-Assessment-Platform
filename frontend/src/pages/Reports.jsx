import { useEffect, useState } from "react";
import MainLayout from "../layouts/MainLayout";
import { Download, FileText, FileSpreadsheet, RefreshCw, AlertCircle, CheckCircle2 } from "lucide-react";

function Reports() {
    const [reportData, setReportData] = useState(null);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState("");
    const [downloading, setDownloading] = useState(null); // 'pdf' | 'excel' | null

    const fetchReport = async () => {
        setLoading(true);
        setError("");
        try {
            const token = localStorage.getItem("token");
            const headers = {};
            if (token) headers["Authorization"] = `Bearer ${token}`;

            const response = await fetch("http://127.0.0.1:8000/reports/performance", { headers });
            if (response.ok) {
                const data = await response.json();
                setReportData(data);
            } else {
                setError("Failed to fetch performance report.");
            }
        } catch (err) {
            setError("Unable to connect to report server.");
        } finally {
            setLoading(false);
        }
    };

    useEffect(() => {
        fetchReport();
    }, []);

    const handleExport = async (type) => {
        setDownloading(type);
        try {
            const token = localStorage.getItem("token");
            const headers = {};
            if (token) headers["Authorization"] = `Bearer ${token}`;

            const endpoint = type === "pdf"
                ? "http://127.0.0.1:8000/reports/export/pdf"
                : "http://127.0.0.1:8000/reports/export/excel";

            const response = await fetch(endpoint, { headers });
            if (response.ok) {
                const blob = await response.blob();
                const url = window.URL.createObjectURL(blob);
                const a = document.createElement("a");
                a.href = url;
                a.download = `SignLearn_Report.${type === "pdf" ? "pdf" : "xlsx"}`;
                document.body.appendChild(a);
                a.click();
                a.remove();
                window.URL.revokeObjectURL(url);
            } else {
                alert(`Failed to export ${type.toUpperCase()} report.`);
            }
        } catch (err) {
            alert(`Error generating ${type.toUpperCase()} report.`);
        } finally {
            setDownloading(null);
        }
    };

    return (
        <MainLayout>
            <div className="p-6 max-w-7xl mx-auto space-y-6">

                {/* HEADER */}
                <div className="flex flex-wrap items-center justify-between gap-4">
                    <div>
                        <h1 className="text-3xl font-bold text-slate-900">Reports & Insights</h1>
                        <p className="text-slate-600 text-sm mt-1">
                            Generate and download comprehensive performance analysis reports
                        </p>
                    </div>

                    {/* Export Action Buttons */}
                    <div className="flex items-center gap-3">
                        <button
                            onClick={() => handleExport("pdf")}
                            disabled={downloading !== null || loading}
                            className="flex items-center gap-2 bg-red-600 hover:bg-red-700 text-white px-4 py-2.5 rounded-lg font-bold text-sm shadow transition-colors disabled:opacity-50"
                        >
                            <FileText size={18} />
                            <span>{downloading === "pdf" ? "Exporting PDF..." : "Export PDF"}</span>
                        </button>

                        <button
                            onClick={() => handleExport("excel")}
                            disabled={downloading !== null || loading}
                            className="flex items-center gap-2 bg-emerald-600 hover:bg-emerald-700 text-white px-4 py-2.5 rounded-lg font-bold text-sm shadow transition-colors disabled:opacity-50"
                        >
                            <FileSpreadsheet size={18} />
                            <span>{downloading === "excel" ? "Exporting Excel..." : "Export Excel"}</span>
                        </button>

                        <button
                            onClick={fetchReport}
                            className="p-2.5 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-lg border transition-colors"
                            title="Refresh Report"
                        >
                            <RefreshCw size={18} className={loading ? "animate-spin" : ""} />
                        </button>
                    </div>
                </div>

                {/* ERROR STATE */}
                {error && (
                    <div className="p-4 bg-red-50 border border-red-200 text-red-700 rounded-xl flex items-center gap-3">
                        <AlertCircle size={20} />
                        <span>{error}</span>
                        <button onClick={fetchReport} className="ml-auto font-bold underline">Retry</button>
                    </div>
                )}

                {/* LOADING STATE */}
                {loading ? (
                    <div className="bg-white rounded-xl p-12 border shadow-sm text-center">
                        <RefreshCw className="animate-spin text-blue-600 mx-auto mb-3" size={32} />
                        <p className="text-slate-600 font-medium">Generating performance report from database...</p>
                    </div>
                ) : reportData && reportData.total_attempts === 0 ? (
                    /* EMPTY STATE */
                    <div className="bg-white rounded-xl p-12 border shadow-sm text-center max-w-xl mx-auto">
                        <div className="w-16 h-16 bg-blue-50 text-blue-600 rounded-full flex items-center justify-center mx-auto mb-4">
                            <FileText size={32} />
                        </div>
                        <h3 className="text-xl font-bold text-slate-800">No Performance Reports Available Yet</h3>
                        <p className="text-slate-500 text-sm mt-2">
                            Complete your first sign language practice session to generate personalized progress reports.
                        </p>
                    </div>
                ) : reportData ? (
                    <>
                        {/* PERFORMANCE SUMMARY CARDS */}
                        <div className="grid md:grid-cols-4 gap-6">
                            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
                                <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Total Attempts</span>
                                <span className="text-3xl font-extrabold text-slate-900 mt-2 block">{reportData.total_attempts}</span>
                            </div>

                            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
                                <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Overall Accuracy</span>
                                <span className="text-3xl font-extrabold text-blue-600 mt-2 block">{reportData.accuracy}%</span>
                            </div>

                            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
                                <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Avg Confidence</span>
                                <span className="text-3xl font-extrabold text-indigo-600 mt-2 block">
                                    {(reportData.average_confidence * 100).toFixed(1)}%
                                </span>
                            </div>

                            <div className="bg-white p-5 rounded-xl border border-slate-200 shadow-sm">
                                <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Avg Inference Time</span>
                                <span className="text-3xl font-extrabold text-emerald-600 mt-2 block">
                                    {reportData.average_inference_time_ms} ms
                                </span>
                            </div>
                        </div>

                        {/* WEAK ALPHABETS ALERT */}
                        {reportData.weak_alphabets && reportData.weak_alphabets.length > 0 && (
                            <div className="p-4 bg-amber-50 border border-amber-200 rounded-xl flex items-center justify-between">
                                <div>
                                    <h4 className="font-bold text-amber-900 text-sm">Alphabets Requiring Practice</h4>
                                    <p className="text-xs text-amber-700 mt-0.5">
                                        Accuracy below 70%: <span className="font-bold">{reportData.weak_alphabets.join(", ")}</span>
                                    </p>
                                </div>
                            </div>
                        )}

                        {/* ALPHABET PERFORMANCE BREAKDOWN TABLE */}
                        <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
                            <div className="p-5 border-b border-slate-100">
                                <h3 className="text-lg font-bold text-slate-900">Alphabet Performance Breakdown</h3>
                                <p className="text-xs text-slate-500 mt-0.5">Detailed accuracy and attempt counts for each practiced sign</p>
                            </div>

                            <div className="overflow-x-auto">
                                <table className="w-full text-left border-collapse">
                                    <thead>
                                        <tr className="bg-slate-50 text-slate-500 text-xs uppercase font-bold tracking-wider border-b border-slate-200">
                                            <th className="py-3 px-6">Alphabet</th>
                                            <th className="py-3 px-6">Attempts</th>
                                            <th className="py-3 px-6">Correct</th>
                                            <th className="py-3 px-6">Incorrect</th>
                                            <th className="py-3 px-6">Accuracy</th>
                                            <th className="py-3 px-6">Status</th>
                                        </tr>
                                    </thead>
                                    <tbody className="divide-y divide-slate-100 text-sm font-medium text-slate-700">
                                        {Object.entries(reportData.alphabet_performance || {}).map(([letter, data]) => {
                                            const acc = data.accuracy || 0;
                                            return (
                                                <tr key={letter} className="hover:bg-slate-50 transition-colors">
                                                    <td className="py-3.5 px-6 font-bold text-slate-900 text-lg">{letter}</td>
                                                    <td className="py-3.5 px-6">{data.attempts}</td>
                                                    <td className="py-3.5 px-6 text-green-600 font-bold">{data.correct}</td>
                                                    <td className="py-3.5 px-6 text-red-600 font-bold">{data.incorrect}</td>
                                                    <td className="py-3.5 px-6 font-bold">
                                                        <div className="flex items-center gap-3">
                                                            <div className="w-24 bg-slate-100 rounded-full h-2 overflow-hidden">
                                                                <div
                                                                    className={`h-full rounded-full ${
                                                                        acc >= 85 ? "bg-green-500" : acc >= 70 ? "bg-blue-500" : "bg-amber-500"
                                                                    }`}
                                                                    style={{ width: `${Math.min(acc, 100)}%` }}
                                                                />
                                                            </div>
                                                            <span>{acc}%</span>
                                                        </div>
                                                    </td>
                                                    <td className="py-3.5 px-6">
                                                        <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${
                                                            acc >= 85 ? "bg-green-100 text-green-700" : acc >= 70 ? "bg-blue-100 text-blue-700" : "bg-amber-100 text-amber-700"
                                                        }`}>
                                                            {acc >= 85 ? "Mastered" : acc >= 70 ? "Proficient" : "Needs Practice"}
                                                        </span>
                                                    </td>
                                                </tr>
                                            );
                                        })}
                                    </tbody>
                                </table>
                            </div>
                        </div>

                        {/* SESSION HISTORY TABLE */}
                        {reportData.session_history && reportData.session_history.length > 0 && (
                            <div className="bg-white rounded-xl border border-slate-200 shadow-sm overflow-hidden">
                                <div className="p-5 border-b border-slate-100">
                                    <h3 className="text-lg font-bold text-slate-900">Session History</h3>
                                    <p className="text-xs text-slate-500 mt-0.5">Historical practice session log and performance breakdown</p>
                                </div>

                                <div className="overflow-x-auto">
                                    <table className="w-full text-left border-collapse">
                                        <thead>
                                            <tr className="bg-slate-50 text-slate-500 text-xs uppercase font-bold tracking-wider border-b border-slate-200">
                                                <th className="py-3 px-6">Session ID</th>
                                                <th className="py-3 px-6">Start Time</th>
                                                <th className="py-3 px-6">Status</th>
                                                <th className="py-3 px-6">Attempts</th>
                                                <th className="py-3 px-6">Correct</th>
                                                <th className="py-3 px-6">Incorrect</th>
                                                <th className="py-3 px-6">Accuracy</th>
                                            </tr>
                                        </thead>
                                        <tbody className="divide-y divide-slate-100 text-sm font-medium text-slate-700">
                                            {reportData.session_history.map((sess) => (
                                                <tr key={sess.session_id} className="hover:bg-slate-50 transition-colors">
                                                    <td className="py-3.5 px-6 font-bold text-slate-900">#{sess.session_id}</td>
                                                    <td className="py-3.5 px-6 text-slate-600">{sess.start_time ? sess.start_time.replace("T", " ").substring(0, 16) : "—"}</td>
                                                    <td className="py-3.5 px-6">
                                                        <span className={`px-2.5 py-1 rounded-full text-xs font-bold ${
                                                            sess.status === "COMPLETED" ? "bg-green-100 text-green-700" : "bg-blue-100 text-blue-700"
                                                        }`}>
                                                            {sess.status}
                                                        </span>
                                                    </td>
                                                    <td className="py-3.5 px-6">{sess.attempts}</td>
                                                    <td className="py-3.5 px-6 text-green-600 font-bold">{sess.correct}</td>
                                                    <td className="py-3.5 px-6 text-red-600 font-bold">{sess.incorrect}</td>
                                                    <td className="py-3.5 px-6 font-bold text-blue-600">{sess.accuracy}%</td>
                                                </tr>
                                            ))}
                                        </tbody>
                                    </table>
                                </div>
                            </div>
                        )}
                    </>
                ) : null}

            </div>
        </MainLayout>
    );
}

export default Reports;
