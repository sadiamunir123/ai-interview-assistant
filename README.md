# AI Interview Assistant

A production-oriented, AI-powered mock interview platform. Candidates practice HR, technical,
behavioural, aptitude, and coding interviews against an adaptive AI interviewer, get resume/JD
matching, speech and posture feedback, and a downloadable PDF performance report with a
personalized study roadmap.

Built as an AI-engineering portfolio project — the emphasis is on a clean, testable, end-to-end
architecture (adaptive question generation, semantic resume matching, evaluation pipelines,
sandboxed code execution) rather than every feature being maximally deep on day one. See
[Roadmap / Phase 2](#roadmap--phase-2) below for what's intentionally scoped out of v1 and why.

## Architecture

```
frontend/   Next.js 14 (App Router) + TypeScript + Tailwind — candidate & admin UI
backend/    FastAPI + SQLAlchemy — REST API, AI orchestration, speech/vision/code pipelines
```

**Backend** (`backend/app/`)
- `core/` — config, DB session, JWT auth/security
- `models/` — SQLAlchemy models (users, resumes, interviews, turns, coding, reports)
- `schemas/` — Pydantic request/response contracts
- `services/` — business logic, one file per concern:
  - `ai_provider.py` — pluggable Gemini/Claude abstraction; every other service talks to this,
    never to a specific vendor SDK, so swapping providers touches one file
  - `resume_parser.py`, `jd_matcher.py` — PDF/DOCX extraction, ATS-style scoring
    (60% skill overlap + 40% sentence-transformer semantic similarity)
  - `interview_engine.py` — adaptive question generation + follow-up decisions, generated
    just-in-time from conversation history (not a fixed question list)
  - `evaluation.py` — LLM-based answer scoring (correctness/clarity/completeness/relevance)
  - `speech.py`, `communication.py` — Whisper transcription, filler-word/pace/fluency analysis
  - `vision.py` — OpenCV + MediaPipe face-mesh based eye-contact/head-pose scoring
  - `code_executor.py` — resource-limited subprocess Python execution + test-case runner
  - `report_generator.py` — reportlab PDF generation
  - `recommendations.py` — dashboard aggregation + LLM-generated learning roadmap
- `routers/` — one FastAPI router per feature area (auth, resume, interview, coding, dashboard, admin)

**Frontend** (`frontend/src/`)
- `app/` — pages: login/register, dashboard, resume & JD matching, interview setup, live
  interview session, interview detail/report, coding practice, admin
- `lib/api.ts` — typed API client (JWT bearer auth, all backend endpoints)
- `components/` — shared UI (nav, score badges, radar chart)

## Getting started (local dev, no Docker)

### Backend
```bash
cd backend
python -m venv venv && source venv/bin/activate   # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env   # then fill in GEMINI_API_KEY and/or ANTHROPIC_API_KEY
python seed.py          # creates admin@example.com / Admin@12345 + sample coding problems
uvicorn app.main:app --reload
```
API docs: http://localhost:8000/api/docs

### Frontend
```bash
cd frontend
npm install
cp .env.example .env.local
npm run dev
```
App: http://localhost:3000

**Note on first run:** `sentence-transformers`, `openai-whisper`, and `mediapipe` download model
weights on first use (a few hundred MB total) — this happens lazily on the first resume-match,
audio-answer, or vision-snapshot request, not at server startup, so `uvicorn` boots fast even
before those models are cached.

## Getting started (Docker)

```bash
cp backend/.env.example backend/.env   # fill in your AI provider key(s)
docker compose up --build
```
This starts Postgres, the FastAPI backend (port 8000), and the Next.js frontend (port 3000).
Run `docker compose exec backend python seed.py` once to seed the admin user and sample data.

## Choosing an AI provider

Set `AI_PROVIDER=gemini` or `AI_PROVIDER=claude` in `backend/.env` (plus the matching API key).
Every AI-touching endpoint also accepts an optional `?ai_provider=gemini|claude` query param to
override per-request — useful for letting a candidate pick their preferred model in the UI, or
for A/B-testing question quality between providers.

## Testing

```bash
cd backend
pytest tests/ -v
```
23 tests covering auth flows, the sandboxed code executor, communication-analysis heuristics, and
resume-upload validation — all fast/offline (no live AI calls, no model downloads required).

CI (`.github/workflows/ci.yml`) runs this same suite, a frontend production build, and a backend
Docker build on every push/PR.

## Security notes

- JWT access + refresh tokens, bcrypt password hashing, role-based access control (candidate/admin)
- File uploads are size-capped and extension-validated before parsing
- The coding-challenge executor runs candidate code in a subprocess with a memory cap, a restricted
  builtins whitelist, and a hard timeout — reasonable for an authenticated portfolio/demo deployment,
  but **not** a substitute for real per-execution container isolation (gVisor/Firecracker/Docker) if
  this were ever opened to fully untrusted public traffic. See Roadmap below.
- Change the default admin password (`seed.py`) and `SECRET_KEY` before any real deployment.

## Roadmap / Phase 2

Scoped out of v1 deliberately, to ship a working, tested core rather than 14 shallow features:

- **Live video CV analysis** — current implementation captures a webcam still frame every ~3s from
  the browser and scores it server-side (simple, reliable, cheap). A richer version would run
  MediaPipe client-side via `mediapipe.js`/WebRTC and stream only aggregated stats to the backend.
- **Container-per-execution code sandboxing** — swap the current subprocess+resource-limit
  executor for gVisor/Firecracker/Docker-per-run if the coding module is opened to untrusted users
  at scale.
- **Monaco/CodeMirror editor** — the coding page currently uses a styled textarea; swapping in a
  real code editor (syntax highlighting, autocomplete) is a frontend-only change.
- **Multi-language code execution** — currently Python-only; the executor and problem schema are
  already designed to extend to a `language` field per submission.
- **Redis-backed vision frame buffer** — the current per-turn frame buffer is an in-process dict,
  fine for a single backend instance; horizontal scaling would move it to Redis.
- **Alembic migrations** — tables are currently created via `Base.metadata.create_all()` at
  startup, fine for demo/portfolio use; a real production rollout should use versioned Alembic
  migrations (the dependency is already in `requirements.txt`).
- **Real-time streaming transcription** — audio is currently recorded, then transcribed in one
  batch call after the candidate stops speaking. Streaming partial transcripts during recording
  is a natural upgrade.
- **Admin question-bank/template UI** — the backend API for this exists (`/admin/question-bank`,
  `/admin/templates`); there's no admin-facing UI for it yet, only user management + analytics.

## Tech stack

**Frontend:** Next.js 14, React, TypeScript, Tailwind CSS, Recharts
**Backend:** FastAPI, SQLAlchemy, Pydantic
**AI/ML:** Google Gemini / Anthropic Claude (pluggable), OpenAI Whisper, Sentence-Transformers,
OpenCV, MediaPipe
**Database:** PostgreSQL (production) / SQLite (local dev) — same codebase, swap `DATABASE_URL`
**Deployment:** Docker + docker-compose, GitHub Actions CI, deployable to Render/Railway (backend)
+ Vercel or Docker (frontend)
