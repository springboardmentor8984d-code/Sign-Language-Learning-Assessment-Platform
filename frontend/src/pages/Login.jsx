import { useState } from "react";
import { useNavigate, Link } from "react-router-dom";
import {
    Mail,
    Lock,
    Eye,
    EyeOff,
    Sparkles,
    Activity,
    Award,
    ArrowRight,
    AlertCircle,
    Hand,
    ShieldCheck,
    UserCheck,
    GraduationCap,
    HeartHandshake,
    ShieldAlert,
    Sun,
    Moon
} from "lucide-react";

import { login } from "../services/authService";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";

const ROLES = [
    { id: "LEARNER", label: "Learner", icon: GraduationCap },
    { id: "INSTRUCTOR", label: "Instructor", icon: UserCheck },
    { id: "ACCESSIBILITY_TRAINER", label: "Accessibility Trainer", icon: HeartHandshake },
    { id: "ADMIN", label: "Admin", icon: ShieldAlert },
];

function Login() {
    const navigate = useNavigate();
    const { login: saveToken } = useAuth();
    const { theme, toggleTheme } = useTheme();

    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [selectedRole, setSelectedRole] = useState("LEARNER");
    const [showPassword, setShowPassword] = useState(false);
    const [error, setError] = useState("");
    const [loading, setLoading] = useState(false);


    async function handleSubmit(e) {
        e.preventDefault();
        setError("");
        setLoading(true);

        try {
            const response = await login({
                email,
                password,
                selected_role: selectedRole
            });

            saveToken(response.access_token);

            // Redirect based on actual returned role
            const role = response.role || selectedRole;
            if (role === "ADMIN") {
                navigate("/admin/dashboard");
            } else if (role === "INSTRUCTOR") {
                navigate("/instructor/dashboard");
            } else if (role === "ACCESSIBILITY_TRAINER") {
                navigate("/trainer/dashboard");
            } else {
                navigate("/dashboard");
            }
        } catch (err) {
            const msg = err.response?.data?.detail || "Invalid email, password, or selected role mismatch.";
            setError(msg);
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className="h-screen w-screen overflow-hidden flex flex-col md:flex-row bg-slate-950 font-sans text-slate-100">
            {/* ============================================================ */}
            {/* LEFT SIDE: SignLearn AI Visual & Floating Feature Area */}
            {/* ============================================================ */}
            <div className="w-full md:w-1/2 lg:w-7/12 h-full relative overflow-hidden bg-gradient-to-br from-slate-950 via-indigo-950 to-slate-900 p-8 md:p-12 lg:p-16 flex flex-col justify-between select-none">
                
                {/* Background Ambient Lights */}
                <div className="w-96 h-96 bg-blue-600/20 rounded-full blur-3xl absolute -top-12 -left-12 animate-pulse-glow pointer-events-none" />
                <div className="w-96 h-96 bg-indigo-500/15 rounded-full blur-3xl absolute -bottom-12 -right-12 pointer-events-none" />
                
                {/* Grid Pattern */}
                <div 
                    className="absolute inset-0 opacity-10 pointer-events-none"
                    style={{
                        backgroundImage: `radial-gradient(circle at 1px 1px, rgba(255, 255, 255, 0.4) 1px, transparent 0)`,
                        backgroundSize: '28px 28px'
                    }}
                />

                {/* --- Top Branding Block --- */}
                <div className="relative z-10">
                    <div className="flex items-center gap-3">
                        <div className="w-10 h-10 rounded-xl bg-gradient-to-tr from-blue-600 to-indigo-500 flex items-center justify-center shadow-lg shadow-blue-500/30 text-white border border-white/20">
                            <Hand className="w-5 h-5" />
                        </div>
                        <div>
                            <span className="text-2xl font-black tracking-tight text-white block leading-none">
                                SignLearn <span className="text-blue-400 font-extrabold">AI</span>
                            </span>
                            <span className="text-[11px] font-bold uppercase tracking-widest text-blue-300/90 mt-1 block">
                                Role-Based Learning & Certification Platform
                            </span>
                        </div>
                    </div>
                </div>

                {/* --- Central Content --- */}
                <div className="relative z-10 my-auto py-6 max-w-xl">
                    <div className="mb-6 relative w-48 h-28 opacity-80">
                        <svg className="w-full h-full" viewBox="0 0 200 120" fill="none">
                            <path d="M40 100 L60 70 L90 50 L120 40 L160 30" stroke="#3B82F6" strokeWidth="2" strokeDasharray="4 4" className="opacity-70" />
                            <path d="M60 70 L80 30 L110 20 L150 15" stroke="#60A5FA" strokeWidth="2" />
                            <path d="M90 50 L115 25 L145 20" stroke="#818CF8" strokeWidth="2" />
                            <path d="M40 100 L85 90 L130 85" stroke="#3B82F6" strokeWidth="2" />
                            <circle cx="40" cy="100" r="4" fill="#60A5FA" />
                            <circle cx="60" cy="70" r="4" fill="#3B82F6" />
                            <circle cx="90" cy="50" r="4" fill="#818CF8" />
                            <circle cx="120" cy="40" r="4" fill="#34D399" />
                            <circle cx="160" cy="30" r="5" fill="#10B981" />
                            <circle cx="80" cy="30" r="4" fill="#60A5FA" />
                            <circle cx="110" cy="20" r="4" fill="#818CF8" />
                            <circle cx="150" cy="15" r="5" fill="#34D399" />
                            <circle cx="115" cy="25" r="4" fill="#818CF8" />
                            <circle cx="145" cy="20" r="4" fill="#60A5FA" />
                        </svg>
                    </div>

                    <h1 className="text-3xl md:text-4xl lg:text-5xl font-black text-white leading-tight tracking-tight">
                        Learn. Practice. <br />
                        <span className="bg-gradient-to-r from-blue-400 via-indigo-300 to-emerald-300 bg-clip-text text-transparent">
                            Get Certified in ASL.
                        </span>
                    </h1>

                    <p className="text-slate-300 text-sm md:text-base mt-4 leading-relaxed max-w-lg font-normal">
                        Empowering learners, instructors, accessibility trainers, and administrators with real-time AI sign language recognition and formal certification.
                    </p>

                    <div className="mt-8 grid grid-cols-1 sm:grid-cols-2 gap-3 max-w-lg">
                        <div className="backdrop-blur-md bg-white/10 border border-white/15 p-3.5 rounded-2xl shadow-xl flex items-center gap-3">
                            <div className="p-2.5 rounded-xl bg-blue-500/20 text-blue-300 border border-blue-400/30">
                                <Sparkles className="w-4 h-4" />
                            </div>
                            <div>
                                <h4 className="text-xs font-bold text-white tracking-wide">Structured Courses</h4>
                                <p className="text-[11px] text-blue-200/80">Modules, lessons & progress</p>
                            </div>
                        </div>

                        <div className="backdrop-blur-md bg-white/10 border border-white/15 p-3.5 rounded-2xl shadow-xl flex items-center gap-3">
                            <div className="p-2.5 rounded-xl bg-emerald-500/20 text-emerald-300 border border-emerald-400/30">
                                <Activity className="w-4 h-4" />
                            </div>
                            <div>
                                <h4 className="text-xs font-bold text-white tracking-wide">Formal Assessments</h4>
                                <p className="text-[11px] text-emerald-200/80">AI webcam exams & scoring</p>
                            </div>
                        </div>

                        <div className="backdrop-blur-md bg-white/10 border border-white/15 p-3.5 rounded-2xl shadow-xl flex items-center gap-3 sm:col-span-2">
                            <div className="p-2.5 rounded-xl bg-indigo-500/20 text-indigo-300 border border-indigo-400/30">
                                <Award className="w-4 h-4" />
                            </div>
                            <div>
                                <h4 className="text-xs font-bold text-white tracking-wide">Verified Certificates</h4>
                                <p className="text-[11px] text-indigo-200/80">Downloadable PDF certification history</p>
                            </div>
                        </div>
                    </div>
                </div>

                <div className="relative z-10 flex items-center gap-2 text-xs text-slate-400 font-medium">
                    <ShieldCheck className="w-4 h-4 text-blue-400" />
                    <span>Computer Vision & Random Forest ML Powered</span>
                </div>
            </div>

            {/* ============================================================ */}
            {/* RIGHT SIDE: Production-Ready Login Form Card with Role Selector */}
            {/* ============================================================ */}
            <div className="w-full md:w-1/2 lg:w-5/12 h-full bg-slate-50 dark:bg-slate-950 md:bg-slate-100 md:dark:bg-slate-950 flex items-center justify-center p-6 md:p-12 overflow-y-auto transition-colors">
                <div className="bg-white dark:bg-slate-900 p-8 md:p-10 rounded-3xl border border-slate-200/80 dark:border-slate-800 shadow-2xl max-w-md w-full my-auto transition-all">
                    
                    {/* Header with Theme Switcher */}
                    <div className="flex justify-between items-start mb-6">
                        <div>
                            <h2 className="text-3xl font-black text-slate-900 dark:text-white tracking-tight">
                                Welcome Back
                            </h2>
                            <p className="text-sm font-medium text-slate-500 dark:text-slate-400 mt-1.5">
                                Sign in to access your role-based workspace.
                            </p>
                        </div>
                        <button
                            type="button"
                            onClick={toggleTheme}
                            className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-slate-700 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-750 transition-all cursor-pointer flex-shrink-0"
                            title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
                        >
                            {theme === "dark" ? <Sun size={18} className="text-amber-400" /> : <Moon size={18} />}
                        </button>
                    </div>

                    <form onSubmit={handleSubmit} className="space-y-5">
                        
                        {/* Email Input */}
                        <div>
                            <label className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 block mb-2">
                                Email Address
                            </label>
                            <div className="relative">
                                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400">
                                    <Mail className="w-4 h-4" />
                                </div>
                                <input
                                    type="email"
                                    required
                                    placeholder="name@example.com"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    className="w-full pl-10 pr-4 py-3 bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:bg-white dark:focus:bg-slate-800 transition-all"
                                />
                            </div>
                        </div>

                        {/* Password Input */}
                        <div>
                            <label className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 block mb-2">
                                Password
                            </label>
                            <div className="relative">
                                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400">
                                    <Lock className="w-4 h-4" />
                                </div>
                                <input
                                    type={showPassword ? "text" : "password"}
                                    required
                                    placeholder="••••••••"
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                    className="w-full pl-10 pr-11 py-3 bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:bg-white dark:focus:bg-slate-800 transition-all"
                                />
                                <button
                                    type="button"
                                    onClick={() => setShowPassword(prev => !prev)}
                                    className="absolute inset-y-0 right-0 pr-3.5 flex items-center text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 transition-colors cursor-pointer"
                                    title={showPassword ? "Hide password" : "Show password"}
                                >
                                    {showPassword ? (
                                        <EyeOff className="w-4 h-4" />
                                    ) : (
                                        <Eye className="w-4 h-4" />
                                    )}
                                </button>
                            </div>
                        </div>

                        {/* ============================================================ */}
                        {/* ROLE SELECTOR (Section 6 & 7) */}
                        {/* ============================================================ */}
                        <div>
                            <label className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 block mb-2">
                                Select Your Role
                            </label>
                            <div className="grid grid-cols-2 gap-2">
                                {ROLES.map((roleObj) => {
                                    const IconComponent = roleObj.icon;
                                    const isSelected = selectedRole === roleObj.id;
                                    return (
                                        <button
                                            key={roleObj.id}
                                            type="button"
                                            onClick={() => setSelectedRole(roleObj.id)}
                                            className={`flex items-center gap-2 p-2.5 rounded-xl border text-xs font-bold transition-all text-left cursor-pointer ${
                                                isSelected
                                                    ? "bg-blue-600 text-white border-blue-600 shadow-md shadow-blue-500/20"
                                                    : "bg-slate-50 dark:bg-slate-800/60 text-slate-700 dark:text-slate-300 border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800"
                                            }`}
                                        >
                                            <IconComponent className={`w-4 h-4 flex-shrink-0 ${isSelected ? "text-white" : "text-slate-500 dark:text-slate-400"}`} />
                                            <span className="truncate">{roleObj.label}</span>
                                        </button>
                                    );
                                })}
                            </div>
                        </div>

                        {/* Authentication Error Banner */}
                        {error && (
                            <div className="bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-xs font-semibold p-3.5 rounded-xl flex items-center gap-2.5 animate-fade-slide-down">
                                <AlertCircle className="w-4 h-4 flex-shrink-0 text-red-600 dark:text-red-400" />
                                <span>{error}</span>
                            </div>
                        )}

                        {/* Primary Submit Button */}
                        <button
                            type="submit"
                            disabled={loading}
                            className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-3.5 px-4 rounded-xl shadow-lg shadow-blue-600/25 transition-all transform hover:-translate-y-0.5 active:translate-y-0 disabled:opacity-60 flex items-center justify-center gap-2 text-sm uppercase tracking-wider cursor-pointer"
                        >
                            {loading ? (
                                <span>Signing In...</span>
                            ) : (
                                <>
                                    <span>Sign In as {ROLES.find(r => r.id === selectedRole)?.label}</span>
                                    <ArrowRight className="w-4 h-4" />
                                </>
                            )}
                        </button>

                        {/* Registration Link */}
                        <div className="pt-2 text-center">
                            {selectedRole === "ADMIN" ? (
                                <p className="text-xs text-slate-600 dark:text-slate-400 font-medium">
                                    Admin accounts are provisioned by an existing administrator.
                                </p>
                            ) : (
                                <p className="text-xs text-slate-600 dark:text-slate-400 font-medium">
                                    Don't have an account?{" "}
                                    <Link
                                        to={`/register?role=${selectedRole}`}
                                        className="text-blue-600 dark:text-blue-400 font-bold hover:text-blue-700 dark:hover:text-blue-300 hover:underline transition-colors"
                                    >
                                        Create {ROLES.find(r => r.id === selectedRole)?.label} Account
                                    </Link>
                                </p>
                            )}
                        </div>
                    </form>
                </div>
            </div>

        </div>
    );
}

export default Login;