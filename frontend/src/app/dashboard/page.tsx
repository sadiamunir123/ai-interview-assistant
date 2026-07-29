"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { LineChart, Line, XAxis, YAxis, ResponsiveContainer, Tooltip, CartesianGrid } from "recharts";
import NavBar from "@/components/NavBar";
import ScoreBadge from "@/components/ScoreBadge";
import { api } from "@/lib/api";
import type { DashboardData, Interview } from "@/types";

export default function DashboardPage() {
  const router = useRouter();
  const [data, setData] = useState<DashboardData | null>(null);
  const [interviews, setInterviews] = useState<Interview[]>([]);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!localStorage.getItem("access_token")) {
      router.replace("/login");
      return;
    }
    Promise.all([api.getDashboard(), api.listInterviews()])
      .then(([dash, list]) => {
        setData(dash as DashboardData);
        setInterviews(list as Interview[]);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load dashboard"));
  }, [router]);

  return (
    <div className="min-h-screen">
      <NavBar />
      <main className="max-w-6xl mx-auto px-6 py-10">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-semibold">Your progress</h1>
            <p className="text-muted text-sm mt-1">
              {data ? `${data.total_interviews} interviews completed` : "Loading…"}
            </p>
          </div>
          <Link href="/interview/setup" className="btn-primary">
            Start new interview
          </Link>
        </div>

        {error && <p className="text-bad mb-6">{error}</p>}

        {data && (
          <>
            <div className="grid grid-cols-2 md:grid-cols-6 gap-4 mb-8">
              <ScoreBadge label="Overall" score={data.average_overall_score} />
              <ScoreBadge label="Technical" score={data.average_technical_score} />
              <ScoreBadge label="Communication" score={data.average_communication_score} />
              <ScoreBadge label="Confidence" score={data.average_confidence_score} />
              <ScoreBadge label="Behaviour" score={data.average_behaviour_score} />
              <ScoreBadge label="Coding" score={data.average_coding_score} />
            </div>

            <div className="grid md:grid-cols-3 gap-4 mb-8">
              <div className="card md:col-span-2 h-64">
                <h3 className="text-sm text-muted uppercase tracking-wide mb-4">Score trend</h3>
                {data.score_trend.length > 1 ? (
                  <ResponsiveContainer width="100%" height="85%">
                    <LineChart data={data.score_trend}>
                      <CartesianGrid stroke="#2E323F" strokeDasharray="3 3" />
                      <XAxis dataKey="date" tick={{ fill: "#9AA0AE", fontSize: 11 }} />
                      <YAxis domain={[0, 100]} tick={{ fill: "#9AA0AE", fontSize: 11 }} />
                      <Tooltip contentStyle={{ background: "#1B1E27", border: "1px solid #2E323F" }} />
                      <Line type="monotone" dataKey="overall_score" stroke="#5B6EF5" strokeWidth={2} dot={{ r: 3 }} />
                    </LineChart>
                  </ResponsiveContainer>
                ) : (
                  <p className="text-muted text-sm">Complete a few more interviews to see your trend.</p>
                )}
              </div>

              <div className="card">
                <h3 className="text-sm text-muted uppercase tracking-wide mb-4">Streak &amp; badges</h3>
                <div className="flex items-baseline gap-2 mb-4">
                  <span className="font-mono text-3xl text-good">{data.current_streak}</span>
                  <span className="text-muted text-sm">day streak (best: {data.longest_streak})</span>
                </div>
                <div className="flex flex-wrap gap-2">
                  {data.badges.length === 0 && (
                    <p className="text-muted text-sm">No badges yet — complete your first interview.</p>
                  )}
                  {data.badges.map((b) => (
                    <span key={b} className="bg-surface2 border border-border rounded-full px-3 py-1 text-xs">
                      {b}
                    </span>
                  ))}
                </div>
              </div>
            </div>
          </>
        )}

        <div className="card">
          <h3 className="text-sm text-muted uppercase tracking-wide mb-4">Interview history</h3>
          {interviews.length === 0 ? (
            <p className="text-muted text-sm">No interviews yet — start your first one above.</p>
          ) : (
            <div className="divide-y divide-border">
              {interviews.map((i) => (
                <Link
                  key={i.id}
                  href={`/interview/${i.id}`}
                  className="flex items-center justify-between py-3 hover:bg-surface2 -mx-2 px-2 rounded-lg transition-colors"
                >
                  <div>
                    <span className="capitalize font-medium">{i.interview_type}</span>
                    <span className="text-muted text-sm ml-2">
                      {i.difficulty} · {new Date(i.started_at).toLocaleDateString()}
                    </span>
                  </div>
                  <div className="flex items-center gap-3">
                    <span className="text-xs px-2 py-1 rounded-full bg-surface2 border border-border capitalize">
                      {i.status.replace("_", " ")}
                    </span>
                    <span className="font-mono text-sm text-muted">
                      {i.overall_score !== null ? i.overall_score.toFixed(0) : "—"}
                    </span>
                  </div>
                </Link>
              ))}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
