import {
    LayoutDashboard,
    BookOpen,
    Hand,
    ChartColumn,
    FileBarChart,
    User,
    Settings,
    LogOut,
    Award,
    GraduationCap,
    Users,
    FolderKanban,
    FileCheck,
    Shield
} from "lucide-react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const learnerItems = [
    { title: "Dashboard", path: "/dashboard", icon: LayoutDashboard },
    { title: "My Courses", path: "/my-courses", icon: GraduationCap },
    { title: "Browse Courses", path: "/courses", icon: BookOpen },
    { title: "AI Practice", path: "/practice", icon: Hand },
    { title: "Assessments", path: "/assessments", icon: FileCheck },
    { title: "My Certificates", path: "/certificates", icon: Award },
    { title: "Progress", path: "/progress", icon: ChartColumn },
    { title: "Reports", path: "/reports", icon: FileBarChart },
    { title: "Profile", path: "/profile", icon: User },
    { title: "Settings", path: "/settings", icon: Settings },
];


const instructorItems = [
    { title: "Dashboard", path: "/instructor/dashboard", icon: LayoutDashboard },
    { title: "Course Management", path: "/instructor/courses", icon: FolderKanban },
    { title: "Enrolled Learners", path: "/instructor/learners", icon: Users },
    { title: "Reports", path: "/reports", icon: FileBarChart },
    { title: "Profile", path: "/profile", icon: User },
];

const trainerItems = [
    { title: "Dashboard", path: "/trainer/dashboard", icon: LayoutDashboard },
    { title: "Learner Support", path: "/trainer/learners", icon: Users },
    { title: "Practice Monitor", path: "/practice", icon: Hand },
    { title: "Reports", path: "/reports", icon: FileBarChart },
    { title: "Profile", path: "/profile", icon: User },
];

const adminItems = [
    { title: "Dashboard", path: "/admin/dashboard", icon: LayoutDashboard },
    { title: "User Management", path: "/admin/users", icon: Users },
    { title: "Course Catalog", path: "/admin/courses", icon: FolderKanban },
    { title: "Certificates Log", path: "/admin/certificates", icon: Award },
    { title: "Platform Reports", path: "/admin/reports", icon: FileBarChart },
    { title: "Profile", path: "/profile", icon: User },
];

function Sidebar() {
    const navigate = useNavigate();
    const { logout, user } = useAuth();

    function handleLogout() {
        logout();
        navigate("/");
    }

    const getMenuItems = () => {
        const role = user?.role;
        if (role === "ADMIN") return adminItems;
        if (role === "INSTRUCTOR") return instructorItems;
        if (role === "ACCESSIBILITY_TRAINER") return trainerItems;
        return learnerItems;
    };

    const items = getMenuItems();

    const getRoleBadge = () => {
        const role = user?.role;
        if (role === "ADMIN") return { label: "ADMIN", bg: "bg-red-500/20 text-red-300 border-red-500/30" };
        if (role === "INSTRUCTOR") return { label: "INSTRUCTOR", bg: "bg-purple-500/20 text-purple-300 border-purple-500/30" };
        if (role === "ACCESSIBILITY_TRAINER") return { label: "ACCESSIBILITY TRAINER", bg: "bg-emerald-500/20 text-emerald-300 border-emerald-500/30" };
        return { label: "LEARNER", bg: "bg-blue-500/20 text-blue-300 border-blue-500/30" };
    };

    const badge = getRoleBadge();

    return (
        <aside className="w-64 bg-slate-900 text-white min-h-screen flex flex-col flex-shrink-0 border-r border-slate-800">
            {/* Brand */}
            <div className="h-16 flex items-center justify-between px-6 border-b border-slate-800">
                <div className="flex items-center gap-3">
                    <div className="w-8 h-8 rounded-lg bg-blue-600 flex items-center justify-center font-extrabold text-white text-lg shadow-sm">
                        S
                    </div>
                    <span className="text-xl font-bold tracking-tight text-white">
                        SignLearn AI
                    </span>
                </div>
            </div>

            {/* Role Badge */}
            <div className="px-4 pt-4 pb-2">
                <div className={`px-3 py-1.5 rounded-lg border text-[10px] font-extrabold tracking-widest text-center uppercase ${badge.bg}`}>
                    {badge.label}
                </div>
            </div>

            {/* Navigation Menu */}
            <nav className="mt-2 flex-1 px-3 space-y-1 overflow-y-auto">
                {items.map((item) => {
                    const Icon = item.icon;
                    return (
                        <NavLink
                            key={item.title}
                            to={item.path}
                            className={({ isActive }) =>
                                `flex items-center gap-3 px-4 py-3 rounded-lg text-sm font-medium transition-colors ${
                                    isActive
                                        ? "bg-blue-600 text-white shadow-sm font-semibold"
                                        : "text-slate-300 hover:bg-slate-800 hover:text-white"
                                }`
                            }
                        >
                            <Icon size={18} />
                            <span>{item.title}</span>
                        </NavLink>
                    );
                })}
            </nav>

            {/* User details & Logout */}
            <div className="p-4 border-t border-slate-800 space-y-2">
                {user && (
                    <div className="px-3 py-2 bg-slate-850 rounded-lg text-xs">
                        <p className="font-bold text-white truncate">{user.full_name}</p>
                        <p className="text-slate-400 truncate text-[11px]">{user.email}</p>
                    </div>
                )}
                <button
                    onClick={handleLogout}
                    className="w-full flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-medium text-red-400 hover:bg-slate-800 hover:text-red-300 transition-colors"
                >
                    <LogOut size={18} />
                    <span>Logout</span>
                </button>
            </div>
        </aside>
    );
}

export default Sidebar;