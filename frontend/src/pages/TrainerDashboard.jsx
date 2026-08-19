import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import {
    HeartHandshake,
    Users,
    Activity,
    Award,
    AlertCircle,
    ArrowRight,
    Sparkles
} from "lucide-react";

function TrainerDashboard() {
    const navigate = useNavigate();
    const [data, setData] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetchDashboard();
    }, []);

    const fetchDashboard = async () => {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/trainer/dashboard", {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const result = await res.json();
                setData(result);
            }
        } catch (err) {
            console.error("Trainer dashboard error:", err);
        } finally {
            setLoading(false);
        }
    };

    if (loading) {
        return (
            <MainLayout>
                <div className="py-20 text-center text-slate-500 font-medium">Loading accessibility trainer workspace...</div>
            </MainLayout>
        );
    }

    return (
        <MainLayout>
            <div className="space-y-8 max-w-7xl mx-auto pb-12 font-sans">
                {/* Header Banner */}
                <div className="bg-gradient-to-r from-slate-900 via-emerald-950 to-slate-900 rounded-3xl p-8 text-white shadow-xl relative overflow-hidden">
                    <div className="relative z-10 max-w-2xl">
                        <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full bg-emerald-500/20 text-emerald-300 text-xs font-bold uppercase tracking-wider mb-4 border border-emerald-400/30">
                            <HeartHandshake className="w-3.5 h-3.5" /> Accessibility & Skill Development
                        </div>
                        <h1 className="text-3xl sm:text-4xl font-black tracking-tight">
                            Accessibility Trainer Workspace
                        </h1>
                        <p className="text-slate-300 text-sm mt-3 leading-relaxed">
                            Welcome back, <span className="font-bold text-white">{data?.trainer_name}</span>. Monitor learner practice history, identify weak sign alphabets, and guide accessibility training.
                        </p>
                    </div>
                </div>

                {/* Metric Cards */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
                    <div className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm space-y-3">
                        <div className="p-3 bg-emerald-50 text-emerald-600 rounded-2xl w-fit">
                            <Users className="w-5 h-5" />
                        </div>
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Assigned Learners</span>
                            <span className="text-3xl font-black text-slate-900">{data?.total_learners || 0}</span>
                        </div>
                    </div>

                    <div className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm space-y-3">
                        <div className="p-3 bg-blue-50 text-blue-600 rounded-2xl w-fit">
                            <Activity className="w-5 h-5" />
                        </div>
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Practice Sessions</span>
                            <span className="text-3xl font-black text-slate-900">{data?.total_practice_sessions || 0}</span>
                        </div>
                    </div>

                    <div className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm space-y-3">
                        <div className="p-3 bg-purple-50 text-purple-600 rounded-2xl w-fit">
                            <Sparkles className="w-5 h-5" />
                        </div>
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Gesture Attempts</span>
                            <span className="text-3xl font-black text-slate-900">{data?.total_practice_attempts || 0}</span>
                        </div>
                    </div>

                    <div className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm space-y-3">
                        <div className="p-3 bg-amber-50 text-amber-600 rounded-2xl w-fit">
                            <Award className="w-5 h-5" />
                        </div>
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Certificates Earned</span>
                            <span className="text-3xl font-black text-slate-900">{data?.total_certificates_earned || 0}</span>
                        </div>
                    </div>
                </div>

                {/* Diagnostic Platform Weak Signs Widget */}
                <div className="bg-white rounded-3xl border border-slate-200 p-8 shadow-sm space-y-6">
                    <div className="flex justify-between items-center">
                        <div>
                            <h3 className="text-lg font-bold text-slate-900">Platform Diagnostic: Most Challenging Signs</h3>
                            <p className="text-xs text-slate-500 mt-0.5">Alphabets with highest error rates across learner practice sessions.</p>
                        </div>
                        <button
                            onClick={() => navigate("/trainer/learners")}
                            className="px-4 py-2 bg-slate-900 text-white font-bold text-xs rounded-xl flex items-center gap-2 hover:bg-slate-800 transition-all cursor-pointer"
                        >
                            <span>View All Learners</span>
                            <ArrowRight className="w-4 h-4" />
                        </button>
                    </div>

                    <div className="flex flex-wrap gap-3">
                        {data?.platform_weak_signs?.length > 0 ? (
                            data.platform_weak_signs.map(sign => (
                                <div key={sign} className="px-5 py-3 bg-red-50 border border-red-200 text-red-700 rounded-2xl flex items-center gap-3">
                                    <AlertCircle className="w-5 h-5 text-red-500" />
                                    <div>
                                        <span className="text-xs font-bold uppercase tracking-wider block">Target Practice Sign</span>
                                        <span className="text-xl font-black font-mono">{sign}</span>
                                    </div>
                                </div>
                            ))
                        ) : (
                            <p className="text-xs text-slate-500 italic">No recurring weak signs detected yet.</p>
                        )}
                    </div>
                </div>
            </div>
        </MainLayout>
    );
}

export default TrainerDashboard;
