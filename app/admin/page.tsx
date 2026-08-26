"use client";
// app/admin/page.tsx
//
// Admin-only view. Shows overall platform stats (total users, total
// attempts, overall accuracy, certificates issued) plus a per-user
// table with each user's role, practice attempts, per-course progress,
// and certificates earned. All numbers come from real
// /api/admin/stats and /api/admin/users calls - nothing hardcoded.

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/AuthContext";
import { adminGetStats, adminGetUsers } from "@/lib/api";
import type { AdminStats, AdminUserSummary } from "@/lib/types";

export default function AdminPage() {
  const { user, loading: authLoading } = useAuth();
  const router = useRouter();

  const [stats, setStats] = useState<AdminStats | null>(null);
  const [users, setUsers] = useState<AdminUserSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!authLoading && !user) {
      router.push("/login");
    } else if (!authLoading && user && user.role !== "admin") {
      router.push("/dashboard");
    }
  }, [authLoading, user, router]);

  useEffect(() => {
    if (user?.role !== "admin") return;

    let cancelled = false;
    async function loadData() {
      setLoading(true);
      setError(null);
      try {
        const [s, u] = await Promise.all([adminGetStats(), adminGetUsers()]);
        if (!cancelled) {
          setStats(s);
          setUsers(u);
        }
      } catch (err) {
        if (!cancelled) {
          setError(err instanceof Error ? err.message : "Failed to load admin data");
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }
    loadData();
    return () => {
      cancelled = true;
    };
  }, [user]);

  if (authLoading || !user || user.role !== "admin" || loading) {
    return (
      <main className="min-h-screen bg-neutral-950 text-neutral-100 px-6 py-10">
        <p className="text-neutral-400">Loading admin dashboard...</p>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-neutral-950 text-neutral-100 px-6 py-10">
      <div className="max-w-6xl mx-auto">
        <h1 className="text-3xl font-semibold mb-1">Admin Dashboard</h1>
        <p className="text-neutral-400 mb-8">
          Enrollment and progress across all users
        </p>

        {error && <p className="text-red-400 text-sm mb-4">{error}</p>}

        {stats && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-10">
            <StatCard label="Total users" value={stats.total_users} />
            <StatCard label="Total practice attempts" value={stats.total_practice_attempts} />
            <StatCard
              label="Overall accuracy"
              value={`${stats.overall_accuracy_percent}%`}
            />
            <StatCard
              label="Certificates issued"
              value={stats.total_certificates_issued}
            />
          </div>
        )}

        <div className="rounded-xl border border-neutral-800 bg-neutral-900 overflow-hidden">
          <div className="px-4 py-3 border-b border-neutral-800 text-sm text-neutral-400">
            {users.length} user{users.length === 1 ? "" : "s"} enrolled
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="border-b border-neutral-800 text-neutral-400 text-left">
                  <th className="px-4 py-3 font-medium">Username</th>
                  <th className="px-4 py-3 font-medium">Role</th>
                  <th className="px-4 py-3 font-medium">Joined</th>
                  <th className="px-4 py-3 font-medium">Attempts</th>
                  <th className="px-4 py-3 font-medium">ASL Alphabet</th>
                  <th className="px-4 py-3 font-medium">WLASL Words</th>
                  <th className="px-4 py-3 font-medium">Certificates</th>
                </tr>
              </thead>
              <tbody>
                {users.map((u) => (
                  <tr key={u.id} className="border-b border-neutral-800/50 last:border-0">
                    <td className="px-4 py-3 font-medium">{u.username}</td>
                    <td className="px-4 py-3">
                      {u.role === "admin" ? (
                        <span className="text-amber-400">admin</span>
                      ) : (
                        <span className="text-neutral-400">user</span>
                      )}
                    </td>
                    <td className="px-4 py-3 text-neutral-400">
                      {new Date(u.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-4 py-3">{u.total_attempts}</td>
                    <td className="px-4 py-3">
                      <ProgressBar percent={u.asl_percent_complete} />
                    </td>
                    <td className="px-4 py-3">
                      <ProgressBar percent={u.wlasl_percent_complete} />
                    </td>
                    <td className="px-4 py-3">{u.certificates_earned}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {users.length === 0 && (
            <p className="text-neutral-500 text-sm px-4 py-6 text-center">
              No users enrolled yet.
            </p>
          )}
        </div>
      </div>
    </main>
  );
}

function StatCard({ label, value }: { label: string; value: string | number }) {
  return (
    <div className="rounded-xl border border-neutral-800 bg-neutral-900 p-4">
      <p className="text-xs text-neutral-500 mb-1">{label}</p>
      <p className="text-2xl font-bold">{value}</p>
    </div>
  );
}

function ProgressBar({ percent }: { percent: number }) {
  return (
    <div className="flex items-center gap-2 min-w-[100px]">
      <div className="w-16 h-1.5 rounded-full bg-neutral-800 overflow-hidden">
        <div
          className="h-full bg-blue-600"
          style={{ width: `${percent}%` }}
        />
      </div>
      <span className="text-xs text-neutral-400">{percent}%</span>
    </div>
  );
}
