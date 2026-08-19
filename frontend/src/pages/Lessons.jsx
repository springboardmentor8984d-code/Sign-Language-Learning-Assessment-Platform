import { useState, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import { Search, Play, BookOpen, CheckCircle2, AlertCircle, Sparkles } from "lucide-react";

const ALPHABETS = [
    "A", "B", "C", "D", "E", "F", "G", "H", "I", "J",
    "K", "L", "M", "N", "O", "P", "Q", "R", "S", "T",
    "U", "V", "W", "X", "Y", "Z"
];

function Lessons() {
    const navigate = useNavigate();
    const [searchTerm, setSearchTerm] = useState("");
    const [filterCategory, setFilterCategory] = useState("ALL");
    const [perfData, setPerfData] = useState({});

    useEffect(() => {
        const fetchPerformance = async () => {
            try {
                const token = localStorage.getItem("token");
                const headers = {};
                if (token) headers["Authorization"] = `Bearer ${token}`;

                const response = await fetch("http://127.0.0.1:8000/reports/performance", { headers });
                if (response.ok) {
                    const data = await response.json();
                    setPerfData(data.alphabet_performance || {});
                }
            } catch (err) {
                console.warn("Could not load lesson performance data:", err);
            }
        };

        fetchPerformance();
    }, []);

    // Filter alphabets
    const filteredAlphabets = ALPHABETS.filter((letter) => {
        const matchesSearch = letter.toLowerCase().includes(searchTerm.toLowerCase());
        const perf = perfData[letter];

        let matchesCategory = true;
        if (filterCategory === "NOT_ATTEMPTED") {
            matchesCategory = !perf;
        } else if (filterCategory === "MASTERED") {
            matchesCategory = perf && perf.accuracy >= 85;
        } else if (filterCategory === "NEEDS_REVISION") {
            matchesCategory = perf && perf.accuracy < 70;
        }

        return matchesSearch && matchesCategory;
    });

    return (
        <MainLayout>
            <div className="p-6 max-w-7xl mx-auto space-y-6">

                {/* HEADER */}
                <div className="flex flex-wrap items-center justify-between gap-4">
                    <div>
                        <h1 className="text-3xl font-bold text-slate-900">Sign Language Lessons</h1>
                        <p className="text-slate-600 text-sm mt-1">
                            Explore American Sign Language (ASL) alphabets and practice gestures in real-time
                        </p>
                    </div>

                    {/* SEARCH & FILTER CONTROLS */}
                    <div className="flex flex-wrap items-center gap-3">
                        <div className="relative">
                            <Search className="absolute left-3 top-2.5 text-slate-400" size={18} />
                            <input
                                type="text"
                                placeholder="Search alphabet..."
                                value={searchTerm}
                                onChange={(e) => setSearchTerm(e.target.value)}
                                className="pl-10 pr-4 py-2 bg-white border border-slate-200 rounded-lg text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 w-48 shadow-sm"
                            />
                        </div>

                        <select
                            value={filterCategory}
                            onChange={(e) => setFilterCategory(e.target.value)}
                            className="py-2 px-3 bg-white border border-slate-200 rounded-lg text-sm font-semibold text-slate-700 focus:outline-none focus:ring-2 focus:ring-blue-500 shadow-sm cursor-pointer"
                        >
                            <option value="ALL">All Alphabets (26)</option>
                            <option value="NOT_ATTEMPTED">Not Attempted</option>
                            <option value="MASTERED">Mastered (&ge;85%)</option>
                            <option value="NEEDS_REVISION">Needs Revision (&lt;70%)</option>
                        </select>
                    </div>
                </div>

                {/* LESSONS GRID */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
                    {filteredAlphabets.map((letter) => {
                        const perf = perfData[letter];
                        const attempts = perf ? perf.attempts : 0;
                        const accuracy = perf ? perf.accuracy : 0;

                        const statusLabel = !perf
                            ? "Not Attempted"
                            : accuracy >= 85
                            ? "Mastered"
                            : accuracy >= 70
                            ? "Proficient"
                            : "Needs Revision";

                        const statusBadgeClass = !perf
                            ? "bg-slate-100 text-slate-500 border-slate-200"
                            : statusLabel === "Mastered"
                            ? "bg-green-100 text-green-700 border-green-300"
                            : statusLabel === "Proficient"
                            ? "bg-blue-100 text-blue-700 border-blue-300"
                            : "bg-amber-100 text-amber-700 border-amber-300";

                        return (
                            <div
                                key={letter}
                                className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-sm hover:shadow-md transition-all flex flex-col justify-between"
                            >
                                <div className="p-4 border-b border-slate-100 flex items-center justify-between bg-slate-50/50">
                                    <div className="flex items-center gap-2">
                                        <span className="w-9 h-9 rounded-lg bg-blue-600 text-white font-black text-xl flex items-center justify-center shadow-sm">
                                            {letter}
                                        </span>
                                        <span className="font-bold text-slate-800 text-sm">Alphabet {letter}</span>
                                    </div>
                                    <span className={`text-[10px] font-bold px-2 py-0.5 rounded-full border ${statusBadgeClass}`}>
                                        {statusLabel}
                                    </span>
                                </div>

                                {/* Reference Sign Image */}
                                <div className="h-48 bg-slate-50 p-4 flex items-center justify-center relative border-b border-slate-100">
                                    <img
                                        src={`/Alphabets/${letter}.png`}
                                        alt={`ASL Sign ${letter}`}
                                        className="max-h-full max-w-full object-contain rounded"
                                        onError={(e) => {
                                            e.target.onerror = null;
                                            e.target.style.display = "none";
                                            e.target.nextSibling.style.display = "flex";
                                        }}
                                    />
                                    <div
                                        style={{ display: "none" }}
                                        className="w-full h-full flex flex-col items-center justify-center bg-indigo-50 text-indigo-700 rounded p-4 text-center"
                                    >
                                        <span className="text-4xl font-extrabold">{letter}</span>
                                        <span className="text-xs font-semibold">ASL Sign</span>
                                    </div>
                                </div>

                                {/* Card Footer & Action */}
                                <div className="p-4 space-y-3">
                                    <div className="flex justify-between items-center text-xs text-slate-500">
                                        <span>Attempts: <strong className="text-slate-800">{attempts}</strong></span>
                                        <span>Accuracy: <strong className="text-slate-800">{perf ? `${accuracy}%` : "—"}</strong></span>
                                    </div>

                                    <button
                                        onClick={() => navigate("/live-practice", { state: { alphabet: letter } })}
                                        className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-2 rounded-lg text-xs transition-colors flex items-center justify-center gap-1.5 shadow-sm"
                                    >
                                        <Play size={14} />
                                        <span>Practice {letter}</span>
                                    </button>
                                </div>
                            </div>
                        );
                    })}
                </div>

                {filteredAlphabets.length === 0 && (
                    <div className="bg-white rounded-xl p-12 border text-center max-w-md mx-auto">
                        <p className="text-slate-500 text-sm font-medium">No alphabets matched your search or filter.</p>
                        <button
                            onClick={() => { setSearchTerm(""); setFilterCategory("ALL"); }}
                            className="mt-3 text-xs font-bold text-blue-600 hover:underline"
                        >
                            Reset filters
                        </button>
                    </div>
                )}

            </div>
        </MainLayout>
    );
}

export default Lessons;