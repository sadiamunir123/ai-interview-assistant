const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("access_token");
}

export function setTokens(access: string, refresh: string) {
  localStorage.setItem("access_token", access);
  localStorage.setItem("refresh_token", refresh);
}

export function clearTokens() {
  localStorage.removeItem("access_token");
  localStorage.removeItem("refresh_token");
}

async function request<T>(
  path: string,
  options: RequestInit & { auth?: boolean } = {}
): Promise<T> {
  const { auth = true, headers, ...rest } = options;
  const finalHeaders: Record<string, string> = { ...(headers as Record<string, string>) };

  if (auth) {
    const token = getToken();
    if (token) finalHeaders["Authorization"] = `Bearer ${token}`;
  }

  const res = await fetch(`${API_URL}${path}`, { ...rest, headers: finalHeaders });

  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = await res.json();
      detail = body.detail || detail;
    } catch {
      /* response wasn't JSON */
    }
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }

  if (res.status === 204) return undefined as T;
  return res.json();
}

export const api = {
  // --- Auth ---
  register: (data: { full_name: string; email: string; password: string }) =>
    request("/api/v1/auth/register", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(data),
      auth: false,
    }),

  login: (email: string, password: string) => {
    const form = new URLSearchParams();
    form.set("username", email);
    form.set("password", password);
    return request<{ access_token: string; refresh_token: string }>("/api/v1/auth/login", {
      method: "POST",
      headers: { "Content-Type": "application/x-www-form-urlencoded" },
      body: form.toString(),
      auth: false,
    });
  },

  me: () => request("/api/v1/auth/me"),

  // --- Resume ---
  uploadResume: (file: File) => {
    const form = new FormData();
    form.append("file", file);
    return request("/api/v1/resume/upload", { method: "POST", body: form });
  },
  listResumes: () => request("/api/v1/resume"),
  createJobDescription: (title: string, raw_text: string) =>
    request("/api/v1/resume/job-description", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ title, raw_text }),
    }),
  matchResumeToJD: (resumeId: number, jdId: number) =>
    request(`/api/v1/resume/${resumeId}/match/${jdId}`, { method: "POST" }),

  // --- Interview ---
  startInterview: (payload: {
    interview_type: string;
    difficulty: string;
    duration_minutes: number;
    resume_id?: number;
    jd_id?: number;
  }) =>
    request("/api/v1/interview/start", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }),
  submitAnswer: (turn_id: number, answer_text: string, answer_duration_seconds?: number) =>
    request("/api/v1/interview/answer", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ turn_id, answer_text, answer_duration_seconds }),
    }),
  submitAnswerAudio: (turn_id: number, file: Blob) => {
    const form = new FormData();
    form.append("file", file, "answer.webm");
    return request(`/api/v1/interview/answer/audio?turn_id=${turn_id}`, { method: "POST", body: form });
  },
  submitVisionSnapshot: (turn_id: number, image_base64: string) =>
    request("/api/v1/interview/vision/snapshot", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ turn_id, image_base64 }),
    }),
  completeInterview: (interviewId: number) =>
    request(`/api/v1/interview/${interviewId}/complete`, { method: "POST" }),
  getInterview: (interviewId: number) => request(`/api/v1/interview/${interviewId}`),
  listInterviews: () => request("/api/v1/interview"),

  // --- Dashboard / Reports ---
  getDashboard: () => request("/api/v1/dashboard"),
  getRoadmap: (interviewId: number) => request(`/api/v1/interview/${interviewId}/roadmap`),
  generateReport: (interviewId: number) =>
    request(`/api/v1/interview/${interviewId}/report`, { method: "POST" }),
  downloadReportUrl: (interviewId: number) =>
    `${API_URL}/api/v1/interview/${interviewId}/report/download`,

  // --- Coding module ---
  listCodingProblems: () => request("/api/v1/coding/problems"),
  getCodingProblem: (problemId: number) => request(`/api/v1/coding/problems/${problemId}`),
  submitCode: (payload: { interview_id: number; problem_id: number; code: string; language?: string }) =>
    request("/api/v1/coding/submit", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ language: "python", ...payload }),
    }),

  // --- Admin ---
  adminListUsers: () => request("/api/v1/admin/users"),
  adminAnalytics: () => request("/api/v1/admin/analytics"),
  adminDeactivateUser: (userId: number) =>
    request(`/api/v1/admin/users/${userId}/deactivate`, { method: "PATCH" }),
};
