import { useEffect, useState } from "react";
import { api } from "../api.js";
import { useAuth } from "../context/AuthContext.jsx";

const LEARNER_NAV_ITEMS = [
  { key: "dashboard", label: "Dashboard" },
  { key: "courses", label: "Courses" },
  { key: "practice", label: "Practice" },
  { key: "assessment", label: "Assessment" },
  { key: "certificates", label: "Certificates" },
  { key: "progress", label: "Progress" },
];

// Sprint 4 / Phase 20-22: nav items are assembled per-role, and clicking
// one only ever switches local `view` state - the actual authorization
// for anything these views fetch happens on the backend regardless of
// what's shown here (see app/services/auth_dependency.py).
// Sprint 4 / Phase 20-22, extended Sprint 7 / Phase 2: nav items are
// assembled per-role, and clicking one only ever switches local `view`
// state - the actual authorization for anything these views fetch
// happens on the backend regardless of what's shown here (see
// app/services/auth_dependency.py).
const INSTRUCTOR_NAV_ITEM = { key: "instructor-dashboard", label: "Dashboard" };
const TRAINER_NAV_ITEM = { key: "trainer-dashboard", label: "Dashboard" };
const ADMIN_NAV_ITEM = { key: "admin-dashboard", label: "Admin" };

export default function Sidebar({ view, setView, user }) {
  const { logout, logoutAll } = useAuth();
  const [healthy, setHealthy] = useState(null); // null = checking, true/false after

  useEffect(() => {
    let cancelled = false;
    api("/health")
      .then(() => !cancelled && setHealthy(true))
      .catch(() => !cancelled && setHealthy(false));
    return () => {
      cancelled = true;
    };
  }, []);

  // Phase 2: navigation reflects the current role - a learner never
  // sees staff/admin entries, and staff/admin see their own dashboard
  // instead of the learner's Courses/Practice flow (they're not
  // learning content themselves in this role).
  let navItems;
  if (user.role === "administrator") {
    navItems = [ADMIN_NAV_ITEM];
  } else if (user.role === "instructor") {
    navItems = [INSTRUCTOR_NAV_ITEM];
  } else if (user.role === "accessibility_trainer") {
    navItems = [TRAINER_NAV_ITEM];
  } else {
    navItems = [...LEARNER_NAV_ITEMS];
  }

  return (
    <aside className="sidebar">
      <div className="brand">
        <span className="brand-mark">◈</span>
        <span className="brand-name">SignPath</span>
      </div>
      <p className="brand-tagline">Learn sign language, one gesture at a time</p>

      <div className="user-chip">
        <div>
          <div className="user-name">{user.name}</div>
          <div className="user-email">{user.email}</div>
          <div className="user-role" style={{ fontSize: 11, opacity: 0.7, textTransform: "capitalize" }}>
            {user.role.replace("_", " ")}
          </div>
        </div>
        <button className="logout-btn" onClick={logout} title="Log out of this device">
          Log out
        </button>
      </div>

      <nav className="nav">
        {navItems.map((item) => (
          <button
            key={item.key}
            className={"nav-item" + (view === item.key ? " active" : "")}
            onClick={() => setView(item.key)}
          >
            {item.label}
          </button>
        ))}
      </nav>

      <div className="sidebar-foot">
        <span className={"dot" + (healthy === null ? "" : healthy ? " up" : " down")} />
        <span>
          {healthy === null ? "Checking backend…" : healthy ? "Backend connected" : "Backend unreachable"}
        </span>
      </div>
      <button className="link-btn" style={{ marginTop: 8 }} onClick={logoutAll}>
        Log out of all devices
      </button>
    </aside>
  );
}
