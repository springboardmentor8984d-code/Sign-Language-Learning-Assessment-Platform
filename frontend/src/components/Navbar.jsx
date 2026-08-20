import { useState, useRef, useEffect } from "react";
import { useNavigate } from "react-router-dom";
import {
    Bell,
    User,
    Settings,
    LogOut,
    CheckCheck,
    ChevronDown,
    Sparkles,
    BookOpen,
    Award,
    AlertCircle,
    Sun,
    Moon
} from "lucide-react";
import { useAuth } from "../context/AuthContext";
import { useTheme } from "../context/ThemeContext";

// ============================================================
// RELATIVE TIME HELPER
// ============================================================
function relativeTime(timestamp) {
    const now = Date.now();
    const then = new Date(timestamp).getTime();
    const diff = Math.floor((now - then) / 1000); // seconds
    if (diff < 60)   return "Just now";
    if (diff < 3600) return `${Math.floor(diff / 60)} min ago`;
    if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`;
    if (diff < 172800) return "Yesterday";
    return new Date(timestamp).toLocaleDateString();
}

// ============================================================
// NOTIFICATION TYPE CONFIG
// ============================================================
const typeConfig = {
    practice_reminder:      { icon: Sparkles,  color: "text-blue-600",    bg: "bg-blue-50 border-blue-200" },
    assessment_completed:   { icon: CheckCheck, color: "text-green-600",   bg: "bg-green-50 border-green-200" },
    achievement_unlocked:   { icon: Award,      color: "text-amber-600",   bg: "bg-amber-50 border-amber-200" },
    recommendation_update:  { icon: BookOpen,   color: "text-indigo-600",  bg: "bg-indigo-50 border-indigo-200" },
    default:                { icon: AlertCircle, color: "text-slate-600",   bg: "bg-slate-50 border-slate-200" }
};

// ============================================================
// USENOTIFICATIONS — frontend-managed state.
// No backend notification endpoint exists yet; this hook is
// structured to drop in a real API call when one is added.
// Notifications are seeded from practice/assessment context.
// ============================================================
function useNotifications() {
    const [notifications, setNotifications] = useState([]);
    const [unreadCount, setUnreadCount] = useState(0);

    const fetchNotifications = async () => {
        try {
            const token = localStorage.getItem("token");
            if (!token) return;
            const res = await fetch("http://127.0.0.1:8000/notifications", {
                headers: { "Authorization": `Bearer ${token}` }
            });
            if (res.ok) {
                const data = await res.json();
                setUnreadCount(data.unread_count || 0);
                const mapped = (data.notifications || []).map(n => ({
                    id: String(n.notification_id),
                    type: n.type?.toLowerCase() || "default",
                    title: n.title,
                    message: n.message,
                    timestamp: n.created_at || new Date().toISOString(),
                    read: n.is_read,
                    destination: "/notifications"
                }));
                setNotifications(mapped);
            }
        } catch (err) {
            console.warn("Could not fetch real notifications:", err);
        }
    };

    useEffect(() => {
        fetchNotifications();
    }, []);

    const markRead = async (id) => {
        setNotifications(prev => prev.map(n => n.id === id ? { ...n, read: true } : n));
        try {
            const token = localStorage.getItem("token");
            await fetch(`http://127.0.0.1:8000/notifications/${id}/read`, {
                method: "PUT",
                headers: { "Authorization": `Bearer ${token}` }
            });
        } catch (err) {}
    };

    const markAllRead = async () => {
        setNotifications(prev => prev.map(n => ({ ...n, read: true })));
        setUnreadCount(0);
        try {
            const token = localStorage.getItem("token");
            await fetch("http://127.0.0.1:8000/notifications/read-all", {
                method: "PUT",
                headers: { "Authorization": `Bearer ${token}` }
            });
        } catch (err) {}
    };

    return { notifications, markRead, markAllRead, unreadCount };
}

// ============================================================
// INITIALS AVATAR GENERATOR
// ============================================================
function InitialsAvatar({ name, size = 32 }) {
    const initials = name
        ? name.trim().split(/\s+/).map(w => w[0]).slice(0, 2).join("").toUpperCase()
        : "?";

    return (
        <div
            className="rounded-full bg-blue-600 text-white font-bold flex items-center justify-center flex-shrink-0 select-none shadow-sm"
            style={{ width: size, height: size, fontSize: size * 0.38 }}
        >
            {initials}
        </div>
    );
}

