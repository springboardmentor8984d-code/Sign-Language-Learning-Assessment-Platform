// NOTE: API_BASE, authToken, currentUser, authorizedFetch, renderSidebar,
// escapeHtml all come from shared.js, loaded before this file.

renderSidebar('certificates.html');
loadCertificates();

async function loadCertificates() {
    const [certsRes, dashRes] = await Promise.all([
        authorizedFetch(`${API_BASE}/api/v1/certification/my-certificates`),
        authorizedFetch(`${API_BASE}/api/v1/dashboard/learner`),
    ]);

    const certs = certsRes.ok ? await certsRes.json() : [];
    const myCourses = dashRes.ok ? (await dashRes.json()).data.courses : [];

    renderEarnedCertificates(certs, myCourses);
    renderEligibleCourses(certs, myCourses);
}

function renderEarnedCertificates(certs, myCourses) {
    const container = document.getElementById('certificates-list');
    if (!certs || certs.length === 0) {
        container.innerHTML = `<p class="text-slate-500 text-sm col-span-full">No certificates yet — practice a course to at least 50% to unlock its assessment below.</p>`;
        return;
    }

    container.innerHTML = certs.map(c => {
        const course = myCourses.find(mc => mc.course_id === c.course_id);
        return `
            <div class="border border-emerald-600/40 bg-emerald-600/10 rounded-xl p-5">
                <p class="text-3xl mb-2">🎓</p>
                <p class="font-bold text-emerald-400 text-lg">${escapeHtml(course?.title || 'Course')}</p>
                <p class="text-sm text-slate-300">Score: ${c.score_percent}%</p>
                <p class="text-xs text-slate-500">Issued ${new Date(c.issued_at).toLocaleDateString()}</p>
            </div>`;
    }).join('');
}

function renderEligibleCourses(certs, myCourses) {
    const container = document.getElementById('eligible-courses-list');
    const certCourseIds = new Set(certs.map(c => c.course_id));
    const eligible = myCourses.filter(c => !certCourseIds.has(c.course_id) && c.overall_percent_complete >= 50);
    const notYetReady = myCourses.filter(c => !certCourseIds.has(c.course_id) && c.overall_percent_complete < 50);

    let html = '';
    if (eligible.length > 0) {
        html += eligible.map(c => `
            <div class="border border-slate-700 rounded-lg p-4 flex justify-between items-center">
                <div>
                    <p class="text-sm font-bold">${escapeHtml(c.title)}</p>
                    <p class="text-xs text-slate-500">${c.overall_percent_complete}% practiced</p>
                </div>
                <button class="take-assessment-btn text-xs bg-amber-600 hover:bg-amber-700 px-3 py-1.5 rounded-md font-bold transition-colors" data-course-id="${c.course_id}">Take Assessment</button>
            </div>`).join('');
    }
    if (notYetReady.length > 0) {
        html += notYetReady.map(c => `
            <div class="border border-slate-800 rounded-lg p-4 flex justify-between items-center opacity-60">
                <div>
                    <p class="text-sm font-bold">${escapeHtml(c.title)}</p>
                    <p class="text-xs text-slate-500">${c.overall_percent_complete}% practiced — need 50%</p>
                </div>
                <a href="courses.html" class="text-xs text-blue-400 underline">Keep practicing</a>
            </div>`).join('');
    }

    container.innerHTML = html || `<p class="text-slate-500 text-sm">Enroll in a course to get started.</p>`;

    container.querySelectorAll('.take-assessment-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            window.location.href = `assessment.html?course_id=${btn.dataset.courseId}`;
        });
    });
}
