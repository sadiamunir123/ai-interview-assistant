"use client";

import { useEffect, useRef, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import NavBar from "@/components/NavBar";
import { api } from "@/lib/api";
import type { QuestionOut, TurnEvaluation } from "@/types";

type Phase = "answering" | "recording" | "transcribing" | "evaluating" | "feedback" | "finished";

export default function InterviewSessionPage() {
  const params = useParams<{ id: string }>();
  const router = useRouter();
  const interviewId = Number(params.id);

  const [question, setQuestion] = useState<QuestionOut | null>(null);
  const [answer, setAnswer] = useState("");
  const [phase, setPhase] = useState<Phase>("answering");
  const [feedback, setFeedback] = useState<TurnEvaluation | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [cameraOn, setCameraOn] = useState(false);
  const [questionCount, setQuestionCount] = useState(1);

  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const audioChunksRef = useRef<Blob[]>([]);
  const snapshotIntervalRef = useRef<ReturnType<typeof setInterval> | null>(null);
  const answerStartRef = useRef<number>(Date.now());

  useEffect(() => {
    if (!localStorage.getItem("access_token")) {
      router.replace("/login");
      return;
    }
    const stored = sessionStorage.getItem("first_question");
    if (stored) {
      setQuestion(JSON.parse(stored));
      sessionStorage.removeItem("first_question");
    } else {
      setError("No active question found — please start a new interview.");
    }
    answerStartRef.current = Date.now();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  // --- Optional webcam: eye-contact / posture snapshots sent every 3s while answering ---
  async function toggleCamera() {
    if (cameraOn) {
      const stream = videoRef.current?.srcObject as MediaStream | undefined;
      stream?.getTracks().forEach((t) => t.stop());
      if (videoRef.current) videoRef.current.srcObject = null;
      if (snapshotIntervalRef.current) clearInterval(snapshotIntervalRef.current);
      setCameraOn(false);
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      if (videoRef.current) videoRef.current.srcObject = stream;
      setCameraOn(true);
      snapshotIntervalRef.current = setInterval(() => captureSnapshot(), 3000);
    } catch {
      setError("Camera access denied or unavailable — you can still continue with text/voice answers.");
    }
  }

  function captureSnapshot() {
    if (!videoRef.current || !canvasRef.current || !question) return;
    const video = videoRef.current;
    const canvas = canvasRef.current;
    canvas.width = video.videoWidth;
    canvas.height = video.videoHeight;
    const ctx = canvas.getContext("2d");
    if (!ctx || video.videoWidth === 0) return;
    ctx.drawImage(video, 0, 0);
    const dataUrl = canvas.toDataURL("image/jpeg", 0.6);
    api.submitVisionSnapshot(question.turn_id, dataUrl).catch(() => {
      /* non-critical — vision analysis is a bonus signal, never block the interview on it */
    });
  }

  // --- Optional voice recording, transcribed via Whisper on the backend ---
  async function startRecording() {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const recorder = new MediaRecorder(stream);
      audioChunksRef.current = [];
      recorder.ondataavailable = (e) => audioChunksRef.current.push(e.data);
      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop());
        const blob = new Blob(audioChunksRef.current, { type: "audio/webm" });
        setPhase("transcribing");
        try {
          const result = (await api.submitAnswerAudio(question!.turn_id, blob)) as {
            transcript: string;
          };
          setAnswer(result.transcript);
        } catch {
          setError("Transcription failed — you can type your answer instead.");
        } finally {
          setPhase("answering");
        }
      };
      recorder.start();
      mediaRecorderRef.current = recorder;
      setPhase("recording");
    } catch {
      setError("Microphone access denied — you can type your answer instead.");
    }
  }

  function stopRecording() {
    mediaRecorderRef.current?.stop();
  }

  async function handleSubmit() {
    if (!question || !answer.trim()) return;
    setPhase("evaluating");
    setError(null);
    const durationSeconds = (Date.now() - answerStartRef.current) / 1000;
    try {
      const result = (await api.submitAnswer(question.turn_id, answer, durationSeconds)) as TurnEvaluation;
      setFeedback(result);
      setPhase("feedback");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to submit answer");
      setPhase("answering");
    }
  }

  function handleNext() {
    if (!feedback?.next_question) {
      setPhase("finished");
      return;
    }
    setQuestion(feedback.next_question);
    setAnswer("");
    setFeedback(null);
    setPhase("answering");
    setQuestionCount((c) => c + 1);
    answerStartRef.current = Date.now();
  }

  async function handleFinish() {
    try {
      await api.completeInterview(interviewId);
    } finally {
      router.push(`/interview/${interviewId}`);
    }
  }

  if (error && !question) {
    return (
      <div className="min-h-screen">
        <NavBar />
        <main className="max-w-2xl mx-auto px-6 py-10">
          <div className="card border-bad/40">
            <p className="text-bad">{error}</p>
          </div>
        </main>
      </div>
    );
  }

  return (
    <div className="min-h-screen">
      <NavBar />
      <main className="max-w-3xl mx-auto px-6 py-10">
        <div className="flex items-center justify-between mb-6">
          <span className="text-muted text-sm">Question {questionCount}</span>
          <button onClick={toggleCamera} className="btn-secondary text-xs py-1.5 px-3">
            {cameraOn ? "Turn camera off" : "Turn camera on (optional)"}
          </button>
        </div>

        {cameraOn && (
          <div className="mb-6 rounded-card overflow-hidden border border-border w-40 h-28">
            <video ref={videoRef} autoPlay muted playsInline className="w-full h-full object-cover" />
          </div>
        )}
        <canvas ref={canvasRef} className="hidden" />

        {phase === "finished" ? (
          <div className="card text-center py-12">
            <h2 className="text-xl font-semibold mb-2">Interview complete 🎉</h2>
            <p className="text-muted text-sm mb-6">Your scores are being finalized.</p>
            <button onClick={handleFinish} className="btn-primary">
              View my results
            </button>
          </div>
        ) : phase === "feedback" && feedback ? (
          <div className="card">
            <h2 className="font-display font-semibold mb-4">Feedback on your answer</h2>
            <div className="grid grid-cols-4 gap-3 mb-5">
              {[
                ["Correctness", feedback.correctness_score],
                ["Clarity", feedback.clarity_score],
                ["Completeness", feedback.completeness_score],
                ["Relevance", feedback.relevance_score],
              ].map(([label, val]) => (
                <div key={label as string} className="bg-surface2 rounded-lg py-3 text-center">
                  <div className="font-mono text-lg">{(val as number).toFixed(0)}</div>
                  <div className="text-muted text-xs mt-0.5">{label}</div>
                </div>
              ))}
            </div>

            {feedback.strengths.length > 0 && (
              <div className="mb-3">
                <p className="text-good text-sm font-medium mb-1">Strengths</p>
                <ul className="text-sm text-muted list-disc list-inside space-y-0.5">
                  {feedback.strengths.map((s, i) => (
                    <li key={i}>{s}</li>
                  ))}
                </ul>
              </div>
            )}
            {feedback.weaknesses.length > 0 && (
              <div className="mb-3">
                <p className="text-warn text-sm font-medium mb-1">Areas to improve</p>
                <ul className="text-sm text-muted list-disc list-inside space-y-0.5">
                  {feedback.weaknesses.map((s, i) => (
                    <li key={i}>{s}</li>
                  ))}
                </ul>
              </div>
            )}
            <div className="mb-5">
              <p className="text-sm font-medium mb-1">Ideal answer</p>
              <p className="text-sm text-muted">{feedback.ideal_answer}</p>
            </div>

            <button onClick={handleNext} className="btn-primary w-full py-3">
              {feedback.next_question ? "Next question" : "Finish interview"}
            </button>
          </div>
        ) : (
          <div className="card">
            <span className="text-xs text-accent uppercase tracking-wide">
              {question?.question_category}
              {question?.is_followup ? " · follow-up" : ""}
            </span>
            <h2 className="text-lg font-medium mt-2 mb-6">{question?.question_text}</h2>

            <textarea
              className="input-field min-h-[140px] mb-3"
              placeholder="Type your answer, or record your voice below…"
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
              disabled={phase === "evaluating" || phase === "transcribing"}
            />

            {error && <p className="text-bad text-sm mb-3">{error}</p>}

            <div className="flex items-center gap-3">
              {phase === "recording" ? (
                <button onClick={stopRecording} className="btn-secondary text-bad">
                  ● Stop recording
                </button>
              ) : (
                <button
                  onClick={startRecording}
                  disabled={phase === "evaluating" || phase === "transcribing"}
                  className="btn-secondary"
                >
                  🎤 Record answer
                </button>
              )}
              {phase === "transcribing" && <span className="text-muted text-sm">Transcribing…</span>}

              <div className="flex-1" />

              <button
                onClick={handleSubmit}
                disabled={!answer.trim() || phase === "evaluating" || phase === "transcribing"}
                className="btn-primary"
              >
                {phase === "evaluating" ? "Evaluating…" : "Submit answer"}
              </button>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}
