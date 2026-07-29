"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import NavBar from "@/components/NavBar";
import { api } from "@/lib/api";
import type { JobDescription, MatchResult, Resume } from "@/types";

export default function ResumePage() {
  const router = useRouter();
  const [resumes, setResumes] = useState<Resume[]>([]);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [jdTitle, setJdTitle] = useState("");
  const [jdText, setJdText] = useState("");
  const [jd, setJd] = useState<JobDescription | null>(null);
  const [creatingJd, setCreatingJd] = useState(false);

  const [selectedResumeId, setSelectedResumeId] = useState<number | null>(null);
  const [match, setMatch] = useState<MatchResult | null>(null);
  const [matching, setMatching] = useState(false);

  useEffect(() => {
    if (!localStorage.getItem("access_token")) {
      router.replace("/login");
      return;
    }
    api
      .listResumes()
      .then((list) => setResumes(list as Resume[]))
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load resumes"));
  }, [router]);

  async function handleUpload(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    if (!file) return;
    setUploading(true);
    setError(null);
    try {
      const resume = (await api.uploadResume(file)) as Resume;
      setResumes((prev) => [resume, ...prev]);
      setSelectedResumeId(resume.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Resume upload failed");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  }

  async function handleCreateJd(e: React.FormEvent) {
    e.preventDefault();
    setCreatingJd(true);
    setError(null);
    try {
      const created = (await api.createJobDescription(jdTitle, jdText)) as JobDescription;
      setJd(created);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to analyze job description");
    } finally {
      setCreatingJd(false);
    }
  }

  async function handleMatch() {
    if (!selectedResumeId || !jd) return;
    setMatching(true);
    setError(null);
    try {
      const result = (await api.matchResumeToJD(selectedResumeId, jd.id)) as MatchResult;
      setMatch(result);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Matching failed");
    } finally {
      setMatching(false);
    }
  }

  const selectedResume = resumes.find((r) => r.id === selectedResumeId) ?? null;

  return (
    <div className="min-h-screen">
      <NavBar />
      <main className="max-w-6xl mx-auto px-6 py-10">
        <h1 className="text-2xl font-semibold mb-1">Resume &amp; job description</h1>
        <p className="text-muted text-sm mb-8">
          Upload your resume and a target job description to see your ATS compatibility score and
          the skill gaps your next mock interview should target.
        </p>

        {error && (
          <div className="card border-bad/40 mb-6">
            <p className="text-bad text-sm">{error}</p>
          </div>
        )}

        <div className="grid md:grid-cols-2 gap-6 mb-6">
          <section className="card">
            <h2 className="font-display font-semibold mb-4">1. Resume</h2>
            <label className="block border border-dashed border-border rounded-lg p-6 text-center cursor-pointer hover:border-accent/60 transition-colors mb-4">
              <input type="file" accept=".pdf,.docx" className="hidden" onChange={handleUpload} disabled={uploading} />
              <span className="text-muted text-sm">
                {uploading ? "Uploading & analyzing…" : "Click to upload a .pdf or .docx resume"}
              </span>
            </label>

            {resumes.length > 0 && (
              <div className="space-y-2">
                {resumes.map((r) => (
                  <button
                    key={r.id}
                    onClick={() => {
                      setSelectedResumeId(r.id);
                      setMatch(null);
                    }}
                    className={`w-full text-left px-4 py-2.5 rounded-lg border text-sm transition-colors ${
                      selectedResumeId === r.id
                        ? "border-accent bg-accent/10"
                        : "border-border hover:bg-surface2"
                    }`}
                  >
                    {r.original_filename}
                    <span className="text-muted ml-2 text-xs">{r.skills.length} skills detected</span>
                  </button>
                ))}
              </div>
            )}

            {selectedResume && (
              <div className="mt-4 flex flex-wrap gap-1.5">
                {selectedResume.skills.map((s) => (
                  <span key={s} className="bg-surface2 border border-border rounded-full px-2.5 py-0.5 text-xs">
                    {s}
                  </span>
                ))}
              </div>
            )}
          </section>

          <section className="card">
            <h2 className="font-display font-semibold mb-4">2. Job description</h2>
            {jd ? (
              <div>
                <p className="font-medium mb-2">{jd.title}</p>
                <div className="flex flex-wrap gap-1.5 mb-4">
                  {jd.required_skills.map((s) => (
                    <span key={s} className="bg-surface2 border border-border rounded-full px-2.5 py-0.5 text-xs">
                      {s}
                    </span>
                  ))}
                </div>
                <button className="btn-secondary text-sm" onClick={() => setJd(null)}>
                  Paste a different one
                </button>
              </div>
            ) : (
              <form onSubmit={handleCreateJd} className="space-y-3">
                <input
                  required
                  placeholder="Job title (e.g. Backend Engineer)"
                  className="input-field"
                  value={jdTitle}
                  onChange={(e) => setJdTitle(e.target.value)}
                />
                <textarea
                  required
                  rows={6}
                  placeholder="Paste the full job description here…"
                  className="input-field resize-none"
                  value={jdText}
                  onChange={(e) => setJdText(e.target.value)}
                />
                <button type="submit" disabled={creatingJd} className="btn-primary w-full">
                  {creatingJd ? "Analyzing…" : "Analyze job description"}
                </button>
              </form>
            )}
          </section>
        </div>

        <div className="flex justify-center mb-6">
          <button
            className="btn-primary"
            disabled={!selectedResumeId || !jd || matching}
            onClick={handleMatch}
          >
            {matching ? "Comparing…" : "Compare resume against job description"}
          </button>
        </div>

        {match && (
          <section className="card">
            <div className="flex items-center gap-6 mb-6">
              <div className="text-center">
                <div className="font-mono text-4xl font-semibold text-accent">{match.ats_score.toFixed(0)}</div>
                <div className="text-muted text-xs uppercase tracking-wide mt-1">ATS score</div>
              </div>
              <div className="flex-1 h-2 rounded-full bg-surface2 overflow-hidden">
                <div
                  className="h-full bg-accent transition-all"
                  style={{ width: `${Math.min(100, match.ats_score)}%` }}
                />
              </div>
            </div>

            <div className="grid md:grid-cols-2 gap-6">
              <div>
                <h3 className="text-sm text-muted uppercase tracking-wide mb-2">Matched skills</h3>
                <div className="flex flex-wrap gap-1.5">
                  {match.matched_skills.length === 0 && <p className="text-muted text-sm">None found.</p>}
                  {match.matched_skills.map((s) => (
                    <span key={s} className="bg-good/10 border border-good/40 text-good rounded-full px-2.5 py-0.5 text-xs">
                      {s}
                    </span>
                  ))}
                </div>
              </div>
              <div>
                <h3 className="text-sm text-muted uppercase tracking-wide mb-2">Missing skills</h3>
                <div className="flex flex-wrap gap-1.5">
                  {match.missing_skills.length === 0 && <p className="text-muted text-sm">No gaps found — great fit!</p>}
                  {match.missing_skills.map((s) => (
                    <span key={s} className="bg-bad/10 border border-bad/40 text-bad rounded-full px-2.5 py-0.5 text-xs">
                      {s}
                    </span>
                  ))}
                </div>
              </div>
            </div>

            <p className="text-muted text-sm mt-6">
              Your next interview will be able to target these gaps directly — pick this resume and job
              description again when starting a new session.
            </p>
          </section>
        )}
      </main>
    </div>
  );
}
