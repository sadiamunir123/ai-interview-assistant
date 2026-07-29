"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import NavBar from "@/components/NavBar";
import { api } from "@/lib/api";
import type { Difficulty, InterviewType, QuestionOut, Resume } from "@/types";

const TYPES: { value: InterviewType; label: string; blurb: string }[] = [
  { value: "hr", label: "HR", blurb: "Role fit, motivation, culture" },
  { value: "technical", label: "Technical", blurb: "Role-specific knowledge" },
  { value: "behavioural", label: "Behavioural", blurb: "STAR-style past experiences" },
  { value: "aptitude", label: "Aptitude", blurb: "Logical & quantitative reasoning" },
  { value: "coding", label: "Coding", blurb: "Live algorithmic problems" },
];

const DIFFICULTIES: Difficulty[] = ["easy", "medium", "hard"];

export default function InterviewSetupPage() {
  const router = useRouter();
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [type, setType] = useState<InterviewType>("technical");
  const [difficulty, setDifficulty] = useState<Difficulty>("medium");
  const [duration, setDuration] = useState(30);
  const [resumeId, setResumeId] = useState<number | "">("");
  const [starting, setStarting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!localStorage.getItem("access_token")) {
      router.replace("/login");
      return;
    }
    api.listResumes().then((list) => setResumes(list as Resume[])).catch(() => {});
  }, [router]);

  async function handleStart() {
    setStarting(true);
    setError(null);
    try {
      const question = (await api.startInterview({
        interview_type: type,
        difficulty,
        duration_minutes: duration,
        resume_id: resumeId === "" ? undefined : resumeId,
      })) as QuestionOut;
      // Pass the opening question through sessionStorage so the session page can render
      // it immediately without a redundant fetch on mount.
      sessionStorage.setItem("first_question", JSON.stringify(question));
      router.push(`/interview/session/${question.interview_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start interview");
      setStarting(false);
    }
  }

  return (
    <div className="min-h-screen">
      <NavBar />
      <main className="max-w-3xl mx-auto px-6 py-10">
        <h1 className="text-2xl font-semibold mb-1">Start a new mock interview</h1>
        <p className="text-muted text-sm mb-8">
          The AI interviewer adapts its questions to your answers as you go — pick a starting point below.
        </p>

        {error && (
          <div className="card border-bad/40 mb-6">
            <p className="text-bad text-sm">{error}</p>
          </div>
        )}

        <div className="card mb-6">
          <h2 className="font-display font-semibold mb-4">Interview type</h2>
          <div className="grid grid-cols-2 md:grid-cols-5 gap-3">
            {TYPES.map((t) => (
              <button
                key={t.value}
                onClick={() => setType(t.value)}
                className={`text-left p-3 rounded-lg border transition-colors ${
                  type === t.value ? "border-accent bg-accent/10" : "border-border hover:bg-surface2"
                }`}
              >
                <div className="font-medium text-sm">{t.label}</div>
                <div className="text-muted text-xs mt-0.5">{t.blurb}</div>
              </button>
            ))}
          </div>
        </div>

        <div className="grid md:grid-cols-2 gap-6 mb-6">
          <div className="card">
            <h2 className="font-display font-semibold mb-4">Difficulty</h2>
            <div className="flex gap-2">
              {DIFFICULTIES.map((d) => (
                <button
                  key={d}
                  onClick={() => setDifficulty(d)}
                  className={`flex-1 capitalize py-2 rounded-lg border text-sm transition-colors ${
                    difficulty === d ? "border-accent bg-accent/10" : "border-border hover:bg-surface2"
                  }`}
                >
                  {d}
                </button>
              ))}
            </div>
          </div>

          <div className="card">
            <h2 className="font-display font-semibold mb-4">Duration</h2>
            <input
              type="range"
              min={5}
              max={90}
              step={5}
              value={duration}
              onChange={(e) => setDuration(Number(e.target.value))}
              className="w-full accent-[#5B6EF5]"
            />
            <p className="text-muted text-sm mt-2 font-mono">{duration} minutes</p>
          </div>
        </div>

        <div className="card mb-8">
          <h2 className="font-display font-semibold mb-4">Ground it in a resume (optional)</h2>
          {resumes.length === 0 ? (
            <p className="text-muted text-sm">
              No resumes uploaded yet.{" "}
              <a href="/resume" className="text-accent hover:underline">
                Upload one
              </a>{" "}
              for more targeted questions, or continue without.
            </p>
          ) : (
            <select
              className="input-field"
              value={resumeId}
              onChange={(e) => setResumeId(e.target.value ? Number(e.target.value) : "")}
            >
              <option value="">No resume — generic questions</option>
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.original_filename}
                </option>
              ))}
            </select>
          )}
        </div>

        <button onClick={handleStart} disabled={starting} className="btn-primary w-full py-3">
          {starting ? "Starting interview…" : "Start interview"}
        </button>
      </main>
    </div>
  );
}
