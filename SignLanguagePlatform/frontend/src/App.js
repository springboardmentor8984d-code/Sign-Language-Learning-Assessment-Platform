import React from "react";
import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { AuthProvider, useAuth } from "./context/AuthContext";
import { dashboardPathForRole } from "./config/roles";
import ErrorBoundary from "./components/ErrorBoundary";
import Navbar from "./components/Navbar";
import Login from "./components/Login";
import Register from "./components/Register";
import Dashboard from "./pages/Dashboard";
import CoursePage from "./pages/CoursePage";
import PracticeScreen from "./pages/PracticeScreen";
import PracticeReview from "./pages/PracticeReview";
import AnalyticsDashboard from "./pages/AnalyticsDashboard";
import ReportsPage from "./pages/ReportsPage";
import SettingsPage from "./pages/SettingsPage";
import LiveCameraTab from "./components/LiveCameraTab";
import AssessmentList from "./pages/AssessmentList";
import AssessmentRunner from "./pages/AssessmentRunner";
import AssessmentResult from "./pages/AssessmentResult";
import Certificates from "./pages/Certificates";
import AdminDashboard from "./pages/admin/AdminDashboard";
import AdminUsers from "./pages/admin/AdminUsers";
import AdminAssessments from "./pages/admin/AdminAssessments";
import AdminAnalytics from "./pages/admin/AdminAnalytics";
import InstructorDashboard from "./pages/instructor/InstructorDashboard";
import InstructorCourses from "./pages/instructor/InstructorCourses";
import InstructorLearners from "./pages/instructor/InstructorLearners";
import TrainerDashboard from "./pages/trainer/TrainerDashboard";
import TrainerLearners from "./pages/trainer/TrainerLearners";
import TrainerLearnerProfile from "./pages/trainer/TrainerLearnerProfile";

/** Generic role-gated layout: any role in `allow` may view; everyone else
 * (including unauthenticated visitors) is redirected -- unauthenticated
 * visitors to /login, authenticated-but-wrong-role visitors to THEIR OWN
 * dashboard rather than a blank/forbidden page. The backend independently
 * enforces the same role checks on every API call (see require_roles in
 * deps.py) -- this is a UX nicety, not the real security boundary. */
function RoleProtectedLayout({ allow, children }) {
  const { isAuthenticated, initializing, role } = useAuth();

  if (initializing) return null; // avoid a login flash while reading localStorage
  if (!isAuthenticated) return <Navigate to="/login" replace />;
  if (!allow.includes(role)) return <Navigate to={dashboardPathForRole(role)} replace />;

  return (
    <div className="min-h-screen bg-slate-50">
      <Navbar />
      {children}
    </div>
  );
}

function PublicOnlyRoute({ children }) {
  const { isAuthenticated, initializing, role } = useAuth();
  if (initializing) return null;
  if (isAuthenticated) return <Navigate to={dashboardPathForRole(role)} replace />;
  return children;
}

function RootRedirect() {
  const { isAuthenticated, initializing, role } = useAuth();
  if (initializing) return null;
  return <Navigate to={isAuthenticated ? dashboardPathForRole(role) : "/login"} replace />;
}

