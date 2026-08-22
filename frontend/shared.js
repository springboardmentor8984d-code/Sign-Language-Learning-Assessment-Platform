// ============================================================
// Shared across every page except index.html (login/register).
// Include with: <script src="shared.js"></script> BEFORE any page-specific script.
// ============================================================
const API_BASE = "http://127.0.0.1:8000";

let authToken = localStorage.getItem('authToken') || null;
let currentUser = JSON.parse(localStorage.getItem('currentUser') || 'null');

if (!authToken || !currentUser) {
    window.location.href = "index.html";
}

async function authorizedFetch(url, options = {}) {
    const headers = Object.assign({}, options.headers, { "Authorization": `Bearer ${authToken}` });
    const response = await fetch(url, { ...options, headers });
    if (response.status === 401) {
        localStorage.removeItem('authToken');
        localStorage.removeItem('currentUser');
        window.location.href = "index.html";
    }
    return response;
}

function logout() {
    localStorage.removeItem('authToken');
    localStorage.removeItem('currentUser');
    window.location.href = "index.html";
}

// ============================================================
// Sidebar — which links show depends on role, matching backend
// permissions (no point linking somewhere that'll just 403).
// ============================================================
const NAV_BY_ROLE = {
    learner: [
        ["dashboard.html", "🏠", "Dashboard"],
        ["courses.html", "📚", "Courses"],
        ["practice.html", "🖐️", "Practice"],
        ["assessment.html", "📝", "Assessment"],
        ["certificates.html", "🎓", "Certificates"],
    ],
    instructor: [
        ["dashboard.html", "🏠", "Dashboard"],
        ["courses.html", "📚", "Courses"],
    ],
    accessibility_trainer: [
        ["dashboard.html", "🏠", "Dashboard"],
    ],
    admin: [
        ["dashboard.html", "🏠", "Dashboard"],
    ],
};

function renderSidebar(activePage) {
    const mount = document.getElementById('sidebar-mount');
    if (!mount) return;

    const links = NAV_BY_ROLE[currentUser.role] || NAV_BY_ROLE.learner;
    const linkHtml = links.map(([href, icon, label]) => {
        const isActive = href === activePage;
        return `
            <a href="${href}" class="flex items-center gap-3 px-4 py-2.5 rounded-lg text-sm font-semibold transition-colors ${
                isActive ? 'bg-blue-600 text-white' : 'text-slate-400 hover:bg-slate-800 hover:text-white'
            }">
                <span>${icon}</span><span>${label}</span>
            </a>`;
    }).join('');

    mount.innerHTML = `
        <aside class="w-64 bg-slate-900 border-r border-slate-700 min-h-screen flex flex-col shrink-0">
            <div class="p-5 border-b border-slate-700">
                <h1 class="text-lg font-bold bg-clip-text text-transparent bg-gradient-to-r from-blue-400 to-emerald-400">
                    🖐️ Sign Tutor
                </h1>
            </div>
            <nav class="flex-1 p-3 space-y-1">${linkHtml}</nav>
            <div class="p-4 border-t border-slate-700">
                <p class="text-xs text-slate-500">Signed in as</p>
                <p class="text-sm font-bold text-white truncate">${escapeHtml(currentUser.full_name)}</p>
                <p class="text-xs text-blue-400 uppercase font-bold mb-3">${currentUser.role.replace('_', ' ')}</p>
                <button onclick="logout()" class="w-full bg-slate-800 hover:bg-slate-700 text-xs font-bold py-2 rounded-md transition-colors">Log out</button>
            </div>
        </aside>`;
}

function escapeHtml(str) {
    const div = document.createElement('div');
    div.innerText = str == null ? '' : str;
    return div.innerHTML;
}
