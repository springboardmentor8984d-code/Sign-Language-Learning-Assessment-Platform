import { Routes, Route } from "react-router-dom";

// PUBLIC PAGES
import Login from "../pages/Login";
import Register from "../pages/Register";
import Unauthorized from "../pages/Unauthorized";

// MAIN LEARNER PAGES
import Dashboard from "../pages/Dashboard";
import Lessons from "../pages/Lessons";
import LessonDetails from "../pages/LessonDetails";
import Practice from "../pages/Practice";
import PracticeSetup from "../pages/PracticeSetup";
import LivePractice from "../pages/LivePractice";
import Profile from "../pages/Profile";
import Progress from "../pages/Progress";
import Reports from "../pages/Reports";
import Settings from "../pages/Settings";

// NEW COURSE, ASSESSMENT & CERTIFICATE PAGES
import Courses from "../pages/Courses";
import CourseDetail from "../pages/CourseDetail";
import MyCourses from "../pages/MyCourses";
import Assessments from "../pages/Assessments";
import AssessmentExam from "../pages/AssessmentExam";
import AssessmentResult from "../pages/AssessmentResult";
import Certificates from "../pages/Certificates";

// INSTRUCTOR PAGES
import InstructorDashboard from "../pages/InstructorDashboard";
import InstructorCourses from "../pages/InstructorCourses";
import CourseEditor from "../pages/CourseEditor";
import InstructorLearners from "../pages/InstructorLearners";

// TRAINER PAGES
import TrainerDashboard from "../pages/TrainerDashboard";
import TrainerLearners from "../pages/TrainerLearners";

// ADMIN PAGES
import AdminDashboard from "../pages/AdminDashboard";
import AdminUsers from "../pages/AdminUsers";
import AdminCourses from "../pages/AdminCourses";
import AdminCertificates from "../pages/AdminCertificates";
import AdminReports from "../pages/AdminReports";

// SECURITY
import ProtectedRoute from "../components/ProtectedRoute";

function AppRoutes() {
    return (
        <Routes>
            {/* PUBLIC ROUTES */}
            <Route path="/" element={<Login />} />
            <Route path="/login" element={<Login />} />
            <Route path="/register" element={<Register />} />
            <Route path="/unauthorized" element={<Unauthorized />} />

            {/* LEARNER ROUTES */}
            <Route path="/dashboard" element={<ProtectedRoute><Dashboard /></ProtectedRoute>} />
            <Route path="/lessons" element={<ProtectedRoute><Lessons /></ProtectedRoute>} />
            <Route path="/lessons/:id" element={<ProtectedRoute><LessonDetails /></ProtectedRoute>} />
            <Route path="/practice" element={<ProtectedRoute><Practice /></ProtectedRoute>} />
            <Route path="/practice-setup" element={<ProtectedRoute><PracticeSetup /></ProtectedRoute>} />
            <Route path="/live-practice" element={<ProtectedRoute><LivePractice /></ProtectedRoute>} />
            <Route path="/practice/live" element={<ProtectedRoute><LivePractice /></ProtectedRoute>} />
            <Route path="/profile" element={<ProtectedRoute><Profile /></ProtectedRoute>} />
            <Route path="/progress" element={<ProtectedRoute><Progress /></ProtectedRoute>} />
            <Route path="/reports" element={<ProtectedRoute><Reports /></ProtectedRoute>} />
            <Route path="/settings" element={<ProtectedRoute><Settings /></ProtectedRoute>} />

            {/* COURSES, ASSESSMENTS & CERTIFICATES */}
            <Route path="/courses" element={<ProtectedRoute><Courses /></ProtectedRoute>} />
            <Route path="/courses/:id" element={<ProtectedRoute><CourseDetail /></ProtectedRoute>} />
            <Route path="/my-courses" element={<ProtectedRoute allowedRoles={["LEARNER", "ADMIN"]}><MyCourses /></ProtectedRoute>} />
            <Route path="/assessments" element={<ProtectedRoute allowedRoles={["LEARNER", "ADMIN"]}><Assessments /></ProtectedRoute>} />
            <Route path="/assessments/:id/exam" element={<ProtectedRoute allowedRoles={["LEARNER", "ADMIN"]}><AssessmentExam /></ProtectedRoute>} />
            <Route path="/assessments/:id/result" element={<ProtectedRoute allowedRoles={["LEARNER", "ADMIN"]}><AssessmentResult /></ProtectedRoute>} />
            <Route path="/certificates" element={<ProtectedRoute><Certificates /></ProtectedRoute>} />

            {/* INSTRUCTOR ROUTES */}
            <Route path="/instructor/dashboard" element={<ProtectedRoute allowedRoles={["INSTRUCTOR", "ADMIN"]}><InstructorDashboard /></ProtectedRoute>} />
            <Route path="/instructor/courses" element={<ProtectedRoute allowedRoles={["INSTRUCTOR", "ADMIN"]}><InstructorCourses /></ProtectedRoute>} />
            <Route path="/instructor/courses/:id/edit" element={<ProtectedRoute allowedRoles={["INSTRUCTOR", "ADMIN"]}><CourseEditor /></ProtectedRoute>} />
            <Route path="/instructor/learners" element={<ProtectedRoute allowedRoles={["INSTRUCTOR", "ADMIN"]}><InstructorLearners /></ProtectedRoute>} />

            {/* ACCESSIBILITY TRAINER ROUTES */}
            <Route path="/trainer/dashboard" element={<ProtectedRoute allowedRoles={["ACCESSIBILITY_TRAINER", "ADMIN"]}><TrainerDashboard /></ProtectedRoute>} />
            <Route path="/trainer/learners" element={<ProtectedRoute allowedRoles={["ACCESSIBILITY_TRAINER", "ADMIN"]}><TrainerLearners /></ProtectedRoute>} />

            {/* ADMIN ROUTES */}
            <Route path="/admin/dashboard" element={<ProtectedRoute allowedRoles={["ADMIN"]}><AdminDashboard /></ProtectedRoute>} />
            <Route path="/admin/users" element={<ProtectedRoute allowedRoles={["ADMIN"]}><AdminUsers /></ProtectedRoute>} />
            <Route path="/admin/courses" element={<ProtectedRoute allowedRoles={["ADMIN"]}><AdminCourses /></ProtectedRoute>} />
            <Route path="/admin/certificates" element={<ProtectedRoute allowedRoles={["ADMIN"]}><AdminCertificates /></ProtectedRoute>} />
            <Route path="/admin/reports" element={<ProtectedRoute allowedRoles={["ADMIN"]}><AdminReports /></ProtectedRoute>} />
        </Routes>
    );
}

export default AppRoutes;