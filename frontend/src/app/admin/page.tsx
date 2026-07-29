"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import NavBar from "@/components/NavBar";
import { api } from "@/lib/api";

interface AdminUser {
  id: number;
  full_name: string;
  email: string;
  role: string;
  is_active: boolean;
  total_interviews: number;
}

interface Analytics {
  total_users: number;
  total_interviews: number;
  completed_interviews: number;
  average_overall_score: number | null;
  interviews_by_type: Record<string, number>;
}

export default function AdminPage() {
  const router = useRouter();
  const [users, setUsers] = useState<AdminUser[]>([]);
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!localStorage.getItem("access_token")) {
      router.replace("/login");
      return;
    }
    Promise.all([api.adminListUsers(), api.adminAnalytics()])
      .then(([u, a]) => {
        setUsers(u as AdminUser[]);
        setAnalytics(a as Analytics);
      })
      .catch((err) =>
        setError(
          err instanceof Error
            ? err.message
            : "Failed to load admin data — you may not have admin permissions."
        )
      );
  }, [router]);

  async function handleDeactivate(userId: number) {
    await api.adminDeactivateUser(userId);
    setUsers((prev) => prev.map((u) => (u.id === userId ? { ...u, is_active: false } : u)));
  }

  return (
    <div className="min-h-screen">
      <NavBar />
      <main className="max-w-6xl mx-auto px-6 py-10">
        <h1 className="text-2xl font-semibold mb-8">Admin dashboard</h1>

        {error && (
          <div className="card border-bad/40 mb-6">
            <p className="text-bad text-sm">{error}</p>
          </div>
        )}

        {analytics && (
          <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mb-8">
            <div className="card text-center py-5">
              <div className="font-mono text-2xl">{analytics.total_users}</div>
              <div className="text-muted text-xs mt-1 uppercase tracking-wide">Users</div>
            </div>
            <div className="card text-center py-5">
              <div className="font-mono text-2xl">{analytics.total_interviews}</div>
              <div className="text-muted text-xs mt-1 uppercase tracking-wide">Interviews</div>
            </div>
            <div className="card text-center py-5">
              <div className="font-mono text-2xl">{analytics.completed_interviews}</div>
              <div className="text-muted text-xs mt-1 uppercase tracking-wide">Completed</div>
            </div>
            <div className="card text-center py-5">
              <div className="font-mono text-2xl">
                {analytics.average_overall_score !== null ? analytics.average_overall_score.toFixed(0) : "—"}
              </div>
              <div className="text-muted text-xs mt-1 uppercase tracking-wide">Avg. Score</div>
            </div>
          </div>
        )}

        <div className="card">
          <h3 className="text-sm text-muted uppercase tracking-wide mb-4">Users</h3>
          <table className="w-full text-sm">
            <thead>
              <tr className="text-left text-muted border-b border-border">
                <th className="pb-2 font-normal">Name</th>
                <th className="pb-2 font-normal">Email</th>
                <th className="pb-2 font-normal">Role</th>
                <th className="pb-2 font-normal">Interviews</th>
                <th className="pb-2 font-normal">Status</th>
                <th className="pb-2 font-normal"></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {users.map((u) => (
                <tr key={u.id}>
                  <td className="py-2.5">{u.full_name}</td>
                  <td className="py-2.5 text-muted">{u.email}</td>
                  <td className="py-2.5 capitalize">{u.role}</td>
                  <td className="py-2.5 font-mono">{u.total_interviews}</td>
                  <td className="py-2.5">
                    <span className={u.is_active ? "text-good" : "text-bad"}>
                      {u.is_active ? "active" : "deactivated"}
                    </span>
                  </td>
                  <td className="py-2.5 text-right">
                    {u.is_active && (
                      <button
                        onClick={() => handleDeactivate(u.id)}
                        className="text-xs text-bad hover:underline"
                      >
                        Deactivate
                      </button>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </main>
    </div>
  );
}
