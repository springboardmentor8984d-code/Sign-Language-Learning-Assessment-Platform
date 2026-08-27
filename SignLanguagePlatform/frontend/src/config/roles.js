/**
 * Single source of truth for the four platform roles, shared by the
 * Login page, Register page, and Navbar so the tiles/labels/icons/colors
 * never drift out of sync between screens.
 */
export const ROLES = [
  {
    value: "learner",
    label: "Learner",
    icon: "🤟",
    description: "Learn ASL, practice signs, take assessments, earn certificates.",
    dashboardPath: "/dashboard",
    accent: "brand",
  },
  {
    value: "instructor",
    label: "Instructor",
    icon: "📚",
    description: "Create courses & lessons, build quizzes, track learner performance.",
    dashboardPath: "/instructor",
    accent: "indigo",
  },
  {
    value: "accessibility_trainer",
    label: "Accessibility Trainer",
    icon: "🧑‍🏫",
    description: "Monitor learner engagement, review skills, give personalized guidance.",
    dashboardPath: "/trainer",
    accent: "teal",
  },
  {
    value: "admin",
    label: "Admin",
    icon: "🛡️",
    description: "Manage users, assessments, and platform-wide analytics.",
    dashboardPath: "/admin",
    accent: "slate",
  },
];

export function roleByValue(value) {
  return ROLES.find((r) => r.value === value) || ROLES[0];
}

export function dashboardPathForRole(role) {
  return roleByValue(role).dashboardPath;
}

// Tailwind-safe class maps (Tailwind can't see dynamically-built class
// strings at build time, so every combination is spelled out here).
export const ACCENT_CLASSES = {
  brand: {
    ring: "ring-brand-500 border-brand-500 bg-brand-50",
    text: "text-brand-700",
    dot: "bg-brand-600",
  },
  indigo: {
    ring: "ring-indigo-500 border-indigo-500 bg-indigo-50",
    text: "text-indigo-700",
    dot: "bg-indigo-600",
  },
  teal: {
    ring: "ring-teal-500 border-teal-500 bg-teal-50",
    text: "text-teal-700",
    dot: "bg-teal-600",
  },
  slate: {
    ring: "ring-slate-500 border-slate-500 bg-slate-50",
    text: "text-slate-700",
    dot: "bg-slate-600",
  },
};
