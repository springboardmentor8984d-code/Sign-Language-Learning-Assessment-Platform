"use client";
// app/dashboard/page.tsx
//
// All numbers here come from real /api/progress/me and /api/certificates/me
// calls - nothing hardcoded, nothing simulated.

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useAuth } from "@/lib/AuthContext";
import {
  getMyProgress,
  getMyCertificates,
  claimCertificate,
  certificateDownloadUrl,
} from "@/lib/api";
import type { ProgressByCourse, Certificate } from "@/lib/types";

const COURSE_LABELS: Record<string, string> = {
  asl_alphabet: "ASL Alphabet",
  wlasl_words: "WLASL Words",
};

export default function DashboardPage() {
  const { user, loading: authLoading } = useAuth();
  const router = useRouter();

  const [progress, setProgress] = useState<ProgressByCourse | null>(null);
  const [certificates, setCertificates] = useState<Certificate[]>([]);
  const [loading, setLoading] = useState(true);
  const [claiming, setClaiming] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!authLoading && !user) {
      router.push("/login");
    }
  }, [authLoading, user, router]);

  async function loadData() {
    setLoading(true);
    try {
      const [p, c] = await Promise.all([getMyProgress(), getMyCertificates()]);
      setProgress(p);
      setCertificates(c);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load dashboard");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    if (user) loadData();
  }, [user]);

  async function handleClaim(course: string) {
    setClaiming(course);
    setError(null);
    try {
      await claimCertificate(course);
      await loadData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not claim certificate");
    } finally {
      setClaiming(null);
    }
  }

  if (authLoading || !user || loading) {
    return (
      <main className="min-h-screen bg-neutral-950 text-neutral-100 px-6 py-10">
        <p className="text-neutral-400">Loading dashboard...</p>
      </main>
    );
  }

  return (
    <main className="min-h-screen bg-neutral-950 text-neutral-100 px-6 py-10">
      <div className="max-w-4xl mx-auto">
        <h1 className="text-3xl font-semibold mb-1">Your Progress</h1>
        <p className="text-neutral-400 mb-8">Signed in as {user.username}</p>

        {error && <p className="text-red-400 text-sm mb-4">{error}</p>}

        <div className="grid md:grid-cols-2 gap-6 mb-8">
          {progress &&
            Object.entries(progress).map(([courseKey, p]) => {
              const cert = certificates.find((c) => c.course === courseKey);
              return (
                <div
                  key={courseKey}
                  className="rounded-xl border border-neutral-800 bg-neutral-900 p-5"
                >
                  <div className="flex items-center justify-between mb-3">
                    <h2 className="text-lg font-semibold">
                      {COURSE_LABELS[courseKey] ?? courseKey}
                    </h2>
                    <span className="text-2xl font-bold">{p.percent_complete}%</span>
                  </div>

                  <div className="w-full h-2 rounded-full bg-neutral-800 overflow-hidden mb-3">
                    <div
                      className="h-full bg-blue-600 transition-all"
                      style={{ width: `${p.percent_complete}%` }}
                    />
                  </div>

                  <p className="text-sm text-neutral-400 mb-1">
                    {p.items_correct.length}/{p.total_items} items correct &middot;{" "}
                    {p.total_attempts} total attempts
                  </p>

                  {p.items_remaining.length > 0 && (
                    <p className="text-xs text-neutral-500 mb-3">
                      Remaining: {p.items_remaining.join(", ")}
                    </p>
                  )}

                  {cert ? (
                    <a
                      href={certificateDownloadUrl(cert.download_url)}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-block mt-2 text-sm bg-green-700 hover:bg-green-600 text-white px-3 py-1.5 rounded-md"
                    >
                      Download certificate
                    </a>
                  ) : p.is_complete ? (
                    <button
                      onClick={() => handleClaim(courseKey)}
                      disabled={claiming === courseKey}
                      className="mt-2 text-sm bg-blue-600 hover:bg-blue-500 disabled:bg-neutral-700 text-white px-3 py-1.5 rounded-md"
                    >
                      {claiming === courseKey ? "Claiming..." : "Claim certificate"}
                    </button>
                  ) : (
                    <p className="text-xs text-neutral-600 mt-2">
                      Complete all items to unlock a certificate.
                    </p>
                  )}
                </div>
              );
            })}
        </div>

        <div className="flex gap-3">
          <Link href="/learn/asl" className="text-sm text-blue-400 hover:underline">
            Go practice ASL alphabet -&gt;
          </Link>
          <Link href="/practice/wlasl" className="text-sm text-blue-400 hover:underline">
            Go practice WLASL words -&gt;
          </Link>
        </div>
      </div>
    </main>
  );
}
