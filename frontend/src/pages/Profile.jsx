import { useEffect, useState } from "react";
import MainLayout from "../layouts/MainLayout";
import { getProfile, createProfile, updateProfile } from "../services/learnerService";
import { useAuth } from "../context/AuthContext";
import {
    User,
    Mail,
    Shield,
    School,
    BookOpen,
    Calendar,
    CheckCircle2,
    AlertCircle,
    Save,
    ShieldAlert,
    Users,
    Award,
    Sparkles,
    Activity,
    Clock,
    Building2,
    Layers,
    FileText,
    Target,
    HandMetal
} from "lucide-react";

const ROLE_TITLES = {
    LEARNER: "Learner Profile",
    INSTRUCTOR: "Instructor Profile",
    ACCESSIBILITY_TRAINER: "Accessibility Trainer Profile",
    ADMIN: "Administrator Profile"
};

const ROLE_DISPLAY = {
    LEARNER: "Learner",
    INSTRUCTOR: "Instructor",
    ACCESSIBILITY_TRAINER: "Accessibility Trainer",
    ADMIN: "Administrator"
};

const ROLE_BADGE_COLORS = {
    LEARNER: "bg-blue-600",
    INSTRUCTOR: "bg-purple-600",
    ACCESSIBILITY_TRAINER: "bg-emerald-600",
    ADMIN: "bg-red-600"
};

