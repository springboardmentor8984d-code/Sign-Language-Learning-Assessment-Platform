import React from "react";
import { NavLink, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

const NAV_BY_ROLE = {
  learner: {
    brandTo: "/dashboard",
    theme: "light",
    links: [
      { to: "/dashboard", label: "Dashboard", icon: "🏠" },
      { to: "/course", label: "Learn", icon: "📚" },
      { to: "/practice", label: "Practice", icon: "🖐️" },
      { to: "/assessments", label: "Assessment", icon: "📝" },
      { to: "/certificates", label: "Certificates", icon: "🏆" },
      { to: "/analytics", label: "Progress", icon: "📊" },
      { to: "/reports", label: "Reports", icon: "🧾" },
    ],
  },
  instructor: {
    brandTo: "/instructor",
    theme: "indigo",
    links: [
      { to: "/instructor", label: "Dashboard", icon: "🏠", end: true },
      { to: "/instructor/courses", label: "My Courses", icon: "📚" },
      { to: "/instructor/learners", label: "Learners", icon: "👥" },
      { to: "/instructor/assessments", label: "Assessments", icon: "📝" },
    ],
  },
  accessibility_trainer: {
    brandTo: "/trainer",
    theme: "teal",
    links: [
      { to: "/trainer", label: "Dashboard", icon: "🏠", end: true },
      { to: "/trainer/learners", label: "My Learners", icon: "👥" },
    ],
  },
  admin: {
    brandTo: "/admin",
    theme: "dark",
    links: [
      { to: "/admin", label: "Dashboard", icon: "🏠", end: true },
      { to: "/admin/users", label: "Users", icon: "👥" },
      { to: "/admin/assessments", label: "Assessments", icon: "📝" },
      { to: "/admin/analytics", label: "Analytics", icon: "📊" },
    ],
  },
};

const THEME_CLASSES = {
  light: {
    nav: "bg-white border-slate-200",
    brandText: "text-slate-800",
    pillWrap: "bg-slate-100",
    activePill: "bg-white shadow text-brand-700",
    inactivePill: "text-slate-500 hover:text-slate-700",
    userName: "text-slate-700",
    userSub: "text-slate-400",
    avatar: "bg-brand-600",
    logout: "text-slate-500 hover:text-red-600",
    mobileActive: "bg-brand-600 text-white",
    mobileInactive: "bg-slate-100 text-slate-500",
  },
  indigo: {
    nav: "bg-white border-indigo-100",
    brandText: "text-indigo-900",
    pillWrap: "bg-indigo-50",
    activePill: "bg-white shadow text-indigo-700",
    inactivePill: "text-indigo-400 hover:text-indigo-600",
    userName: "text-slate-700",
    userSub: "text-slate-400",
    avatar: "bg-indigo-600",
    logout: "text-slate-500 hover:text-red-600",
    mobileActive: "bg-indigo-600 text-white",
    mobileInactive: "bg-indigo-50 text-indigo-400",
  },
  teal: {
    nav: "bg-white border-teal-100",
    brandText: "text-teal-900",
    pillWrap: "bg-teal-50",
    activePill: "bg-white shadow text-teal-700",
    inactivePill: "text-teal-500 hover:text-teal-700",
    userName: "text-slate-700",
    userSub: "text-slate-400",
    avatar: "bg-teal-600",
    logout: "text-slate-500 hover:text-red-600",
    mobileActive: "bg-teal-600 text-white",
    mobileInactive: "bg-teal-50 text-teal-500",
  },
  dark: {
    nav: "bg-slate-900 border-slate-800",
    brandText: "text-white",
    pillWrap: "bg-slate-800",
    activePill: "bg-slate-700 text-white",
    inactivePill: "text-slate-400 hover:text-slate-200",
    userName: "text-white",
    userSub: "text-slate-400",
    avatar: "bg-slate-700",
    logout: "text-slate-400 hover:text-red-400",
    mobileActive: "bg-slate-700 text-white",
    mobileInactive: "bg-slate-800 text-slate-400",
  },
};

const ROLE_BRAND_ICON = {
  learner: "🤟",
  instructor: "📚",
  accessibility_trainer: "🧑‍🏫",
  admin: "🛡️",
};

const ROLE_BRAND_SUFFIX = {
  learner: "",
  instructor: "Instructor",
  accessibility_trainer: "Trainer",
  admin: "Admin",
};

export default function Navbar() {
  const { user, role, logout } = useAuth();
  const navigate = useNavigate();

  const config = NAV_BY_ROLE[role] || NAV_BY_ROLE.learner;
  const theme = THEME_CLASSES[config.theme];

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <nav className={`border-b sticky top-0 z-20 shadow-sm ${theme.nav}`}>
      <div className="max-w-7xl mx-auto px-4 sm:px-6">
        <div className="flex items-center justify-between h-16">
          <NavLink to={config.brandTo} className="flex items-center gap-2">
            <span className="text-2xl">{ROLE_BRAND_ICON[role] || "🤟"}</span>
            <span className={`font-bold text-lg ${theme.brandText}`}>
              SignSpeak
              {ROLE_BRAND_SUFFIX[role] && (
                <span className="text-xs font-normal ml-1.5 opacity-60">{ROLE_BRAND_SUFFIX[role]}</span>
              )}
            </span>
          </NavLink>

          <div className={`hidden lg:flex items-center rounded-lg p-1 ${theme.pillWrap}`}>
            {config.links.map((link) => (
              <NavLink
                key={link.to}
                to={link.to}
                end={!!link.end}
                className={({ isActive }) =>
                  `px-3 py-2 text-sm font-semibold rounded-md transition flex items-center gap-1.5 ${
                    isActive ? theme.activePill : theme.inactivePill
                  }`
                }
              >
                <span>{link.icon}</span>
                {link.label}
              </NavLink>
            ))}
          </div>

          <div className="flex items-center gap-3">
            <div className="hidden sm:block text-right">
              <p className={`text-sm font-medium leading-tight ${theme.userName}`}>{user?.full_name}</p>
              <p className={`text-xs leading-tight ${theme.userSub}`}>{user?.email}</p>
            </div>
            <div className={`w-9 h-9 rounded-full text-white flex items-center justify-center font-semibold ${theme.avatar}`}>
              {(user?.full_name || "?").charAt(0).toUpperCase()}
            </div>
            <button onClick={handleLogout} className={`text-sm font-medium transition ${theme.logout}`}>
              Logout
            </button>
          </div>
        </div>

        {/* Mobile nav */}
        <div className="flex lg:hidden overflow-x-auto justify-between pb-2 gap-1">
          {config.links.map((link) => (
            <NavLink
              key={link.to}
              to={link.to}
              end={!!link.end}
              className={({ isActive }) =>
                `flex-1 whitespace-nowrap py-2 px-2 text-xs font-semibold rounded-md transition ${
                  isActive ? theme.mobileActive : theme.mobileInactive
                }`
              }
            >
              {link.icon} {link.label}
            </NavLink>
          ))}
        </div>
      </div>
    </nav>
  );
}
