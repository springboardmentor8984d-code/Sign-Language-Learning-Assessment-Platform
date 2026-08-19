import { useState } from "react";
import { useNavigate, Link, useSearchParams } from "react-router-dom";
import {
    User,
    Mail,
    Lock,
    Eye,
    EyeOff,
    Sparkles,
    Activity,
    Award,
    ArrowRight,
    AlertCircle,
    CheckCircle2,
    Hand,
    ShieldCheck,
    Check,
    Sun,
    Moon
} from "lucide-react";

import { register } from "../services/authService";
import { useTheme } from "../context/ThemeContext";

const ROLE_LABELS = {
    LEARNER: "Learner",
    INSTRUCTOR: "Instructor",
    ACCESSIBILITY_TRAINER: "Accessibility Trainer",
    ADMIN: "Admin"
};

const PUBLIC_ROLES = ["LEARNER"];

function Register() {
    const navigate = useNavigate();
    const [searchParams] = useSearchParams();
    const { theme, toggleTheme } = useTheme();

    // Determine role from URL ?role= param (defaults to LEARNER)
    const urlRole = (searchParams.get("role") || "LEARNER").toUpperCase();
    const selectedRole = Object.keys(ROLE_LABELS).includes(urlRole) ? urlRole : "LEARNER";
    const isPublicRole = PUBLIC_ROLES.includes(selectedRole);
    const roleLabel = ROLE_LABELS[selectedRole] || "Learner";

    const [fullName, setFullName] = useState("");
    const [email, setEmail] = useState("");
    const [password, setPassword] = useState("");
    const [confirmPassword, setConfirmPassword] = useState("");

    const [showPassword, setShowPassword] = useState(false);
    const [showConfirmPassword, setShowConfirmPassword] = useState(false);

    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");
    const [loading, setLoading] = useState(false);


    // Client-side visual password strength calculation (Pure UI helper)
    const getPasswordStrength = (pwd) => {
        if (!pwd) return { score: 0, label: "", color: "bg-slate-200" };
        let score = 0;
        if (pwd.length >= 6) score += 1;
        if (pwd.length >= 8) score += 1;
        if (/[A-Z]/.test(pwd)) score += 1;
        if (/[0-9]/.test(pwd)) score += 1;
        if (/[^A-Za-z0-9]/.test(pwd)) score += 1;

        if (score <= 2) return { score: 33, label: "Weak", color: "bg-amber-500" };
        if (score <= 4) return { score: 66, label: "Medium", color: "bg-blue-500" };
        return { score: 100, label: "Strong", color: "bg-emerald-500" };
    };

    const strength = getPasswordStrength(password);

    async function handleSubmit(e) {
        e.preventDefault();
        setError("");
        setSuccess("");

        if (!fullName.trim()) {
            setError("Please enter your full name.");
            return;
        }

        if (!email.trim()) {
            setError("Please enter your email address.");
            return;
        }

        if (password !== confirmPassword) {
            setError("Passwords do not match.");
            return;
        }

        setLoading(true);

        try {
            await register({
                full_name: fullName.trim(),
                email: email.trim(),
                password,
                role: selectedRole
            });

            setSuccess("Account created successfully! Redirecting to sign in...");

            setTimeout(() => {
                navigate("/login");
            }, 1500);
        } catch (err) {
            setError(
                err.response?.data?.detail ||
                "Registration failed. Please check your information and try again."
            );
        } finally {
            setLoading(false);
        }
    }

    return (
        <div className="h-screen w-screen overflow-hidden flex flex-col md:flex-row bg-slate-950 font-sans text-slate-100">
            {/* ============================================================ */}
            {/* LEFT SIDE: SignLearn AI Visual & Branding Area */}
            {/* ============================================================ */}
            <div className="w-full md:w-1/2 lg:w-7/12 h-full relative overflow-hidden bg-gradient-to-br from-slate-950 via-indigo-950 to-slate-900 p-8 md:p-12 lg:p-16 flex flex-col justify-between select-none">
                
                {/* Background Ambient Glows */}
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
                                Sign Language Learning & Assessment
                            </span>
                        </div>
                    </div>
                </div>

                {/* --- Central Graphic & Text Content --- */}
                <div className="relative z-10 my-auto py-4 max-w-xl">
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
                        Start Your Sign Language Journey. <br />
                        <span className="bg-gradient-to-r from-blue-400 via-indigo-300 to-emerald-300 bg-clip-text text-transparent">
                            AI-Powered Learning & Certification.
                        </span>
                    </h1>

                    <p className="text-slate-300 text-sm md:text-base mt-3 leading-relaxed max-w-lg font-normal">
                        Create your free learner account to practice 26 ASL alphabet signs in real-time, complete courses, and earn verified certificates.
                    </p>

                    {/* Staggered Feature Tiles */}
                    <div className="mt-6 grid grid-cols-1 sm:grid-cols-2 gap-3 max-w-lg">
                        <div className="backdrop-blur-md bg-white/10 border border-white/15 p-3 rounded-2xl shadow-xl flex items-center gap-3">
                            <div className="p-2 rounded-xl bg-blue-500/20 text-blue-300 border border-blue-400/30">
                                <Sparkles className="w-4 h-4" />
                            </div>
                            <div>
                                <h4 className="text-xs font-bold text-white tracking-wide">Structured ASL Courses</h4>
                                <p className="text-[11px] text-blue-200/80">Modules & lessons</p>
                            </div>
                        </div>

                        <div className="backdrop-blur-md bg-white/10 border border-white/15 p-3 rounded-2xl shadow-xl flex items-center gap-3">
                            <div className="p-2 rounded-xl bg-emerald-500/20 text-emerald-300 border border-emerald-400/30">
                                <Activity className="w-4 h-4" />
                            </div>
                            <div>
                                <h4 className="text-xs font-bold text-white tracking-wide">Real-Time AI Feedback</h4>
                                <p className="text-[11px] text-emerald-200/80">21-point landmark detection</p>
                            </div>
                        </div>

                        <div className="backdrop-blur-md bg-white/10 border border-white/15 p-3 rounded-2xl shadow-xl flex items-center gap-3 sm:col-span-2">
                            <div className="p-2 rounded-xl bg-indigo-500/20 text-indigo-300 border border-indigo-400/30">
                                <Award className="w-4 h-4" />
                            </div>
                            <div>
                                <h4 className="text-xs font-bold text-white tracking-wide">Verified Certifications</h4>
                                <p className="text-[11px] text-indigo-200/80">Downloadable PDF credentials</p>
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
            {/* RIGHT SIDE: Production-Ready Create Account Card */}
            {/* ============================================================ */}
            <div className="w-full md:w-1/2 lg:w-5/12 h-full bg-slate-50 dark:bg-slate-950 md:bg-slate-100 md:dark:bg-slate-950 flex items-center justify-center p-6 md:p-12 overflow-y-auto transition-colors">
                <div className="bg-white dark:bg-slate-900 p-8 md:p-10 rounded-3xl border border-slate-200/80 dark:border-slate-800 shadow-2xl max-w-md w-full my-auto transition-all">
                    
                    {/* Header with Theme Switcher */}
                    <div className="flex justify-between items-start mb-6">
                        <div>
                            <h2 className="text-3xl font-black text-slate-900 dark:text-white tracking-tight">
                                Create Your Account
                            </h2>
                            <p className="text-sm font-medium text-slate-500 dark:text-slate-400 mt-1">
                                Start your sign language learning journey today.
                            </p>
                            {/* Role badge */}
                            <div className={`mt-3 inline-flex items-center gap-2 px-3 py-1.5 rounded-lg text-xs font-bold border ${
                                selectedRole === "LEARNER" ? "bg-blue-50 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 border-blue-200 dark:border-blue-800" :
                                selectedRole === "INSTRUCTOR" ? "bg-purple-50 dark:bg-purple-950/40 text-purple-700 dark:text-purple-300 border-purple-200 dark:border-purple-800" :
                                selectedRole === "ACCESSIBILITY_TRAINER" ? "bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 border-emerald-200 dark:border-emerald-800" :
                                "bg-red-50 dark:bg-red-950/40 text-red-700 dark:text-red-300 border-red-200 dark:border-red-800"
                            }`}>
                                <span>Registering as:</span>
                                <span className="uppercase tracking-wide">{roleLabel}</span>
                            </div>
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

                    <form onSubmit={handleSubmit} className="space-y-4">
                        
                        {/* Full Name Input */}
                        <div>
                            <label className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 block mb-1.5">
                                Full Name
                            </label>
                            <div className="relative">
                                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400">
                                    <User className="w-4 h-4" />
                                </div>
                                <input
                                    type="text"
                                    required
                                    placeholder="Enter your full name"
                                    value={fullName}
                                    onChange={(e) => setFullName(e.target.value)}
                                    className="w-full pl-10 pr-4 py-2.5 bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:bg-white dark:focus:bg-slate-800 transition-all"
                                />
                            </div>
                        </div>

                        {/* Email Input */}
                        <div>
                            <label className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 block mb-1.5">
                                Email Address
                            </label>
                            <div className="relative">
                                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400">
                                    <Mail className="w-4 h-4" />
                                </div>
                                <input
                                    type="email"
                                    required
                                    placeholder="Enter your email address"
                                    value={email}
                                    onChange={(e) => setEmail(e.target.value)}
                                    className="w-full pl-10 pr-4 py-2.5 bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:bg-white dark:focus:bg-slate-800 transition-all"
                                />
                            </div>
                        </div>

                        {/* Password Input */}
                        <div>
                            <label className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 block mb-1.5">
                                Password
                            </label>
                            <div className="relative">
                                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400">
                                    <Lock className="w-4 h-4" />
                                </div>
                                <input
                                    type={showPassword ? "text" : "password"}
                                    required
                                    placeholder="Enter your password"
                                    value={password}
                                    onChange={(e) => setPassword(e.target.value)}
                                    className="w-full pl-10 pr-11 py-2.5 bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:bg-white dark:focus:bg-slate-800 transition-all"
                                />
                                <button
                                    type="button"
                                    onClick={() => setShowPassword(prev => !prev)}
                                    className="absolute inset-y-0 right-0 pr-3.5 flex items-center text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 transition-colors cursor-pointer"
                                    title={showPassword ? "Hide password" : "Show password"}
                                >
                                    {showPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                                </button>
                            </div>

                            {/* Password Strength Indicator */}
                            {password && (
                                <div className="mt-2 space-y-1">
                                    <div className="flex justify-between text-[11px] font-bold text-slate-500 dark:text-slate-400">
                                        <span>Password strength</span>
                                        <span className={`font-bold ${
                                            strength.label === "Weak" ? "text-amber-600 dark:text-amber-400" :
                                            strength.label === "Medium" ? "text-blue-600 dark:text-blue-400" : "text-emerald-600 dark:text-emerald-400"
                                        }`}>
                                            {strength.label}
                                        </span>
                                    </div>
                                    <div className="w-full bg-slate-200 dark:bg-slate-700 h-1.5 rounded-full overflow-hidden">
                                        <div
                                            className={`h-1.5 rounded-full transition-all duration-300 ${strength.color}`}
                                            style={{ width: `${strength.score}%` }}
                                        />
                                    </div>
                                </div>
                            )}
                        </div>

                        {/* Confirm Password Input */}
                        <div>
                            <label className="text-xs font-bold uppercase tracking-wider text-slate-700 dark:text-slate-300 block mb-1.5">
                                Confirm Password
                            </label>
                            <div className="relative">
                                <div className="absolute inset-y-0 left-0 pl-3.5 flex items-center pointer-events-none text-slate-400">
                                    <Lock className="w-4 h-4" />
                                </div>
                                <input
                                    type={showConfirmPassword ? "text" : "password"}
                                    required
                                    placeholder="Confirm your password"
                                    value={confirmPassword}
                                    onChange={(e) => setConfirmPassword(e.target.value)}
                                    className="w-full pl-10 pr-11 py-2.5 bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-blue-600 focus:bg-white dark:focus:bg-slate-800 transition-all"
                                />
                                <button
                                    type="button"
                                    onClick={() => setShowConfirmPassword(prev => !prev)}
                                    className="absolute inset-y-0 right-0 pr-3.5 flex items-center text-slate-400 hover:text-slate-600 dark:hover:text-slate-300 transition-colors cursor-pointer"
                                    title={showConfirmPassword ? "Hide password" : "Show password"}
                                >
                                    {showConfirmPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                                </button>
                            </div>
                        </div>

                        {/* Error Banner */}
                        {error && (
                            <div className="bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-xs font-semibold p-3 rounded-xl flex items-center gap-2.5 animate-fade-slide-down">
                                <AlertCircle className="w-4 h-4 flex-shrink-0 text-red-600 dark:text-red-400" />
                                <span>{error}</span>
                            </div>
                        )}

                        {/* Success Banner */}
                        {success && (
                            <div className="bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300 text-xs font-semibold p-3 rounded-xl flex items-center gap-2.5 animate-fade-slide-down">
                                <CheckCircle2 className="w-4 h-4 flex-shrink-0 text-emerald-600 dark:text-emerald-400" />
                                <span>{success}</span>
                            </div>
                        )}

                        {/* Submit Button */}
                        <button
                            type="submit"
                            disabled={loading || !!success}
                            className="w-full bg-blue-600 hover:bg-blue-700 text-white font-bold py-3.5 px-4 rounded-xl shadow-lg shadow-blue-600/25 transition-all transform hover:-translate-y-0.5 active:translate-y-0 disabled:opacity-60 flex items-center justify-center gap-2 text-sm uppercase tracking-wider cursor-pointer"
                        >
                            {loading ? (
                                <span>Creating Account...</span>
                            ) : success ? (
                                <span>Account Created ✓</span>
                            ) : (
                                <>
                                    <span>Create Account</span>
                                    <ArrowRight className="w-4 h-4" />
                                </>
                            )}
                        </button>

                        {/* Navigation Link */}
                        <div className="pt-2 text-center">
                            <p className="text-xs text-slate-600 dark:text-slate-400 font-medium">
                                Already have an account?{" "}
                                <Link
                                    to="/login"
                                    className="text-blue-600 dark:text-blue-400 font-bold hover:text-blue-700 dark:hover:text-blue-300 hover:underline transition-colors"
                                >
                                    Sign in
                                </Link>
                            </p>
                        </div>
                    </form>
                </div>
            </div>
        </div>
    );
}

export default Register;