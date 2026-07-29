"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { api, clearTokens } from "@/lib/api";
import type { User } from "@/types";

const links = [
  { href: "/dashboard", label: "Dashboard" },
  { href: "/resume", label: "Resume & JD" },
  { href: "/interview/setup", label: "New Interview" },
  { href: "/coding", label: "Coding Practice" },
];

export default function NavBar() {
  const pathname = usePathname();
  const router = useRouter();
  const [isAdmin, setIsAdmin] = useState(false);

  useEffect(() => {
    api
      .me()
      .then((u) => setIsAdmin((u as User).role === "admin"))
      .catch(() => {});
  }, []);

  const visibleLinks = isAdmin ? [...links, { href: "/admin", label: "Admin" }] : links;

  return (
    <header className="border-b border-border bg-surface/60 backdrop-blur sticky top-0 z-30">
      <div className="max-w-6xl mx-auto px-6 h-16 flex items-center justify-between">
        <Link href="/dashboard" className="font-display font-semibold text-lg tracking-tight">
          Interview<span className="text-accent">Assistant</span>
        </Link>
        <nav className="flex items-center gap-1">
          {visibleLinks.map((l) => (
            <Link
              key={l.href}
              href={l.href}
              className={`px-4 py-2 rounded-lg text-sm transition-colors ${
                pathname === l.href
                  ? "bg-surface2 text-parchment"
                  : "text-muted hover:text-parchment hover:bg-surface2"
              }`}
            >
              {l.label}
            </Link>
          ))}
          <button
            onClick={() => {
              clearTokens();
              router.push("/login");
            }}
            className="ml-2 px-4 py-2 rounded-lg text-sm text-muted hover:text-bad transition-colors"
          >
            Log out
          </button>
        </nav>
      </div>
    </header>
  );
}
