import axios from "axios";

export const API_BASE = process.env.REACT_APP_API_BASE_URL || "http://localhost:8000";

const client = axios.create({
  baseURL: API_BASE,
});

// Attach the JWT (if present) to every outgoing request.
client.interceptors.request.use((config) => {
  const token = localStorage.getItem("slp_token");
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Centralize "session expired" handling: if the backend ever rejects our
// token on an AUTHENTICATED request, clear it so the app falls back to
// the Login screen cleanly. Login/Register endpoints themselves can also
// return 401/409 (wrong password / duplicate email) -- those are normal,
// expected form-validation outcomes, not session expiry, so we must NOT
// wipe local storage or otherwise treat them specially here; they're left
// for the calling component's own try/catch to turn into a friendly
// on-screen message.
const AUTH_ENDPOINTS = ["/api/v1/auth/login", "/api/v1/auth/register", "/api/v1/auth/admin/register"];

client.interceptors.response.use(
  (response) => response,
  (error) => {
    const requestUrl = error?.config?.url || "";
    const isAuthEndpoint = AUTH_ENDPOINTS.some((path) => requestUrl.includes(path));
    if (error?.response?.status === 401 && !isAuthEndpoint) {
      localStorage.removeItem("slp_token");
      localStorage.removeItem("slp_user");
    }
    return Promise.reject(error);
  }
);

export default client;

// --- Convenience wrappers, grouped by domain ---

export const authApi = {
  register: (payload) => client.post("/api/v1/auth/register", payload),
  login: (payload) => client.post("/api/v1/auth/login", payload),
  me: () => client.get("/api/v1/auth/me"),
  adminRegister: (payload) => client.post("/api/v1/auth/admin/register", payload),
  roles: () => client.get("/api/v1/auth/roles"),
};

export const predictApi = {
  predict: (payload) => client.post("/api/v1/predict", payload),
  labels: () => client.get("/api/v1/predict/labels"),
};

export const assessmentApi = {
  startSession: (unit = "alphabet") => client.post("/api/v1/assessment/session/start", { unit }),
  endSession: (sessionId) => client.post(`/api/v1/assessment/session/${sessionId}/end`),
  submitAttempt: (payload) => client.post("/api/v1/assessment/attempt", payload),
  // Real-time pipeline: persist + score one accepted stable-gesture event.
  submitStableAttempt: (payload) => client.post("/api/v1/realtime/attempt", payload),
};

export const realtimeApi = {
  // Shared tuning constants (buffer size, stable-frame threshold, ...) so
  // the frontend never hardcodes a second, possibly-stale copy.
  getConfig: () => client.get("/api/v1/realtime/config"),
  validateFrame: (payload) => client.post("/api/v1/realtime/validate-frame", payload),
};

export const feedbackApi = {
  getFeedback: (payload) => client.post("/api/v1/feedback", payload),
};

export const analyticsApi = {
  summary: () => client.get("/api/v1/analytics/summary"),
  practiceReview: (sessionId) =>
    client.get("/api/v1/analytics/practice-review", {
      params: sessionId ? { session_id: sessionId } : {},
    }),
  recommendations: (topN = 5) =>
    client.get("/api/v1/analytics/recommendations", { params: { top_n: topN } }),
};

export const reportsApi = {
  downloadUrl: (fmt) => `${API_BASE}/api/v1/reports/${fmt}`,
  assessmentReportData: () => client.get("/api/v1/reports/assessment-report/data"),
};

export const courseApi = {
  units: () => client.get("/api/v1/course/units"),
  alphabetItem: (label) => client.get(`/api/v1/course/alphabet/${label}`),
  referenceImageUrl: (label) => `${API_BASE}/api/v1/course/reference-image/${label}`,
};

// --- Assessments (Part 4, 7-10): admin builder + learner taking flow ---
export const assessmentsApi = {
  // Learner
  listPublished: () => client.get("/api/v1/assessments"),
  createSelfAssessment: (payload) => client.post("/api/v1/assessments/self-assessment", payload),
  start: (assessmentId) => client.post(`/api/v1/assessments/${assessmentId}/start`),
  nextQuestion: (attemptId) => client.get(`/api/v1/assessments/attempts/${attemptId}/next-question`),
  answerPicture: (attemptId, payload) =>
    client.post(`/api/v1/assessments/attempts/${attemptId}/answer/picture`, payload),
  answerPractice: (attemptId, payload) =>
    client.post(`/api/v1/assessments/attempts/${attemptId}/answer/practice`, payload),
  complete: (attemptId) => client.post(`/api/v1/assessments/attempts/${attemptId}/complete`),
  result: (attemptId) => client.get(`/api/v1/assessments/attempts/${attemptId}/result`),
  history: () => client.get("/api/v1/assessments/attempts/history"),

  // Admin builder
  adminList: () => client.get("/api/v1/assessments/admin"),
  adminGet: (id) => client.get(`/api/v1/assessments/admin/${id}`),
  createPractice: (payload) => client.post("/api/v1/assessments/admin/practice", payload),
  createPicture: (payload) => client.post("/api/v1/assessments/admin/picture", payload),
  update: (id, payload) => client.patch(`/api/v1/assessments/admin/${id}`, payload),
  publish: (id) => client.post(`/api/v1/assessments/admin/${id}/publish`),
  unpublish: (id) => client.post(`/api/v1/assessments/admin/${id}/unpublish`),
  remove: (id) => client.delete(`/api/v1/assessments/admin/${id}`),
  results: (id) => client.get(`/api/v1/assessments/admin/${id}/results`),
};

export const certificatesApi = {
  list: () => client.get("/api/v1/certificates"),
  get: (id) => client.get(`/api/v1/certificates/${id}`),
};

export const adminApi = {
  overview: () => client.get("/api/v1/admin/overview"),
  users: (search) => client.get("/api/v1/admin/users", { params: search ? { search } : {} }),
  charts: () => client.get("/api/v1/admin/charts"),
};

export const instructorApi = {
  overview: () => client.get("/api/v1/instructor/overview"),
  courses: () => client.get("/api/v1/instructor/courses"),
  createCourse: (payload) => client.post("/api/v1/instructor/courses", payload),
  getCourse: (id) => client.get(`/api/v1/instructor/courses/${id}`),
  updateCourse: (id, payload) => client.patch(`/api/v1/instructor/courses/${id}`, payload),
  deleteCourse: (id) => client.delete(`/api/v1/instructor/courses/${id}`),
  addLesson: (courseId, payload) => client.post(`/api/v1/instructor/courses/${courseId}/lessons`, payload),
  updateLesson: (lessonId, payload) => client.patch(`/api/v1/instructor/lessons/${lessonId}`, payload),
  deleteLesson: (lessonId) => client.delete(`/api/v1/instructor/lessons/${lessonId}`),
  learners: () => client.get("/api/v1/instructor/learners"),
};

export const trainerApi = {
  overview: () => client.get("/api/v1/trainer/overview"),
  learners: (search) => client.get("/api/v1/trainer/learners", { params: search ? { search } : {} }),
  learnerProfile: (learnerId) => client.get(`/api/v1/trainer/learners/${learnerId}`),
  addNote: (learnerId, message) => client.post(`/api/v1/trainer/learners/${learnerId}/notes`, { message }),
};
