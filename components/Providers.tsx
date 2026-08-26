"use client";
// components/Providers.tsx
//
// Wraps the app in client-side context providers. Import this into
// app/layout.tsx and wrap {children} with it - keeps layout.tsx itself
// a server component with minimal changes.

import { ReactNode } from "react";
import { AuthProvider } from "@/lib/AuthContext";
import { NavBar } from "@/components/NavBar";

export function Providers({ children }: { children: ReactNode }) {
  return (
    <AuthProvider>
      <NavBar />
      {children}
    </AuthProvider>
  );
}
