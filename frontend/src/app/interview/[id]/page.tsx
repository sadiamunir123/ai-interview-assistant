"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import NavBar from "@/components/NavBar";
import ScoreBadge from "@/components/ScoreBadge";
import ScoreRadarChart from "@/components/ScoreRadarChart";
import { api } from "@/lib/api";
import type { Interview, TurnDetail } from "@/types";

interface Summary {
  interview: Interview;
  turns: TurnDetail[];
}

export default function InterviewDetailPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const interviewId = Number(params.id);

  const [summary, setSummary] = useState<Summary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [generatingReport, setGeneratingReport] = useState(false);

  useEffect(() => {
    if (!localStorage.getItem("access_token")) {
      router.replace("/login");
      return;
    }
    api
      .getInterview(interviewId)
      .then((data) => setSummary(data as Summary))
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load interview"));
  }, [interviewId, router]);

  async function handleDownloadReport() {
    setGeneratingReport(true);
    setError(null);
    try {
      await api.generateReport(interviewId);
      window.open(api.downloadReportUrl(interviewId), "_blank");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to generate report");
    } finally {
      setGeneratingReport(false);
    }
  }

  if (error && !summary) {
    return (
      <div className="min-h-screen">
        <NavBar />
        <main className="max-w-2xl mx-auto px-6 py-10">
          <p className="text-bad">{error}</p>
        </main>
      </div>
    );
  }

  if (!summary) {
    return (
      <div className="min-h-screen">
        <NavBar />
        <main className="max-w-2xl mx-auto px-6 py-10 text-muted">Loading…</main>
      </div>
    );
  }

  const { interview, turns } = summary;
  const isInProgress = interview.status === "in_progress";

  return (
    <div className="min-h-screen">
      <NavBar />
      <main className="max-w-4xl mx-auto px-6 py-10">
        <div className="flex items-center justify-between mb-8">
          <div>
            <h1 className="text-2xl font-semibold capitalize">{interview.interview_type} interview</h1>
            <p className="text-muted text-sm mt-1">
              {interview.difficulty} · {new Date(interview.started_at).toLocaleString()}
            </p>
          </div>
          {isInProgress ? (
            <button
              onClick={() => router.push(`/interview/session/${interview.id}`)}
              className="btn-primary"
            >
              Resume interview
            </button>
          ) : (
            <button onClick={handleDownloadReport} disabled={generatingReport} className="btn-primary">
              {generatingReport ? "Generating…" : "Download PDF report"}
            </button>
          )}
        </div>

        {error && <p className="text-bad text-sm mb-6">{error}</p>}

        {!isInProgress && (
          <div className="grid md:grid-cols-3 gap-4 mb-8">
            <div className="grid grid-cols-2 gap-4 md:col-span-2">
              <ScoreBadge label="Overall" score={interview.overall_score} />
              <ScoreBadge label="Technical" score={interview.technical_score} />
              <ScoreBadge label="Communication" score={interview.communication_score} />
              <ScoreBadge label="Confidence" score={interview.confidence_score} />
              <ScoreBadge label="Behaviour" score={interview.behaviour_score} />
              <ScoreBadge label="Coding" score={interview.coding_score} />
            </div>
            <ScoreRadarChart
              technical={interview.technical_score}
              communication={interview.communication_score}
              confidence={interview.confidence_score}
              behaviour={interview.behaviour_score}
              coding={interview.coding_score}
            />
          </div>
        )}

        <div className="card">
          <h3 className="text-sm text-muted uppercase tracking-wide mb-4">Question &amp; answer transcript</h3>
          <div className="space-y-6">
            {turns.map((t) => (
              <div key={t.id} className="border-b border-border last:border-0 pb-6 last:pb-0">
                <span className="text-xs text-accent uppercase tracking-wide">
                  {t.question_category}
                  {t.is_followup ? " · follow-up" : ""}
                </span>
                <p className="font-medium mt-1 mb-2">
                  Q{t.sequence}. {t.question_text}
                </p>
                <p className="text-sm text-muted mb-2">{t.answer_text || "(no answer recorded)"}</p>
                {t.correctness_score !== null && (
                  <div className="flex gap-4 text-xs text-muted font-mono mb-2">
                    <span>Correctness {t.correctness_score?.toFixed(0)}</span>
                    <span>Clarity {t.clarity_score?.toFixed(0)}</span>
                    <span>Completeness {t.completeness_score?.toFixed(0)}</span>
                    <span>Relevance {t.relevance_score?.toFixed(0)}</span>
                  </div>
                )}
                {t.ideal_answer && (
                  <p className="text-xs text-muted italic">Ideal answer: {t.ideal_answer}</p>
                )}
              </div>
            ))}
            {turns.length === 0 && <p className="text-muted text-sm">No questions answered yet.</p>}
          </div>
        </div>
      </main>
    </div>
  );
}
