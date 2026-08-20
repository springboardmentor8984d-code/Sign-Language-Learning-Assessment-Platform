import { useNavigate } from "react-router-dom";
import { ShieldAlert, ArrowLeft } from "lucide-react";
import { useAuth } from "../context/AuthContext";

function Unauthorized() {
    const navigate = useNavigate();
    const { user } = useAuth();

    const getDashboardPath = () => {
        if (user?.role === "ADMIN") return "/admin/dashboard";
        if (user?.role === "INSTRUCTOR") return "/instructor/dashboard";
        if (user?.role === "ACCESSIBILITY_TRAINER") return "/trainer/dashboard";
        return "/dashboard";
    };

    return (
        <div className="h-screen w-screen flex flex-col items-center justify-center bg-slate-950 text-white p-6 font-sans">
            <div className="bg-slate-900 border border-slate-800 p-8 md:p-12 rounded-3xl shadow-2xl max-w-md w-full text-center">
                <div className="w-16 h-16 bg-red-500/20 text-red-400 border border-red-500/30 rounded-2xl flex items-center justify-center mx-auto mb-6">
                    <ShieldAlert className="w-8 h-8" />
                </div>

                <h1 className="text-3xl font-black tracking-tight text-white mb-2">
                    403 Access Denied
                </h1>

                <p className="text-sm text-slate-400 mb-6">
                    Your current account role <span className="font-bold text-red-400">({user?.role || "GUEST"})</span> does not have authorization to view this page or resource.
                </p>

                <button
                    onClick={() => navigate(getDashboardPath())}
                    className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-3.5 px-4 rounded-xl shadow-lg transition-all flex items-center justify-center gap-2 text-sm uppercase tracking-wider cursor-pointer"
                >
                    <ArrowLeft className="w-4 h-4" />
                    <span>Return to your Dashboard</span>
                </button>
            </div>
        </div>
    );
}

export default Unauthorized;
