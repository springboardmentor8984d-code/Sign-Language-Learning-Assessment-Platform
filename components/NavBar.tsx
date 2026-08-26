"use client";
// components/NavBar.tsx

import Link from "next/link";
import { useAuth } from "@/lib/AuthContext";

export function NavBar() {
  const { user, loading, logout } = useAuth();

  return (
    <nav className="border-b border-neutral-800 bg-neutral-950 text-neutral-100 px-6 py-3 flex items-center justify-between">
      <div className="flex items-center gap-5 text-sm">
        <Link href="/" className="font-semibold text-white">
          SignLanguagePlatform
        </Link>
        <Link href="/learn/asl" className="text-neutral-400 hover:text-white">
          Learn ASL
        </Link>
        <Link href="/practice/wlasl" className="text-neutral-400 hover:text-white">
          Practice Words
        </Link>
        {user && (
          <Link href="/dashboard" className="text-neutral-400 hover:text-white">
            Dashboard
          </Link>
        )}
        {user?.role === "admin" && (
          <Link href="/admin" className="text-neutral-400 hover:text-white">
            Admin
          </Link>
        )}
      </div>

      <div className="text-sm">
        {loading ? null : user ? (
          <div className="flex items-center gap-3">
            <span className="text-neutral-400">
              {user.username} {user.role === "admin" && <span className="text-amber-400">(admin)</span>}
            </span>
            <button onClick={logout} className="text-neutral-400 hover:text-white underline">
              Log out
            </button>
          </div>
        ) : (
          <div className="flex items-center gap-3">
            <Link href="/login" className="text-neutral-400 hover:text-white">
              Log in
            </Link>
            <Link
              href="/register"
              className="bg-blue-600 hover:bg-blue-500 text-white px-3 py-1.5 rounded-md"
            >
              Sign up
            </Link>
          </div>
        )}
      </div>
    </nav>
  );
}