function AppRoutes() {
  return (
    <Routes>
      <Route
        path="/login"
        element={
          <PublicOnlyRoute>
            <Login />
          </PublicOnlyRoute>
        }
      />
      <Route
        path="/register"
        element={
          <PublicOnlyRoute>
            <Register />
          </PublicOnlyRoute>
        }
      />
      {/* Legacy link support -- the dedicated admin-register page was
          folded into the unified Register page's role tiles. */}
      <Route path="/admin/register" element={<Navigate to="/register" replace />} />

      {/* --- Learner --- */}
      <Route path="/dashboard" element={<RoleProtectedLayout allow={["learner"]}><Dashboard /></RoleProtectedLayout>} />
      <Route path="/course" element={<RoleProtectedLayout allow={["learner"]}><CoursePage /></RoleProtectedLayout>} />
      <Route path="/practice" element={<RoleProtectedLayout allow={["learner"]}><PracticeScreen /></RoleProtectedLayout>} />
      <Route path="/practice-review" element={<RoleProtectedLayout allow={["learner"]}><PracticeReview /></RoleProtectedLayout>} />
      <Route path="/assessments" element={<RoleProtectedLayout allow={["learner"]}><AssessmentList /></RoleProtectedLayout>} />
      <Route path="/assessments/take/:assessmentId" element={<RoleProtectedLayout allow={["learner"]}><AssessmentRunner /></RoleProtectedLayout>} />
      <Route path="/assessments/result/:attemptId" element={<RoleProtectedLayout allow={["learner"]}><AssessmentResult /></RoleProtectedLayout>} />
      <Route path="/certificates" element={<RoleProtectedLayout allow={["learner"]}><Certificates /></RoleProtectedLayout>} />
      <Route path="/analytics" element={<RoleProtectedLayout allow={["learner"]}><AnalyticsDashboard /></RoleProtectedLayout>} />
      <Route path="/reports" element={<RoleProtectedLayout allow={["learner"]}><ReportsPage /></RoleProtectedLayout>} />
      <Route path="/settings" element={<RoleProtectedLayout allow={["learner"]}><SettingsPage /></RoleProtectedLayout>} />
      <Route path="/live-camera" element={<RoleProtectedLayout allow={["learner"]}><LiveCameraTab /></RoleProtectedLayout>} />

      {/* --- Instructor --- */}
      <Route path="/instructor" element={<RoleProtectedLayout allow={["instructor"]}><InstructorDashboard /></RoleProtectedLayout>} />
      <Route path="/instructor/courses" element={<RoleProtectedLayout allow={["instructor"]}><InstructorCourses /></RoleProtectedLayout>} />
      <Route path="/instructor/learners" element={<RoleProtectedLayout allow={["instructor"]}><InstructorLearners /></RoleProtectedLayout>} />
      {/* Quiz/practice-assessment creation reuses the same builder as
          Admin -- the backend already accepts the Instructor role and
          scopes results/listing to assessments the instructor authored. */}
      <Route path="/instructor/assessments" element={<RoleProtectedLayout allow={["instructor"]}><AdminAssessments /></RoleProtectedLayout>} />

      {/* --- Accessibility Trainer --- */}
      <Route path="/trainer" element={<RoleProtectedLayout allow={["accessibility_trainer"]}><TrainerDashboard /></RoleProtectedLayout>} />
      <Route path="/trainer/learners" element={<RoleProtectedLayout allow={["accessibility_trainer"]}><TrainerLearners /></RoleProtectedLayout>} />
      <Route path="/trainer/learners/:learnerId" element={<RoleProtectedLayout allow={["accessibility_trainer"]}><TrainerLearnerProfile /></RoleProtectedLayout>} />

      {/* --- Admin --- */}
      <Route path="/admin" element={<RoleProtectedLayout allow={["admin"]}><AdminDashboard /></RoleProtectedLayout>} />
      <Route path="/admin/users" element={<RoleProtectedLayout allow={["admin"]}><AdminUsers /></RoleProtectedLayout>} />
      <Route path="/admin/assessments" element={<RoleProtectedLayout allow={["admin"]}><AdminAssessments /></RoleProtectedLayout>} />
      <Route path="/admin/analytics" element={<RoleProtectedLayout allow={["admin"]}><AdminAnalytics /></RoleProtectedLayout>} />

      <Route path="/" element={<RootRedirect />} />
      <Route path="*" element={<RootRedirect />} />
    </Routes>
  );
}

export default function App() {
  return (
    <ErrorBoundary>
      <BrowserRouter>
        <AuthProvider>
          <AppRoutes />
        </AuthProvider>
      </BrowserRouter>
    </ErrorBoundary>
  );
}
