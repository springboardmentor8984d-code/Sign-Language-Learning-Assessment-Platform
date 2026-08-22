const API_BASE = "http://127.0.0.1:8000";

// Already logged in? Skip straight past the login page.
if (localStorage.getItem('authToken') && localStorage.getItem('currentUser')) {
    window.location.href = "dashboard.html";
}

const tabLogin = document.getElementById('tab-login');
const tabRegister = document.getElementById('tab-register');
const loginForm = document.getElementById('login-form');
const registerForm = document.getElementById('register-form');
const authError = document.getElementById('auth-error');

tabLogin.addEventListener('click', () => switchTab('login'));
tabRegister.addEventListener('click', () => switchTab('register'));

function switchTab(which) {
    authError.classList.add('hidden');
    const loginActive = which === 'login';
    loginForm.classList.toggle('hidden', !loginActive);
    registerForm.classList.toggle('hidden', loginActive);
    tabLogin.className = loginActive
        ? "flex-1 pb-3 font-bold text-blue-400 border-b-2 border-blue-400"
        : "flex-1 pb-3 font-bold text-slate-500";
    tabRegister.className = !loginActive
        ? "flex-1 pb-3 font-bold text-blue-400 border-b-2 border-blue-400"
        : "flex-1 pb-3 font-bold text-slate-500";
}

function showAuthError(message) {
    authError.innerText = message;
    authError.classList.remove('hidden');
}

registerForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    authError.classList.add('hidden');

    const payload = {
        full_name: document.getElementById('register-name').value,
        email: document.getElementById('register-email').value,
        password: document.getElementById('register-password').value,
        role: document.getElementById('register-role').value,
    };

    try {
        const response = await fetch(`${API_BASE}/api/v1/auth/register`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(payload),
        });
        const result = await response.json();

        if (!response.ok) {
            showAuthError(Array.isArray(result.detail) ? result.detail.map(d => d.msg).join(' ') : (result.detail || "Registration failed."));
            return;
        }
        await performLogin(payload.email, payload.password); // auto-login after registering
    } catch (err) {
        console.error(err);
        showAuthError("Could not reach the backend. Is the FastAPI server running?");
    }
});

loginForm.addEventListener('submit', async (e) => {
    e.preventDefault();
    authError.classList.add('hidden');
    await performLogin(document.getElementById('login-email').value, document.getElementById('login-password').value);
});

async function performLogin(email, password) {
    try {
        const form = new URLSearchParams();
        form.append("username", email);
        form.append("password", password);

        const response = await fetch(`${API_BASE}/api/v1/auth/login`, {
            method: "POST",
            headers: { "Content-Type": "application/x-www-form-urlencoded" },
            body: form,
        });
        const result = await response.json();

        if (!response.ok) {
            showAuthError(result.detail || "Login failed.");
            return;
        }

        localStorage.setItem('authToken', result.access_token);
        localStorage.setItem('currentUser', JSON.stringify(result.user));
        window.location.href = "dashboard.html";
    } catch (err) {
        console.error(err);
        showAuthError("Could not reach the backend. Is the FastAPI server running?");
    }
}
