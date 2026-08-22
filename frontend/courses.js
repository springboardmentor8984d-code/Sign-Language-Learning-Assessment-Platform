// NOTE: API_BASE, authToken, currentUser, authorizedFetch, renderSidebar,
// escapeHtml all come from shared.js, loaded before this file.

const CATEGORY_LABELS = {
    beginner_sign_language: "Beginner Sign Language",
    intermediate_sign_language: "Intermediate Sign Language",
    advanced_sign_language: "Advanced Sign Language",
    everyday_communication: "Everyday Communication",
    educational_vocabulary: "Educational Vocabulary",
    professional_communication: "Professional Communication",
};

renderSidebar('courses.html');

if (currentUser.role === 'learner') {
    document.getElementById('learner-courses').classList.remove('hidden');
    loadLearnerCourses();
} else if (currentUser.role === 'instructor') {
    document.getElementById('instructor-courses').classList.remove('hidden');
    loadInstructorCourses();
} else {
    // Admin / accessibility_trainer have no course-management view — this
    // page shouldn't be reachable via the sidebar for them, but if visited
    // directly, redirect to the dashboard instead of showing a blank page.
    window.location.href = "dashboard.html";
}

// ============================================================
// LEARNER: browse / enroll / continue
// ============================================================
async function loadLearnerCourses() {
    const [dashRes, coursesRes] = await Promise.all([
        authorizedFetch(`${API_BASE}/api/v1/dashboard/learner`),
        authorizedFetch(`${API_BASE}/api/v1/courses`),
    ]);
    if (!dashRes.ok) return;

    const dash = (await dashRes.json()).data;
    const allCourses = coursesRes.ok ? await coursesRes.json() : [];

    renderMyCourses(dash.courses);
    renderBrowseCourses(allCourses, dash.courses.map(c => c.course_id));
}

function renderMyCourses(courses) {
    const container = document.getElementById('my-courses-list');
    if (!courses || courses.length === 0) {
        container.innerHTML = `<p class="text-slate-500 text-sm">You haven't enrolled in a course yet — browse below.</p>`;
        return;
    }

    container.innerHTML = courses.map(course => {
        const nextLesson = (course.lessons || []).find(l => l.percent_complete < 100);
        const continueBtn = course.lessons.length === 0
            ? `<span class="text-xs text-slate-500">No lessons yet</span>`
            : nextLesson
                ? `<a href="practice.html?course_id=${course.course_id}&lesson_id=${nextLesson.lesson_id}" class="text-xs bg-blue-600 hover:bg-blue-700 px-3 py-1.5 rounded-md font-bold transition-colors">Continue</a>`
                : `<span class="text-xs bg-emerald-600/20 text-emerald-400 px-3 py-1.5 rounded-md font-bold">✓ Complete</span>`;

        return `
            <div class="border border-slate-700 rounded-lg p-4">
                <div class="flex justify-between items-start gap-3">
                    <div>
                        <p class="font-bold">${escapeHtml(course.title)}</p>
                        <p class="text-xs text-slate-400">${CATEGORY_LABELS[course.category] || course.category}</p>
                    </div>
                    ${continueBtn}
                </div>
                <div class="mt-3 bg-slate-900 rounded-full h-2 overflow-hidden">
                    <div class="bg-gradient-to-r from-blue-500 to-emerald-500 h-full" style="width: ${course.overall_percent_complete}%"></div>
                </div>
                <p class="text-xs text-slate-500 mt-1">${course.overall_percent_complete}% complete</p>
            </div>`;
    }).join('');
}

function renderBrowseCourses(allCourses, enrolledIds) {
    const container = document.getElementById('browse-courses-list');
    const notEnrolled = allCourses.filter(c => !enrolledIds.includes(c.id));

    if (notEnrolled.length === 0) {
        container.innerHTML = `<p class="text-slate-500 text-sm col-span-full">No new courses to browse right now.</p>`;
        return;
    }

    container.innerHTML = notEnrolled.map(course => `
        <div class="border border-slate-700 rounded-lg p-4 flex justify-between items-center gap-3">
            <div>
                <p class="font-bold">${escapeHtml(course.title)}</p>
                <p class="text-xs text-slate-400">${CATEGORY_LABELS[course.category] || course.category} · ${course.lessons.length} lesson(s)</p>
            </div>
            <button class="enroll-btn text-xs bg-emerald-600 hover:bg-emerald-700 px-3 py-1.5 rounded-md font-bold transition-colors" data-course-id="${course.id}">Enroll</button>
        </div>`).join('');

    container.querySelectorAll('.enroll-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            btn.disabled = true;
            btn.innerText = "…";
            const res = await authorizedFetch(`${API_BASE}/api/v1/courses/${btn.dataset.courseId}/enroll`, { method: "POST" });
            if (res.ok) {
                await loadLearnerCourses();
            } else {
                btn.disabled = false;
                btn.innerText = "Enroll";
            }
        });
    });
}