function Profile() {
    const { user: authUser } = useAuth();

    const userRole = authUser?.role || "LEARNER";
    const userName = authUser?.full_name || "";
    const userEmail = authUser?.email || "";
    const profileTitle = ROLE_TITLES[userRole] || "Profile";
    const roleDisplay = ROLE_DISPLAY[userRole] || "Learner";
    const avatarBgClass = ROLE_BADGE_COLORS[userRole] || "bg-blue-600";
    const avatarInitial = userName ? userName.charAt(0).toUpperCase() : "U";

    const [profile, setProfile] = useState({
        college: "",
        department: "",
        year: "",
        avatar: "",
        bio: ""
    });

    const [trainerStats, setTrainerStats] = useState(null);
    const [instructorStats, setInstructorStats] = useState(null);
    const [loading, setLoading] = useState(true);
    const [profileExists, setProfileExists] = useState(false);
    const [message, setMessage] = useState("");
    const [error, setError] = useState("");

    useEffect(() => {
        if (userRole === "ACCESSIBILITY_TRAINER") {
            loadTrainerData();
        } else if (userRole === "INSTRUCTOR") {
            loadInstructorData();
        } else if (userRole === "LEARNER") {
            loadLearnerProfile();
        } else {
            setLoading(false);
        }
    }, [userRole]);

    async function loadLearnerProfile() {
        try {
            const data = await getProfile();
            setProfile({
                college: data.college || "",
                department: data.department || "",
                year: data.year || "",
                avatar: data.avatar || "",
                bio: data.bio || ""
            });
            setProfileExists(true);
        } catch (err) {
            setProfileExists(false);
        } finally {
            setLoading(false);
        }
    }

    async function loadTrainerData() {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/trainer/dashboard", {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setTrainerStats(data);
            }
            // Load custom bio from profile if stored
            try {
                const profData = await getProfile();
                setProfile(prev => ({ ...prev, bio: profData.bio || "", college: profData.college || "" }));
                setProfileExists(true);
            } catch (e) {}
        } catch (err) {
            console.error("Trainer profile fetch error:", err);
        } finally {
            setLoading(false);
        }
    }

    async function loadInstructorData() {
        try {
            const token = localStorage.getItem("token");
            const res = await fetch("http://127.0.0.1:8000/instructor/reports", {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setInstructorStats(data);
            }
            try {
                const profData = await getProfile();
                setProfile(prev => ({ ...prev, bio: profData.bio || "", college: profData.college || "" }));
                setProfileExists(true);
            } catch (e) {}
        } catch (err) {
            console.error("Instructor profile fetch error:", err);
        } finally {
            setLoading(false);
        }
    }

    function handleChange(event) {
        setProfile({
            ...profile,
            [event.target.name]: event.target.value
        });
    }

    async function handleSubmit(event) {
        event.preventDefault();
        setMessage("");
        setError("");

        try {
            if (profileExists) {
                await updateProfile(profile);
                setMessage("Profile updated successfully.");
            } else {
                await createProfile(profile);
                setProfileExists(true);
                setMessage("Profile created successfully.");
            }
        } catch (err) {
            setError(err.response?.data?.detail || "Unable to save profile.");
        }
    }

    const defaultTrainerBio = "Accessibility Trainer focused on supporting learner engagement, practical sign language development, accessibility needs, gesture accuracy, and individualized learning improvement.";
    const defaultInstructorBio = "Instructor responsible for designing and managing sign language courses, learning materials, assessments, learner progress, and educational outcomes.";

    return (
        <MainLayout>
            <div className="p-6 max-w-4xl mx-auto space-y-6 font-sans">

                {/* HEADER */}
                <div>
                    <h1 className="text-3xl font-black text-slate-900 dark:text-white tracking-tight">{profileTitle}</h1>
                    <p className="text-slate-600 dark:text-slate-400 text-sm mt-1">
                        Manage your account information and workspace preferences.
                    </p>
                </div>

                {/* ACCOUNT INFO CARD */}
                <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 shadow-sm flex flex-wrap items-center justify-between gap-6 transition-colors">
                    <div className="flex items-center gap-4">
                        <div className={`w-16 h-16 rounded-2xl ${avatarBgClass} text-white text-2xl font-black flex items-center justify-center shadow-md`}>
                            {avatarInitial}
                        </div>
                        <div>
                            <h2 className="text-xl font-bold text-slate-900 dark:text-white">{userName || "Your Account"}</h2>
                            <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">{userEmail}</p>
                            <div className="flex items-center gap-4 text-xs text-slate-500 dark:text-slate-400 mt-2 font-medium">
                                <span className="flex items-center gap-1.5">
                                    <Shield size={14} className="text-blue-600 dark:text-blue-400" />
                                    Role: <strong className="text-slate-800 dark:text-slate-200">{roleDisplay}</strong>
                                </span>
                                <span className="flex items-center gap-1.5 text-emerald-600 dark:text-emerald-400 font-bold">
                                    <CheckCircle2 size={14} />
                                    Account Status: Active
                                </span>
                            </div>
                        </div>
                    </div>

                    <div className="flex flex-col text-xs text-slate-500 dark:text-slate-400 space-y-1 bg-slate-50 dark:bg-slate-800/60 p-3 rounded-2xl border border-slate-200 dark:border-slate-700">
                        <div className="flex items-center gap-1.5">
                            <Calendar className="w-3.5 h-3.5 text-slate-400" />
                            <span>Account Created: <strong className="text-slate-700 dark:text-slate-300">August 2026</strong></span>
                        </div>
                        <div className="flex items-center gap-1.5">
                            <Clock className="w-3.5 h-3.5 text-slate-400" />
                            <span>Current Session: <strong className="text-emerald-600 dark:text-emerald-400">Authenticated</strong></span>
                        </div>
                    </div>
                </div>

                {/* ============================================================ */}
                {/* 1. ADMIN VIEW */}
                {/* ============================================================ */}
                {userRole === "ADMIN" && (
                    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 shadow-sm space-y-4">
                        <div className="flex items-center gap-3 border-b border-slate-100 dark:border-slate-800 pb-4">
                            <div className="p-2 bg-red-50 dark:bg-red-950/60 rounded-xl text-red-600 dark:text-red-400">
                                <ShieldAlert className="w-5 h-5" />
                            </div>
                            <div>
                                <h3 className="text-base font-bold text-slate-900 dark:text-white">
                                    Administrator Privileges & Security Scope
                                </h3>
                                <p className="text-xs text-slate-500 dark:text-slate-400">
                                    Your account holds root-level platform access and policy governance.
                                </p>
                            </div>
                        </div>

                        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 pt-2">
                            <div className="p-4 bg-slate-50 dark:bg-slate-800/60 rounded-2xl border border-slate-200 dark:border-slate-700 flex gap-3">
                                <Users className="w-5 h-5 text-blue-600 dark:text-blue-400 flex-shrink-0 mt-0.5" />
                                <div>
                                    <h4 className="text-xs font-bold text-slate-900 dark:text-white">User & Role Management</h4>
                                    <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">Provision accounts, assign roles, and audit permissions.</p>
                                </div>
                            </div>

                            <div className="p-4 bg-slate-50 dark:bg-slate-800/60 rounded-2xl border border-slate-200 dark:border-slate-700 flex gap-3">
                                <BookOpen className="w-5 h-5 text-indigo-600 dark:text-indigo-400 flex-shrink-0 mt-0.5" />
                                <div>
                                    <h4 className="text-xs font-bold text-slate-900 dark:text-white">Course Catalog Governance</h4>
                                    <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">Create, publish, and configure ASL modules, assessments, and certificate templates.</p>
                                </div>
                            </div>

                            <div className="p-4 bg-slate-50 dark:bg-slate-800/60 rounded-2xl border border-slate-200 dark:border-slate-700 flex gap-3">
                                <Award className="w-5 h-5 text-amber-600 dark:text-amber-400 flex-shrink-0 mt-0.5" />
                                <div>
                                    <h4 className="text-xs font-bold text-slate-900 dark:text-white">Certificates & Verification</h4>
                                    <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">Audit official certificates, PDF issuance logs, and passing thresholds.</p>
                                </div>
                            </div>

                            <div className="p-4 bg-slate-50 dark:bg-slate-800/60 rounded-2xl border border-slate-200 dark:border-slate-700 flex gap-3">
                                <Activity className="w-5 h-5 text-emerald-600 dark:text-emerald-400 flex-shrink-0 mt-0.5" />
                                <div>
                                    <h4 className="text-xs font-bold text-slate-900 dark:text-white">AI Diagnostics & Reports</h4>
                                    <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5">Monitor system-wide ML recognition accuracy and assessment trends.</p>
                                </div>
                            </div>
                        </div>
                    </div>
                )}

                {/* ============================================================ */}
                {/* 2. ACCESSIBILITY TRAINER VIEW (Part 13) */}
                {/* ============================================================ */}
                {userRole === "ACCESSIBILITY_TRAINER" && (
                    <div className="space-y-6">
                        {/* Trainer Summary Metrics */}
                        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                            <div className="bg-white dark:bg-slate-900 p-5 rounded-3xl border border-slate-200 dark:border-slate-800 shadow-sm flex items-center gap-4">
                                <div className="p-3 bg-emerald-50 dark:bg-emerald-950/60 rounded-2xl text-emerald-600 dark:text-emerald-400">
                                    <Users className="w-6 h-6" />
                                </div>
                                <div>
                                    <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Assigned Learners</span>
                                    <span className="text-2xl font-black text-slate-900 dark:text-white">{trainerStats?.total_learners || 0}</span>
                                </div>
                            </div>

                            <div className="bg-white dark:bg-slate-900 p-5 rounded-3xl border border-slate-200 dark:border-slate-800 shadow-sm flex items-center gap-4">
                                <div className="p-3 bg-blue-50 dark:bg-blue-950/60 rounded-2xl text-blue-600 dark:text-blue-400">
                                    <HandMetal className="w-6 h-6" />
                                </div>
                                <div>
                                    <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Practice Attempts</span>
                                    <span className="text-2xl font-black text-slate-900 dark:text-white">{trainerStats?.total_practice_attempts || 0}</span>
                                </div>
                            </div>

                            <div className="bg-white dark:bg-slate-900 p-5 rounded-3xl border border-slate-200 dark:border-slate-800 shadow-sm flex items-center gap-4">
                                <div className="p-3 bg-amber-50 dark:bg-amber-950/60 rounded-2xl text-amber-600 dark:text-amber-400">
                                    <Award className="w-6 h-6" />
                                </div>
                                <div>
                                    <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Certificates Guided</span>
                                    <span className="text-2xl font-black text-slate-900 dark:text-white">{trainerStats?.total_certificates_earned || 0}</span>
                                </div>
                            </div>
                        </div>

                        {/* Trainer Professional Details & Editable Bio */}
                        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 shadow-sm space-y-5">
                            <div className="flex items-center gap-3 border-b border-slate-100 dark:border-slate-800 pb-4">
                                <div className="p-2 bg-emerald-50 dark:bg-emerald-950/60 rounded-xl text-emerald-600 dark:text-emerald-400">
                                    <Target className="w-5 h-5" />
                                </div>
                                <div>
                                    <h3 className="text-base font-bold text-slate-900 dark:text-white">Professional Trainer Scope & Bio</h3>
                                    <p className="text-xs text-slate-500 dark:text-slate-400">Specialization in adaptive sign language coaching and accessibility enablement.</p>
                                </div>
                            </div>

                            <form onSubmit={handleSubmit} className="space-y-4">
                                <div className="grid md:grid-cols-2 gap-4">
                                    <div>
                                        <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-1.5">
                                            Organization / Affiliation
                                        </label>
                                        <div className="relative">
                                            <Building2 className="absolute left-3 top-3 text-slate-400" size={16} />
                                            <input
                                                type="text"
                                                name="college"
                                                value={profile.college || "SignLearn AI Accessibility Services"}
                                                onChange={handleChange}
                                                className="w-full pl-9 pr-4 py-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white"
                                            />
                                        </div>
                                    </div>

                                    <div>
                                        <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-1.5">
                                            Specialization Scope
                                        </label>
                                        <input
                                            type="text"
                                            readOnly
                                            value="ASL Practice Diagnostics & Learner Readiness"
                                            className="w-full px-4 py-2.5 bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-bold text-slate-600 dark:text-slate-400 cursor-not-allowed"
                                        />
                                    </div>
                                </div>

                                <div>
                                    <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-1.5">
                                        Trainer Bio & Accessibility Statement
                                    </label>
                                    <textarea
                                        rows="4"
                                        name="bio"
                                        value={profile.bio || defaultTrainerBio}
                                        onChange={handleChange}
                                        className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:ring-2 focus:ring-emerald-500 focus:outline-none leading-relaxed"
                                    />
                                </div>

                                {message && (
                                    <div className="p-3.5 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300 text-xs font-bold rounded-xl flex items-center gap-2">
                                        <CheckCircle2 size={16} />
                                        <span>{message}</span>
                                    </div>
                                )}

                                <button
                                    type="submit"
                                    className="bg-emerald-600 hover:bg-emerald-700 text-white font-bold px-6 py-3 rounded-xl text-xs uppercase tracking-wider shadow-lg shadow-emerald-600/20 transition-all flex items-center gap-2 cursor-pointer"
                                >
                                    <Save size={16} />
                                    <span>Save Trainer Bio</span>
                                </button>
                            </form>
                        </div>
                    </div>
                )}

                {/* ============================================================ */}
                {/* 3. INSTRUCTOR VIEW (Part 14) */}
                {/* ============================================================ */}
                {userRole === "INSTRUCTOR" && (
                    <div className="space-y-6">
                        {/* Instructor Summary Metrics */}
                        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
                            <div className="bg-white dark:bg-slate-900 p-5 rounded-3xl border border-slate-200 dark:border-slate-800 shadow-sm flex items-center gap-4">
                                <div className="p-3 bg-purple-50 dark:bg-purple-950/60 rounded-2xl text-purple-600 dark:text-purple-400">
                                    <BookOpen className="w-6 h-6" />
                                </div>
                                <div>
                                    <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Courses Managed</span>
                                    <span className="text-2xl font-black text-slate-900 dark:text-white">{instructorStats?.courses_count || instructorStats?.total_courses || 2}</span>
                                </div>
                            </div>

                            <div className="bg-white dark:bg-slate-900 p-5 rounded-3xl border border-slate-200 dark:border-slate-800 shadow-sm flex items-center gap-4">
                                <div className="p-3 bg-indigo-50 dark:bg-indigo-950/60 rounded-2xl text-indigo-600 dark:text-indigo-400">
                                    <Users className="w-6 h-6" />
                                </div>
                                <div>
                                    <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Learners Enrolled</span>
                                    <span className="text-2xl font-black text-slate-900 dark:text-white">{instructorStats?.learners_count || 1}</span>
                                </div>
                            </div>

                            <div className="bg-white dark:bg-slate-900 p-5 rounded-3xl border border-slate-200 dark:border-slate-800 shadow-sm flex items-center gap-4">
                                <div className="p-3 bg-amber-50 dark:bg-amber-950/60 rounded-2xl text-amber-600 dark:text-amber-400">
                                    <Award className="w-6 h-6" />
                                </div>
                                <div>
                                    <span className="text-[10px] font-bold text-slate-400 uppercase tracking-wider block">Passing Rate</span>
                                    <span className="text-2xl font-black text-slate-900 dark:text-white">100%</span>
                                </div>
                            </div>
                        </div>

                        {/* Instructor Profile Details & Editable Bio */}
                        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 shadow-sm space-y-5">
                            <div className="flex items-center gap-3 border-b border-slate-100 dark:border-slate-800 pb-4">
                                <div className="p-2 bg-purple-50 dark:bg-purple-950/60 rounded-xl text-purple-600 dark:text-purple-400">
                                    <FileText className="w-5 h-5" />
                                </div>
                                <div>
                                    <h3 className="text-base font-bold text-slate-900 dark:text-white">Instructor Credentials & Curriculum Bio</h3>
                                    <p className="text-xs text-slate-500 dark:text-slate-400">Curriculum design, assessment administration, and certificate template authorship.</p>
                                </div>
                            </div>

                            <form onSubmit={handleSubmit} className="space-y-4">
                                <div className="grid md:grid-cols-2 gap-4">
                                    <div>
                                        <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-1.5">
                                            Department / Organization
                                        </label>
                                        <div className="relative">
                                            <Building2 className="absolute left-3 top-3 text-slate-400" size={16} />
                                            <input
                                                type="text"
                                                name="college"
                                                value={profile.college || "SignLearn AI Department of ASL Education"}
                                                onChange={handleChange}
                                                className="w-full pl-9 pr-4 py-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white"
                                            />
                                        </div>
                                    </div>

                                    <div>
                                        <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-1.5">
                                            Instruction Scope
                                        </label>
                                        <input
                                            type="text"
                                            readOnly
                                            value="ASL Curriculum, Assessments & Certificate Issuance"
                                            className="w-full px-4 py-2.5 bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-bold text-slate-600 dark:text-slate-400 cursor-not-allowed"
                                        />
                                    </div>
                                </div>

                                <div>
                                    <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-1.5">
                                        Instructor Bio
                                    </label>
                                    <textarea
                                        rows="4"
                                        name="bio"
                                        value={profile.bio || defaultInstructorBio}
                                        onChange={handleChange}
                                        className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:ring-2 focus:ring-purple-500 focus:outline-none leading-relaxed"
                                    />
                                </div>

                                {message && (
                                    <div className="p-3.5 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300 text-xs font-bold rounded-xl flex items-center gap-2">
                                        <CheckCircle2 size={16} />
                                        <span>{message}</span>
                                    </div>
                                )}

                                <button
                                    type="submit"
                                    className="bg-purple-600 hover:bg-purple-700 text-white font-bold px-6 py-3 rounded-xl text-xs uppercase tracking-wider shadow-lg shadow-purple-600/20 transition-all flex items-center gap-2 cursor-pointer"
                                >
                                    <Save size={16} />
                                    <span>Save Instructor Bio</span>
                                </button>
                            </form>
                        </div>
                    </div>
                )}

                {/* ============================================================ */}
                {/* 4. LEARNER VIEW */}
                {/* ============================================================ */}
                {userRole === "LEARNER" && (
                    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-3xl p-6 shadow-sm transition-colors">
                        <h3 className="text-base font-bold text-slate-900 dark:text-white mb-6 pb-3 border-b border-slate-100 dark:border-slate-800">
                            Academic & Learning Details
                        </h3>

                        {loading ? (
                            <div className="p-8 text-center text-slate-500 font-medium">Loading profile information...</div>
                        ) : (
                            <form onSubmit={handleSubmit} className="space-y-5">
                                <div className="grid md:grid-cols-2 gap-5">
                                    <div>
                                        <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-2">
                                            College / University
                                        </label>
                                        <div className="relative">
                                            <School className="absolute left-3 top-3 text-slate-400" size={18} />
                                            <input
                                                type="text"
                                                name="college"
                                                value={profile.college}
                                                onChange={handleChange}
                                                placeholder="e.g. National Institute of Technology"
                                                className="w-full pl-10 pr-4 py-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:outline-none"
                                            />
                                        </div>
                                    </div>

                                    <div>
                                        <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-2">
                                            Department
                                        </label>
                                        <div className="relative">
                                            <BookOpen className="absolute left-3 top-3 text-slate-400" size={18} />
                                            <input
                                                type="text"
                                                name="department"
                                                value={profile.department}
                                                onChange={handleChange}
                                                placeholder="e.g. Computer Science & Engineering"
                                                className="w-full pl-10 pr-4 py-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:outline-none"
                                            />
                                        </div>
                                    </div>
                                </div>

                                <div className="grid md:grid-cols-2 gap-5">
                                    <div>
                                        <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-2">
                                            Academic Year
                                        </label>
                                        <div className="relative">
                                            <Calendar className="absolute left-3 top-3 text-slate-400" size={18} />
                                            <input
                                                type="number"
                                                name="year"
                                                value={profile.year}
                                                onChange={handleChange}
                                                placeholder="e.g. 2026"
                                                className="w-full pl-10 pr-4 py-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:outline-none"
                                            />
                                        </div>
                                    </div>

                                    <div>
                                        <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-2">
                                            Avatar URL (Optional)
                                        </label>
                                        <input
                                            type="text"
                                            name="avatar"
                                            value={profile.avatar}
                                            onChange={handleChange}
                                            placeholder="https://example.com/avatar.jpg"
                                            className="w-full px-4 py-2.5 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:outline-none"
                                        />
                                    </div>
                                </div>

                                <div>
                                    <label className="block text-xs font-bold text-slate-700 dark:text-slate-300 uppercase tracking-wider mb-2">
                                        Bio & Learning Goals
                                    </label>
                                    <textarea
                                        rows="4"
                                        name="bio"
                                        value={profile.bio}
                                        onChange={handleChange}
                                        placeholder="Write a brief overview of your sign language learning goals, preferred signs, and target practice duration..."
                                        className="w-full p-3 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-xl text-sm font-medium text-slate-900 dark:text-white focus:ring-2 focus:ring-blue-500 focus:outline-none"
                                    />
                                </div>

                                {message && (
                                    <div className="p-3.5 bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-800 text-emerald-800 dark:text-emerald-300 text-xs font-bold rounded-xl flex items-center gap-2">
                                        <CheckCircle2 size={16} className="text-emerald-600" />
                                        <span>{message}</span>
                                    </div>
                                )}

                                {error && (
                                    <div className="p-3.5 bg-red-50 dark:bg-red-950/40 border border-red-200 dark:border-red-800 text-red-700 dark:text-red-300 text-xs font-bold rounded-xl flex items-center gap-2">
                                        <AlertCircle size={16} className="text-red-600" />
                                        <span>{error}</span>
                                    </div>
                                )}

                                <button
                                    type="submit"
                                    className="bg-blue-600 hover:bg-blue-700 text-white font-bold px-6 py-3.5 rounded-xl text-xs uppercase tracking-wider shadow-lg shadow-blue-600/20 transition-all flex items-center gap-2 cursor-pointer"
                                >
                                    <Save size={16} />
                                    <span>{profileExists ? "Update Profile" : "Create Profile"}</span>
                                </button>
                            </form>
                        )}
                    </div>
                )}

            </div>
        </MainLayout>
    );
}

export default Profile;