// ============================================================
// NAVBAR COMPONENT
// ============================================================
function Navbar() {
    const navigate = useNavigate();
    const { user, logout } = useAuth();
    const { theme, toggleTheme } = useTheme();
    const { notifications, markRead, markAllRead, unreadCount } = useNotifications();

    const [showNotifications, setShowNotifications] = useState(false);
    const [showProfile, setShowProfile]             = useState(false);

    const bellRef    = useRef(null);
    const profileRef = useRef(null);

    // ---- Close dropdowns on outside click or Escape ----
    useEffect(() => {
        function handleClickOutside(e) {
            if (
                bellRef.current    && !bellRef.current.contains(e.target) &&
                profileRef.current && !profileRef.current.contains(e.target)
            ) {
                setShowNotifications(false);
                setShowProfile(false);
            } else if (bellRef.current && !bellRef.current.contains(e.target)) {
                setShowNotifications(false);
            } else if (profileRef.current && !profileRef.current.contains(e.target)) {
                setShowProfile(false);
            }
        }

        function handleEscape(e) {
            if (e.key === "Escape") {
                setShowNotifications(false);
                setShowProfile(false);
            }
        }

        document.addEventListener("mousedown", handleClickOutside);
        document.addEventListener("keydown", handleEscape);
        return () => {
            document.removeEventListener("mousedown", handleClickOutside);
            document.removeEventListener("keydown", handleEscape);
        };
    }, []);

    function toggleBell() {
        setShowNotifications(prev => !prev);
        setShowProfile(false);
    }

    function toggleProfile() {
        setShowProfile(prev => !prev);
        setShowNotifications(false);
    }

    function handleNotificationClick(n) {
        markRead(n.id);
        setShowNotifications(false);
        if (n.destination) navigate(n.destination);
    }

    function handleLogout() {
        setShowProfile(false);
        logout();
        navigate("/");
    }

    return (
        <header className="h-16 bg-white dark:bg-slate-900 border-b border-slate-200 dark:border-slate-800 shadow-sm flex items-center justify-between px-6 relative z-50 transition-colors">
            {/* Platform title */}
            <h1 className="text-xl font-semibold text-slate-800 dark:text-slate-100">
                Sign Language Learning Platform
            </h1>

            <div className="flex items-center gap-3">

                {/* ===================== THEME TOGGLE ===================== */}
                <button
                    onClick={toggleTheme}
                    className="p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500 cursor-pointer flex items-center gap-1.5 text-xs font-semibold"
                    aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
                    title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
                >
                    {theme === "dark" ? (
                        <>
                            <Sun size={20} className="text-amber-400" />
                            <span className="hidden sm:inline text-slate-300">Light</span>
                        </>
                    ) : (
                        <>
                            <Moon size={20} className="text-slate-600" />
                            <span className="hidden sm:inline text-slate-600">Dark</span>
                        </>
                    )}
                </button>

                {/* ===================== NOTIFICATION BELL ===================== */}
                <div ref={bellRef} className="relative">
                    <button
                        onClick={toggleBell}
                        className="relative p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500 cursor-pointer"
                        aria-label="Notifications"
                    >
                        <Bell size={22} />
                        {unreadCount > 0 && (
                            <span className="absolute top-1 right-1 w-4 h-4 bg-red-500 text-white text-[10px] font-extrabold rounded-full flex items-center justify-center leading-none">
                                {unreadCount > 9 ? "9+" : unreadCount}
                            </span>
                        )}
                    </button>

                    {/* NOTIFICATION DROPDOWN */}
                    {showNotifications && (
                        <div className="absolute right-0 top-full mt-2 w-80 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl shadow-xl overflow-hidden animate-fade-slide-down">
                            {/* Header */}
                            <div className="flex items-center justify-between px-4 py-3 border-b border-slate-100 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/70">
                                <span className="text-sm font-bold text-slate-900 dark:text-white">Notifications</span>
                                {unreadCount > 0 && (
                                    <button
                                        onClick={markAllRead}
                                        className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:text-blue-700 flex items-center gap-1"
                                    >
                                        <CheckCheck size={14} />
                                        Mark all read
                                    </button>
                                )}
                            </div>

                            {/* Body */}
                            {notifications.length === 0 ? (
                                <div className="px-4 py-8 text-center">
                                    <Bell className="mx-auto text-slate-300 dark:text-slate-600 mb-2" size={28} />
                                    <p className="text-sm font-semibold text-slate-600 dark:text-slate-300">No new notifications</p>
                                    <p className="text-xs text-slate-400 dark:text-slate-500 mt-0.5">You're all caught up.</p>
                                </div>
                            ) : (
                                <ul className="max-h-72 overflow-y-auto divide-y divide-slate-100 dark:divide-slate-800">
                                    {notifications.map((n) => {
                                        const cfg = typeConfig[n.type] || typeConfig.default;
                                        const Icon = cfg.icon;
                                        return (
                                            <li key={n.id}>
                                                <button
                                                    onClick={() => handleNotificationClick(n)}
                                                    className={`w-full text-left px-4 py-3.5 flex items-start gap-3 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors ${
                                                        !n.read ? "bg-blue-50/40 dark:bg-blue-950/30" : ""
                                                    }`}
                                                >
                                                    <div className={`w-8 h-8 rounded-lg flex items-center justify-center flex-shrink-0 border ${cfg.bg}`}>
                                                        <Icon size={16} className={cfg.color} />
                                                    </div>
                                                    <div className="min-w-0 flex-1">
                                                        <div className="flex items-center justify-between gap-2">
                                                            <span className={`text-xs font-bold truncate ${!n.read ? "text-slate-900 dark:text-white" : "text-slate-600 dark:text-slate-300"}`}>
                                                                {n.title}
                                                            </span>
                                                            {!n.read && (
                                                                <span className="w-2 h-2 rounded-full bg-blue-500 flex-shrink-0" />
                                                            )}
                                                        </div>
                                                        <p className="text-[11px] text-slate-500 dark:text-slate-400 mt-0.5 leading-snug line-clamp-2">
                                                            {n.message}
                                                        </p>
                                                        <span className="text-[10px] text-slate-400 dark:text-slate-500 font-medium mt-1 block">
                                                            {relativeTime(n.timestamp)}
                                                        </span>
                                                    </div>
                                                </button>
                                            </li>
                                        );
                                    })}
                                </ul>
                            )}

                            {/* Footer note */}
                            <div className="px-4 py-2 border-t border-slate-100 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-800/50">
                                <p className="text-[10px] text-slate-400 dark:text-slate-500 text-center">
                                    Notifications are generated locally. Real-time backend integration coming soon.
                                </p>
                            </div>
                        </div>
                    )}
                </div>

                {/* ===================== PROFILE ICON ===================== */}
                <div ref={profileRef} className="relative">
                    <button
                        onClick={toggleProfile}
                        className="flex items-center gap-2 px-2 py-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500 cursor-pointer"
                        aria-label="User menu"
                    >
                        {user ? (
                            <InitialsAvatar name={user.full_name} size={32} />
                        ) : (
                            <User size={28} className="text-slate-600 dark:text-slate-300" />
                        )}
                        <ChevronDown
                            size={14}
                            className={`text-slate-500 dark:text-slate-400 transition-transform ${showProfile ? "rotate-180" : ""}`}
                        />
                    </button>

                    {/* PROFILE DROPDOWN */}
                    {showProfile && (
                        <div className="absolute right-0 top-full mt-2 w-64 bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded-xl shadow-xl overflow-hidden animate-fade-slide-down">

                            {/* User Identity */}
                            <div className="px-4 py-4 border-b border-slate-100 dark:border-slate-800 bg-slate-50/70 dark:bg-slate-800/70 flex items-center gap-3">
                                {user ? (
                                    <InitialsAvatar name={user.full_name} size={40} />
                                ) : (
                                    <div className="w-10 h-10 rounded-full bg-slate-200 dark:bg-slate-700 flex items-center justify-center">
                                        <User size={20} className="text-slate-500 dark:text-slate-300" />
                                    </div>
                                )}
                                <div className="min-w-0">
                                    <p className="text-sm font-bold text-slate-900 dark:text-white truncate">
                                        {user?.full_name || "Learner"}
                                    </p>
                                    <p className="text-xs text-slate-500 dark:text-slate-400 truncate">
                                        {user?.email || ""}
                                    </p>
                                    <span className="inline-block mt-0.5 bg-blue-100 dark:bg-blue-900/40 text-blue-700 dark:text-blue-300 text-[10px] font-bold px-2 py-0.5 rounded-full border border-blue-200 dark:border-blue-800">
                                        {user?.role ? user.role.charAt(0) + user.role.slice(1).toLowerCase() : "Learner"}
                                    </span>
                                </div>
                            </div>

                            {/* Menu Items */}
                            <div className="py-1">
                                <button
                                    onClick={() => { setShowProfile(false); navigate("/profile"); }}
                                    className="w-full flex items-center gap-3 px-4 py-2.5 text-sm font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors cursor-pointer"
                                >
                                    <User size={18} className="text-slate-500 dark:text-slate-400" />
                                    <span>My Profile</span>
                                </button>

                                <button
                                    onClick={() => { setShowProfile(false); navigate("/settings"); }}
                                    className="w-full flex items-center gap-3 px-4 py-2.5 text-sm font-medium text-slate-700 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800 transition-colors cursor-pointer"
                                >
                                    <Settings size={18} className="text-slate-500 dark:text-slate-400" />
                                    <span>Settings</span>
                                </button>
                            </div>

                            {/* Logout */}
                            <div className="border-t border-slate-100 dark:border-slate-800 py-1">
                                <button
                                    onClick={handleLogout}
                                    className="w-full flex items-center gap-3 px-4 py-2.5 text-sm font-medium text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-950/30 transition-colors cursor-pointer"
                                >
                                    <LogOut size={18} />
                                    <span>Logout</span>
                                </button>
                            </div>
                        </div>
                    )}
                </div>

            </div>
        </header>
    );
}

export default Navbar;