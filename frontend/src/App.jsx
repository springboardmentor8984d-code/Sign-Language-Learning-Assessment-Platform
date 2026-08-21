import { useState } from "react";
import Sidebar from "./components/Sidebar.jsx";
import Dashboard from "./components/Dashboard.jsx";
import Courses from "./components/Courses.jsx";
import Practice from "./components/Practice.jsx";
import Progress from "./components/Progress.jsx";
import Assessment from "./components/Assessment.jsx";
import Certificates from "./components/Certificates.jsx";
import CertificateVerify from "./components/CertificateVerify.jsx";
import Login from "./components/Login.jsx";
import Register from "./components/Register.jsx";
import RequireRole from "./components/RequireRole.jsx";
import InstructorDashboard from "./components/InstructorDashboard.jsx";
import TrainerDashboard from "./components/TrainerDashboard.jsx";
import AdminDashboard from "./components/AdminDashboard.jsx";
import Toast, { useToast } from "./components/Toast.jsx";
import { useAuth } from "./context/AuthContext.jsx";

// Sprint 8 / Phase 27, 32: the ONE public, unauthenticated route in
// the app - certificate verification must work for anyone with the
// link/QR code, including someone who isn't logged in (or isn't a
// SignPath user at all). Checked before useAuth()'s session logic
// runs at all, so it never waits on / depends on a login state.
// No router library was introduced for this (Courses.jsx's own
// comment already documents that this app uses plain view-state
// navigation, not URL routing) - this is a minimal, additive
// exception for exactly one path pattern.
function matchVerifyCertificateRoute() {
  const match = window.location.pathname.match(/^\/verify-certificate\/([^/]+)\/?$/);
  return match ? decodeURIComponent(match[1]) : null;
}

export default function App() {
  const verifyCode = matchVerifyCertificateRoute();
  if (verifyCode) {
    return <CertificateVerify code={verifyCode} />;
  }

  return <AuthenticatedApp />;
}

function AuthenticatedApp() {
  const { user, checkingSession } = useAuth();
  const [authScreen, setAuthScreen] = useState("login"); // "login" | "register"

  const [view, setView] = useState(() => {
    if (user?.role === "administrator") return "admin-dashboard";
    if (user?.role === "instructor") return "instructor-dashboard";
    if (user?.role === "accessibility_trainer") return "trainer-dashboard";
    return "dashboard";
  });
  const [preselectedLessonId, setPreselectedLessonId] = useState(null);
  const { toast, showToast } = useToast();

  function goToPractice(lessonId) {
    setPreselectedLessonId(lessonId);
    setView("practice");
  }

  if (checkingSession) {
    return (
      <div className="auth-shell">
        <p style={{ color: "var(--parchment)" }}>Loading…</p>
      </div>
    );
  }

  if (!user) {
    return authScreen === "login" ? (
      <Login goToRegister={() => setAuthScreen("register")} />
    ) : (
      <Register goToLogin={() => setAuthScreen("login")} />
    );
  }

  return (
    <div className="shell">
      <Sidebar view={view} setView={setView} user={user} />
      <main className="content">
        {view === "dashboard" && <Dashboard goToPractice={goToPractice} showToast={showToast} />}
        {view === "courses" && <Courses goToPractice={goToPractice} showToast={showToast} />}
        {view === "practice" && (
          <Practice
            preselectedLessonId={preselectedLessonId}
            clearPreselected={() => setPreselectedLessonId(null)}
            showToast={showToast}
          />
        )}
        {view === "assessment" && (
          <Assessment goToCertificates={() => setView("certificates")} showToast={showToast} />
        )}
        {view === "certificates" && <Certificates showToast={showToast} />}
        {view === "progress" && <Progress showToast={showToast} />}

        {/* Sprint 4 / Phase 22, extended Sprint 7: role-gated views. The
            RequireRole check here is a UX convenience only - every
            request these views make is independently re-authorized by
            the backend RBAC + object-level dependencies (see
            app/services/auth_dependency.py). */}
        {view === "instructor-dashboard" && (
          <RequireRole allowed={["instructor"]}>
            <InstructorDashboard showToast={showToast} />
          </RequireRole>
        )}
        {view === "trainer-dashboard" && (
          <RequireRole allowed={["accessibility_trainer"]}>
            <TrainerDashboard showToast={showToast} />
          </RequireRole>
        )}
        {view === "admin-dashboard" && (
          <RequireRole allowed={["administrator"]}>
            <AdminDashboard showToast={showToast} />
          </RequireRole>
        )}
      </main>
      <Toast toast={toast} />
    </div>
  );
}
