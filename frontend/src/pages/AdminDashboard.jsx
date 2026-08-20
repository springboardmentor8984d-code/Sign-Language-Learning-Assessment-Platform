import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import MainLayout from "../layouts/MainLayout";
import {
    Users,
    FolderKanban,
    Award,
    Shield,
    TrendingUp,
    CheckCircle2,
    Activity,
    Plus
} from "lucide-react";

function AdminDashboard() {
    const navigate = useNavigate();
    const [stats, setStats] = useState(null);
    const [loading, setLoading] = useState(true);

    useEffect(() => {
        fetchAdminStats();
    }, []);

    const fetchAdminStats = async () => {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/admin/stats", {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setStats(data);
            }
        } catch (err) {
            console.error("Failed to fetch admin stats:", err);
        } finally {
            setLoading(false);
        }
    };

    if (loading) {
        return (
            <MainLayout>
                <div className="py-20 text-center text-slate-500 font-medium">Loading platform administration...</div>
            </MainLayout>
        );
    }

    return (
        <MainLayout>
            <div className="space-y-8 max-w-7xl mx-auto pb-12 font-sans">
                {/* Header */}
                <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4">
                    <div>
                        <h1 className="text-3xl font-black text-slate-900 tracking-tight">Platform Administration</h1>
                        <p className="text-slate-500 text-sm mt-1">Highest-level platform oversight, user management, and system activity statistics.</p>
                    </div>

                    <button
                        onClick={() => navigate("/admin/users")}
                        className="px-5 py-3 bg-blue-600 hover:bg-blue-700 text-white font-bold text-xs rounded-xl shadow-lg shadow-blue-600/20 flex items-center gap-2 uppercase tracking-wider transition-all cursor-pointer"
                    >
                        <Users className="w-4 h-4" />
                        <span>Manage Users & Roles</span>
                    </button>
                </div>

                {/* Top Metrics Grid */}
                <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-6">
                    <div className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm space-y-3">
                        <div className="p-3 bg-blue-50 text-blue-600 rounded-2xl w-fit">
                            <Users className="w-5 h-5" />
                        </div>
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Total Platform Users</span>
                            <span className="text-3xl font-black text-slate-900">{stats?.total_users || 0}</span>
                        </div>
                    </div>

                    <div className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm space-y-3">
                        <div className="p-3 bg-indigo-50 text-indigo-600 rounded-2xl w-fit">
                            <FolderKanban className="w-5 h-5" />
                        </div>
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Active Courses</span>
                            <span className="text-3xl font-black text-slate-900">{stats?.total_courses || 0}</span>
                        </div>
                    </div>

                    <div className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm space-y-3">
                        <div className="p-3 bg-emerald-50 text-emerald-600 rounded-2xl w-fit">
                            <CheckCircle2 className="w-5 h-5" />
                        </div>
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Completed Enrollments</span>
                            <span className="text-3xl font-black text-slate-900">{stats?.completed_courses || 0}</span>
                        </div>
                    </div>

                    <div className="bg-white p-6 rounded-3xl border border-slate-200 shadow-sm space-y-3">
                        <div className="p-3 bg-amber-50 text-amber-600 rounded-2xl w-fit">
                            <Award className="w-5 h-5" />
                        </div>
                        <div>
                            <span className="text-xs font-bold text-slate-400 uppercase tracking-wider block">Certificates Issued</span>
                            <span className="text-3xl font-black text-slate-900">{stats?.total_certificates_issued || 0}</span>
                        </div>
                    </div>
                </div>

                {/* Role Distribution Card */}
                <div className="bg-white rounded-3xl border border-slate-200 p-8 shadow-sm space-y-6">
                    <h3 className="text-lg font-bold text-slate-900">User Role Distribution</h3>

                    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
                        <div className="bg-slate-50 p-5 rounded-2xl border border-slate-100 space-y-1">
                            <span className="text-xs font-extrabold text-blue-600 uppercase tracking-wider">Learners</span>
                            <span className="text-2xl font-black text-slate-900 block">{stats?.users_by_role?.LEARNER || 0}</span>
                        </div>

                        <div className="bg-slate-50 p-5 rounded-2xl border border-slate-100 space-y-1">
                            <span className="text-xs font-extrabold text-purple-600 uppercase tracking-wider">Instructors</span>
                            <span className="text-2xl font-black text-slate-900 block">{stats?.users_by_role?.INSTRUCTOR || 0}</span>
                        </div>

                        <div className="bg-slate-50 p-5 rounded-2xl border border-slate-100 space-y-1">
                            <span className="text-xs font-extrabold text-emerald-600 uppercase tracking-wider">Accessibility Trainers</span>
                            <span className="text-2xl font-black text-slate-900 block">{stats?.users_by_role?.ACCESSIBILITY_TRAINER || 0}</span>
                        </div>

                        <div className="bg-slate-50 p-5 rounded-2xl border border-slate-100 space-y-1">
                            <span className="text-xs font-extrabold text-red-600 uppercase tracking-wider">Administrators</span>
                            <span className="text-2xl font-black text-slate-900 block">{stats?.users_by_role?.ADMIN || 0}</span>
                        </div>
                    </div>
                </div>
            </div>
        </MainLayout>
    );
}

export default AdminDashboard;
