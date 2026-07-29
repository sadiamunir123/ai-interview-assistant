"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import NavBar from "@/components/NavBar";
import { api } from "@/lib/api";
import type { CodeSubmitResult, CodingProblem, QuestionOut } from "@/types";

export default function CodingPage() {
  const router = useRouter();
  const [interviewId, setInterviewId] = useState<number | null>(null);
  const [problems, setProblems] = useState<CodingProblem[]>([]);
  const [selected, setSelected] = useState<CodingProblem | null>(null);
  const [code, setCode] = useState("");
  const [result, setResult] = useState<CodeSubmitResult | null>(null);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [starting, setStarting] = useState(true);

  useEffect(() => {
    if (!localStorage.getItem("access_token")) {
      router.replace("/login");
      return;
    }
    Promise.all([
      api.startInterview({ interview_type: "coding", difficulty: "medium", duration_minutes: 45 }),
      api.listCodingProblems(),
    ])
      .then(([question, problemList]) => {
        setInterviewId((question as QuestionOut).interview_id);
        const list = problemList as CodingProblem[];
        setProblems(list);
        if (list.length > 0) {
          setSelected(list[0]);
          setCode(list[0].starter_code);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to start coding session"))
      .finally(() => setStarting(false));
  }, [router]);

  function selectProblem(problem: CodingProblem) {
    setSelected(problem);
    setCode(problem.starter_code);
    setResult(null);
  }

  async function handleRun() {
    if (!selected || !interviewId) return;
    setRunning(true);
    setError(null);
    try {
      const res = (await api.submitCode({
        interview_id: interviewId,
        problem_id: selected.id,
        code,
      })) as CodeSubmitResult;
      setResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Code execution failed");
    } finally {
      setRunning(false);
    }
  }

  async function handleFinish() {
    if (!interviewId) return;
    await api.completeInterview(interviewId);
    router.push(`/interview/${interviewId}`);
  }

  if (starting) {
    return (
      <div className="min-h-screen">
        <NavBar />
        <main className="max-w-6xl mx-auto px-6 py-10 text-muted">Setting up your coding session…</main>
      </div>
    );
  }

  return (
    <div className="min-h-screen">
      <NavBar />
      <main className="max-w-6xl mx-auto px-6 py-10">
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-semibold">Coding interview</h1>
          <button onClick={handleFinish} className="btn-secondary">
            Finish session
          </button>
        </div>

        {error && <p className="text-bad text-sm mb-4">{error}</p>}

        <div className="grid md:grid-cols-[220px_1fr_1fr] gap-6">
          <div className="card p-3">
            <h3 className="text-xs text-muted uppercase tracking-wide mb-2 px-2">Problems</h3>
            <div className="space-y-1">
              {problems.map((p) => (
                <button
                  key={p.id}
                  onClick={() => selectProblem(p)}
                  className={`w-full text-left px-3 py-2 rounded-lg text-sm transition-colors ${
                    selected?.id === p.id ? "bg-accent/10 text-accent" : "hover:bg-surface2"
                  }`}
                >
                  {p.title}
                  <span className="block text-muted text-xs capitalize">{p.difficulty}</span>
                </button>
              ))}
            </div>
          </div>

          <div className="card">
            <h2 className="font-display font-semibold mb-2">{selected?.title}</h2>
            <p className="text-sm text-muted whitespace-pre-wrap mb-4">{selected?.prompt}</p>

            <textarea
              className="input-field font-mono text-sm min-h-[320px]"
              spellCheck={false}
              value={code}
              onChange={(e) => setCode(e.target.value)}
            />
            <button onClick={handleRun} disabled={running} className="btn-primary w-full mt-3 py-2.5">
              {running ? "Running tests…" : "Run against test cases"}
            </button>
          </div>

          <div className="card">
            <h3 className="text-sm text-muted uppercase tracking-wide mb-3">Results</h3>
            {!result ? (
              <p className="text-muted text-sm">Run your code to see test results, quality notes, and a complexity estimate.</p>
            ) : (
              <div className="space-y-4">
                <div className="flex items-baseline gap-2">
                  <span className="font-mono text-2xl">
                    {result.passed_tests}/{result.total_tests}
                  </span>
                  <span className="text-muted text-sm">tests passed</span>
                  <span className="ml-auto font-mono text-sm text-accent">{result.score.toFixed(0)}%</span>
                </div>

                {result.runtime_errors.length > 0 && (
                  <div>
                    <p className="text-bad text-sm font-medium mb-1">Errors</p>
                    {result.runtime_errors.map((e, i) => (
                      <pre key={i} className="text-xs text-bad bg-surface2 rounded-lg p-2 whitespace-pre-wrap">
                        {e}
                      </pre>
                    ))}
                  </div>
                )}

                <div>
                  <p className="text-sm font-medium mb-1">Code quality</p>
                  <ul className="text-sm text-muted list-disc list-inside space-y-0.5">
                    {result.quality_notes.map((n, i) => (
                      <li key={i}>{n}</li>
                    ))}
                  </ul>
                </div>

                {result.time_complexity_estimate && (
                  <div>
                    <p className="text-sm font-medium mb-1">Estimated time complexity</p>
                    <span className="font-mono text-sm text-warn">{result.time_complexity_estimate}</span>
                  </div>
                )}
              </div>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
