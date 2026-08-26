// lib/api.ts
// Talks to the REAL FastAPI backend (backend/app/main.py). No mocked
// responses - every call here hits a live model on the server.

import type {
  PredictResponse, WlaslPredictResponse,
  User, ProgressByCourse, Certificate, AdminUserSummary, AdminStats,
} from "./types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://127.0.0.1:8000";
const TOKEN_KEY = "sl_platform_token";

// ---- Token storage (in-memory-safe helpers; localStorage is fine here
// since this is a local desktop app, not a public multi-tenant site) ------

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string) {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken() {
  localStorage.removeItem(TOKEN_KEY);
}

function authHeaders(): Record<string, string> {
  const token = getToken();
  return token ? { Authorization: `Bearer ${token}` } : {};
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`Request failed (${res.status}): ${text}`);
  }
  return res.json();
}

// ---- ML prediction (unchanged, still works without login) ---------------

export async function predictASL(imageBlob: Blob): Promise<PredictResponse> {
  const formData = new FormData();
  formData.append("file", imageBlob, "frame.jpg");

  const res = await fetch(`${API_BASE}/api/predict/asl`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`Prediction request failed (${res.status}): ${text}`);
  }

  return res.json();
}

export async function predictWLASL(videoBlob: Blob): Promise<WlaslPredictResponse> {
  const formData = new FormData();
  formData.append("file", videoBlob, "clip.webm");

  const res = await fetch(`${API_BASE}/api/predict/wlasl`, {
    method: "POST",
    body: formData,
  });

  if (!res.ok) {
    const text = await res.text().catch(() => "");
    throw new Error(`WLASL prediction request failed (${res.status}): ${text}`);
  }

  return res.json();
}

export async function checkHealth(): Promise<{
  status: string;
  asl_model_loaded: boolean;
  asl_num_classes: number;
}> {
  const res = await fetch(`${API_BASE}/api/health`);
  if (!res.ok) throw new Error(`Health check failed (${res.status})`);
  return res.json();
}

// ---- Auth -----------------------------------------------------------------

export async function registerUser(username: string, password: string): Promise<User> {
  const res = await fetch(`${API_BASE}/api/auth/register`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  return handle<User>(res);
}

export async function loginUser(username: string, password: string): Promise<string> {
  const res = await fetch(`${API_BASE}/api/auth/login`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
  const data = await handle<{ access_token: string }>(res);
  setToken(data.access_token);
  return data.access_token;
}

export async function getMe(): Promise<User> {
  const res = await fetch(`${API_BASE}/api/auth/me`, { headers: authHeaders() });
  return handle<User>(res);
}

// ---- Practice logging + progress ------------------------------------------

export async function logPracticeAttempt(payload: {
  course: string;
  item: string;
  predicted: string;
  correct: boolean;
  confidence: number;
}): Promise<void> {
  // Fails silently if not logged in - practicing as a guest still works,
  // it just won't count toward progress/certificates.
  if (!getToken()) return;
  await fetch(`${API_BASE}/api/practice/log`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...authHeaders() },
    body: JSON.stringify(payload),
  });
}

export async function getMyProgress(): Promise<ProgressByCourse> {
  const res = await fetch(`${API_BASE}/api/progress/me`, { headers: authHeaders() });
  return handle<ProgressByCourse>(res);
}

// ---- Certificates -----------------------------------------------------------

export async function claimCertificate(course: string): Promise<Certificate> {
  const res = await fetch(`${API_BASE}/api/certificates/claim?course=${encodeURIComponent(course)}`, {
    method: "POST",
    headers: authHeaders(),
  });
  return handle<Certificate>(res);
}

export async function getMyCertificates(): Promise<Certificate[]> {
  const res = await fetch(`${API_BASE}/api/certificates/me`, { headers: authHeaders() });
  return handle<Certificate[]>(res);
}

export function certificateDownloadUrl(downloadUrl: string): string {
  return `${API_BASE}${downloadUrl}`;
}

// ---- Admin ------------------------------------------------------------------

export async function adminGetUsers(): Promise<AdminUserSummary[]> {
  const res = await fetch(`${API_BASE}/api/admin/users`, { headers: authHeaders() });
  return handle<AdminUserSummary[]>(res);
}

export async function adminGetStats(): Promise<AdminStats> {
  const res = await fetch(`${API_BASE}/api/admin/stats`, { headers: authHeaders() });
  return handle<AdminStats>(res);
}
