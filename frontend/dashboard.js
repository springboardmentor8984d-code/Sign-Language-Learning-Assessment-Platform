// NOTE: API_BASE, authToken, currentUser, authorizedFetch, renderSidebar,
// escapeHtml all come from shared.js, loaded before this file.

// ============================================================
// Boot: show the section matching this user's role
// ============================================================
renderSidebar('dashboard.html');
document.getElementById('main-content').classList.remove('hidden');

const ROLE_TO_SECTION = {
    learner: { id: "learner-dashboard", init: loadLearnerDashboard },
    instructor: { id: "instructor-dashboard", init: loadInstructorDashboard },
    accessibility_trainer: { id: "trainer-dashboard", init: loadTrainerDashboard },
    admin: { id: "admin-dashboard", init: loadAdminDashboard },
};

const roleConfig = ROLE_TO_SECTION[currentUser.role];
if (roleConfig) {
    document.getElementById(roleConfig.id).classList.remove('hidden');
    roleConfig.init();
}

// ============================================================
// LEARNER DASHBOARD (stats + insights + report download only —
// course list is on courses.html, certificates on certificates.html)
// ============================================================
async function loadLearnerDashboard() {
    const res = await authorizedFetch(`${API_BASE}/api/v1/dashboard/learner`);
    if (!res.ok) return;
    const dash = (await res.json()).data;

    renderLearnerStats(dash.profile);
    renderInsights(dash.insights);
    setupReportButtons();
}

function renderLearnerStats(profile) {
    document.getElementById('l-stat-sessions').innerText = profile.total_practice_sessions;
    document.getElementById('l-stat-attempts').innerText = profile.total_attempts;

    const letters = Object.keys(profile.alphabet_stats);
    document.getElementById('l-stat-letters').innerText = `${letters.length}/26`;

    let totalCorrect = 0, totalAttempts = 0;
    letters.forEach(l => {
        totalCorrect += profile.alphabet_stats[l].correct;
        totalAttempts += profile.alphabet_stats[l].attempts;
    });
    document.getElementById('l-stat-accuracy').innerText =
        totalAttempts > 0 ? `${Math.round(100 * totalCorrect / totalAttempts)}%` : "—";
}

function renderInsights(insights) {
    const panel = document.getElementById('insights-panel');
    const parts = [];

    if (insights.immediate_revision_required && insights.immediate_revision_required.length > 0) {
        parts.push(`
            <div>
                <p class="text-red-400 font-bold text-xs uppercase mb-1">Needs revision</p>
                <p class="text-slate-300">${insights.immediate_revision_required.join(', ')}</p>
            </div>`);
    }

    const confusedPairs = Object.keys(insights.frequently_confused_pairs || {});
    if (confusedPairs.length > 0) {
        parts.push(`
            <div>
                <p class="text-amber-400 font-bold text-xs uppercase mb-1">Frequently confused</p>
                <p class="text-slate-300">${confusedPairs.join(' &nbsp;•&nbsp; ')}</p>
            </div>`);
    }

    if (insights.low_confidence_alphabets && insights.low_confidence_alphabets.length > 0) {
        const items = insights.low_confidence_alphabets.map(x => `${x.letter} (${Math.round(x.avg_confidence * 100)}%)`);
        parts.push(`
            <div>
                <p class="text-blue-400 font-bold text-xs uppercase mb-1">Low AI confidence</p>
                <p class="text-slate-300">${items.join(', ')}</p>
            </div>`);
    }

    panel.innerHTML = parts.length > 0
        ? parts.join('')
        : `<p class="text-slate-500">Practice a few letters and insights will show up here.</p>`;
}

function setupReportButtons() {
    document.querySelectorAll('.report-btn').forEach(btn => {
        btn.addEventListener('click', async () => {
            const fmt = btn.dataset.format;
            const errorEl = document.getElementById('report-error');
            errorEl.classList.add('hidden');
            btn.disabled = true;

            try {
                const res = await authorizedFetch(`${API_BASE}/api/v1/reports/me?format=${fmt}`);
                if (!res.ok) {
                    const body = await res.json().catch(() => ({}));
                    errorEl.innerText = body.detail || "Couldn't generate a report yet.";
                    errorEl.classList.remove('hidden');
                    return;
                }
                const blob = await res.blob();
                const url = URL.createObjectURL(blob);
                const a = document.createElement('a');
                a.href = url;
                a.download = `my_sign_language_report.${fmt}`;
                document.body.appendChild(a);
                a.click();
                a.remove();
                URL.revokeObjectURL(url);
            } finally {
                btn.disabled = false;
            }
        });
    });
}

