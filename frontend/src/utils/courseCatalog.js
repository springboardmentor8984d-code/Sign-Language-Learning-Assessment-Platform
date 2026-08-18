export const COURSE_REGISTRY_KEY = 'custom_course_registry';
export const LEGACY_PUBLISHED_KEY = 'custom_published_courses';

export function getCurrentUserId() {
  return Number(localStorage.getItem('user_id') || 1);
}

export function getCurrentUserRole() {
  return localStorage.getItem('user_role') || 'Learner';
}

export function readCourseRegistry() {
  const registry = safeParse(localStorage.getItem(COURSE_REGISTRY_KEY), []);
  const legacyPublished = safeParse(localStorage.getItem(LEGACY_PUBLISHED_KEY), []);
  const merged = [...registry];

  legacyPublished.forEach((course) => {
    if (!merged.some((item) => item.id === course.id || item.title === course.title)) {
      merged.push({
        ...course,
        is_approved: course.is_approved ?? true,
        status: course.status || 'approved'
      });
    }
  });

  return merged;
}

export function saveCourseToRegistry(course) {
  const registry = readCourseRegistry();
  const filtered = registry.filter((item) => item.id !== course.id && item.title !== course.title);
  const next = [course, ...filtered];
  localStorage.setItem(COURSE_REGISTRY_KEY, JSON.stringify(next));

  const approved = next.filter((item) => item.is_approved || item.status === 'approved');
  localStorage.setItem(LEGACY_PUBLISHED_KEY, JSON.stringify(approved));
  return next;
}

export function removeCourseFromRegistry(courseId) {
  const next = readCourseRegistry().filter((course) => course.id !== courseId);
  localStorage.setItem(COURSE_REGISTRY_KEY, JSON.stringify(next));
  localStorage.setItem(LEGACY_PUBLISHED_KEY, JSON.stringify(next.filter((course) => course.is_approved || course.status === 'approved')));
  return next;
}

export function approveCourseInRegistry(courseId) {
  const next = readCourseRegistry().map((course) => (
    course.id === courseId
      ? { ...course, is_approved: true, status: 'approved', approved_at: new Date().toISOString() }
      : course
  ));
  localStorage.setItem(COURSE_REGISTRY_KEY, JSON.stringify(next));
  localStorage.setItem(LEGACY_PUBLISHED_KEY, JSON.stringify(next.filter((course) => course.is_approved || course.status === 'approved')));
  return next;
}

export function getCoursesForRole(role, userId) {
  const registry = readCourseRegistry();
  if (role === 'Learner') {
    return registry.filter((course) => course.is_approved || course.status === 'approved');
  }
  if (role === 'Instructor' || role === 'Trainer' || role === 'Accessibility Trainer') {
    return registry.filter((course) => course.created_by_id === Number(userId));
  }
  return registry;
}

function safeParse(raw, fallback) {
  try {
    return raw ? JSON.parse(raw) : fallback;
  } catch {
    return fallback;
  }
}