// ============================================================
// INSTRUCTOR: create / manage
// ============================================================
async function loadInstructorCourses() {
    const res = await authorizedFetch(`${API_BASE}/api/v1/dashboard/instructor`);
    if (!res.ok) return;
    const data = (await res.json()).data;
    renderInstructorCourses(data.courses);
}

function renderInstructorCourses(courses) {
    const container = document.getElementById('instructor-courses-list');
    if (!courses || courses.length === 0) {
        container.innerHTML = `<p class="text-slate-500 text-sm">You haven't created a course yet — use "+ New Course" above.</p>`;
        return;
    }

    container.innerHTML = courses.map(course => `
        <div class="bg-slate-800 rounded-xl border border-slate-700 p-6">
            <div class="flex justify-between items-start">
                <div>
                    <p class="font-bold text-lg">${escapeHtml(course.title)}</p>
                    <p class="text-xs text-slate-400">${course.lesson_count} lesson(s) · ${course.enrolled_count} learner(s) enrolled</p>
                </div>
                <button class="add-lesson-toggle text-xs bg-slate-700 hover:bg-slate-600 px-3 py-1.5 rounded-md font-bold transition-colors" data-course-id="${course.course_id}">+ Add Lesson</button>
            </div>

            <form class="add-lesson-form hidden mt-4 space-y-2 border-t border-slate-700 pt-4" data-course-id="${course.course_id}">
                <input required placeholder="Lesson title (e.g. 'Letters A–E')" class="lesson-title w-full bg-slate-900 border border-slate-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500">
                <input required placeholder="Target letters, comma-separated (e.g. A,B,C,D,E)" class="lesson-letters w-full bg-slate-900 border border-slate-600 rounded-lg px-3 py-2 text-sm text-white focus:outline-none focus:border-blue-500">
                <button type="submit" class="bg-emerald-600 hover:bg-emerald-700 px-3 py-1.5 rounded-md text-xs font-bold transition-colors">Save Lesson</button>
                <p class="lesson-error hidden text-red-400 text-xs"></p>
            </form>

            ${course.learners.length > 0 ? `
                <table class="w-full text-sm mt-4">
                    <thead class="text-slate-400 text-left text-xs uppercase">
                        <tr><th class="py-1">Learner</th><th class="py-1">Progress</th></tr>
                    </thead>
                    <tbody>
                        ${course.learners.map(l => `
                            <tr class="border-t border-slate-700/50">
                                <td class="py-2">${escapeHtml(l.full_name)} <span class="text-slate-500 text-xs">${escapeHtml(l.email)}</span></td>
                                <td class="py-2">${l.overall_percent_complete}%</td>
                            </tr>`).join('')}
                    </tbody>
                </table>
            ` : `<p class="text-slate-500 text-sm mt-4">No learners enrolled yet.</p>`}
        </div>
    `).join('');

    container.querySelectorAll('.add-lesson-toggle').forEach(btn => {
        btn.addEventListener('click', () => {
            const form = container.querySelector(`.add-lesson-form[data-course-id="${btn.dataset.courseId}"]`);
            form.classList.toggle('hidden');
        });
    });

    container.querySelectorAll('.add-lesson-form').forEach(form => {
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            const courseId = form.dataset.courseId;
            const errorEl = form.querySelector('.lesson-error');
            errorEl.classList.add('hidden');

            const payload = {
                title: form.querySelector('.lesson-title').value,
                target_letters: form.querySelector('.lesson-letters').value,
                order_index: 0,
            };

            const res = await authorizedFetch(`${API_BASE}/api/v1/courses/${courseId}/lessons`, {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify(payload),
            });

            if (res.ok) {
                await loadInstructorCourses();
            } else {
                const body = await res.json().catch(() => ({}));
                errorEl.innerText = Array.isArray(body.detail)
                    ? body.detail.map(d => d.msg).join(' ')
                    : (body.detail || "Couldn't add that lesson.");
                errorEl.classList.remove('hidden');
            }
        });
    });
}

document.getElementById('show-create-course-btn')?.addEventListener('click', () => {
    document.getElementById('create-course-form').classList.remove('hidden');
});
document.getElementById('cancel-create-course-btn')?.addEventListener('click', () => {
    document.getElementById('create-course-form').classList.add('hidden');
});
document.getElementById('create-course-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const errorEl = document.getElementById('create-course-error');
    errorEl.classList.add('hidden');

    const payload = {
        title: document.getElementById('course-title').value,
        description: document.getElementById('course-description').value,
        category: document.getElementById('course-category').value,
    };

    const res = await authorizedFetch(`${API_BASE}/api/v1/courses`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload),
    });

    if (res.ok) {
        document.getElementById('create-course-form').reset();
        document.getElementById('create-course-form').classList.add('hidden');
        await loadInstructorCourses();
    } else {
        const body = await res.json().catch(() => ({}));
        errorEl.innerText = body.detail || "Couldn't create that course.";
        errorEl.classList.remove('hidden');
    }
});