// ============================================================
// INSTRUCTOR DASHBOARD — read-only overview. Course/lesson creation
// lives on courses.html.
// ============================================================
async function loadInstructorDashboard() {
    const res = await authorizedFetch(`${API_BASE}/api/v1/dashboard/instructor`);
    if (!res.ok) return;
    const data = (await res.json()).data;

    const container = document.getElementById('instructor-courses-list');
    if (!data.courses || data.courses.length === 0) {
        container.innerHTML = `<p class="text-slate-500 text-sm">You haven't created a course yet — head to <a href="courses.html" class="text-blue-400 underline">Courses</a>.</p>`;
        return;
    }

    container.innerHTML = data.courses.map(course => `
        <div class="bg-slate-800 rounded-xl border border-slate-700 p-6">
            <p class="font-bold text-lg">${escapeHtml(course.title)}</p>
            <p class="text-xs text-slate-400 mb-3">${course.lesson_count} lesson(s) · ${course.enrolled_count} learner(s) enrolled</p>
            ${course.learners.length > 0 ? `
                <table class="w-full text-sm">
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
            ` : `<p class="text-slate-500 text-sm">No learners enrolled yet.</p>`}
        </div>
    `).join('');
}

// ============================================================
// ACCESSIBILITY TRAINER DASHBOARD
// ============================================================
async function loadTrainerDashboard() {
    const res = await authorizedFetch(`${API_BASE}/api/v1/dashboard/trainer`);
    if (!res.ok) return;
    const data = (await res.json()).data;

    const tbody = document.getElementById('trainer-learners-table');
    if (!data.learners || data.learners.length === 0) {
        tbody.innerHTML = `<tr><td class="p-3 text-slate-500" colspan="4">No learners have started practicing yet.</td></tr>`;
        return;
    }

    tbody.innerHTML = data.learners.map(l => `
        <tr class="border-t border-slate-700/50">
            <td class="p-3">${escapeHtml(l.full_name)}<br><span class="text-xs text-slate-500">${escapeHtml(l.email)}</span></td>
            <td class="p-3">${l.total_practice_sessions}</td>
            <td class="p-3">${l.total_attempts}</td>
            <td class="p-3">${l.letters_needing_revision.length > 0 ? l.letters_needing_revision.join(', ') : '—'}</td>
        </tr>`).join('');
}

// ============================================================
// ADMIN DASHBOARD
// ============================================================
async function loadAdminDashboard() {
    const [dashRes, usersRes] = await Promise.all([
        authorizedFetch(`${API_BASE}/api/v1/dashboard/admin`),
        authorizedFetch(`${API_BASE}/api/v1/auth/users`),
    ]);
    if (!dashRes.ok) return;

    const data = (await dashRes.json()).data;
    document.getElementById('a-stat-users').innerText = data.total_users;
    document.getElementById('a-stat-courses').innerText = data.total_courses;
    document.getElementById('a-stat-attempts').innerText = data.total_assessment_attempts;
    document.getElementById('a-stat-roles').innerHTML = Object.entries(data.users_by_role)
        .map(([role, count]) => `${role.replace('_', ' ')}: <b>${count}</b>`).join('<br>');

    if (usersRes.ok) {
        const users = await usersRes.json(); // raw list, not wrapped
        document.getElementById('admin-users-table').innerHTML = users.map(u => `
            <tr class="border-t border-slate-700/50">
                <td class="p-3">${escapeHtml(u.full_name)}</td>
                <td class="p-3">${escapeHtml(u.email)}</td>
                <td class="p-3"><span class="text-xs bg-slate-700 px-2 py-1 rounded-md uppercase">${u.role.replace('_', ' ')}</span></td>
            </tr>`).join('');
    }
}
