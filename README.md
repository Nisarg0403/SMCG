# Social Media Caption Generator (CaptionCraft AI)

A production-ready multimodal SaaS web application that generates creative, personalized, and platform-specific social media captions and hashtags for **Instagram**, **LinkedIn**, and **X (Twitter)** from text descriptions, images, or video clips.

---

## 1. Project Overview, Problem & Solution

- **Problem Statement**: Content creators, students, freelancers, and businesses spend significant time drafting platform-tailored captions and researching relevant hashtags. Text-only tools also force users to manually describe their photos and videos.
- **Solution**: CaptionCraft AI combines multimodal AI understanding (text, image, and video) with platform-specific prompt engineering, personalization controls, and a private user workspace backed by Supabase Authentication and PostgreSQL.

---

## 2. Features

- **5 Input Modes**: Text Description, Image, Image + Description, Video, Video + Description.
- **Video Understanding**: Validates MP4/MOV/WEBM (25 MB, 60s default guardrails), attempts native OpenRouter Responses API (`input_video`), and automatically falls back to chronological FFmpeg frame sampling across the entire clip.
- **Platform-Specific Generation**: Independent prompts generating 3 unique captions + hashtags for Instagram, LinkedIn, and X (Twitter).
- **Personalization**: 10 tones, 4 languages (English, Hindi, Gujarati, Hinglish), 7 target audiences, emoji preferences, caption length controls, and optional custom CTAs.
- **User Workspace**: Public landing page, Supabase Auth (register, login, email verification, password reset), authenticated dashboard, searchable/paginated history, saved favorites, default preferences, daily usage tracking, and account deletion.
- **Production Hardening**: Structured JSON logging with `X-Request-ID`, `/api/health` and `/api/ready`, `ALLOW_PAID_FALLBACK=false` cost guardrail, per-minute rate limiting, daily quotas, global React `ErrorBoundary`, and Privacy Policy / Terms of Service pages.

---

## 3. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | React 18, Vite, Tailwind CSS, Axios, Lucide React, `@supabase/supabase-js` |
| Backend | Python 3.12+, FastAPI, Pydantic, Uvicorn |
| AI | OpenRouter API (`openai` SDK, `nvidia/nemotron-3.5-super-vl:free`, backup `google/gemma-4-26b-a4b-it:free`) |
| Media | Pillow (in-memory image processing), FFmpeg & FFprobe (`imageio-ffmpeg` / system binary) |
| Database & Auth | Supabase PostgreSQL, Supabase Auth (`supabase-py`) |
| Deployment & CI | Vercel (Frontend), Render + Docker (Backend), GitHub Actions |

---

## 4. System Architecture

```mermaid
flowchart TD
    User["User Browser (React + Vite on Vercel)"] -->|Auth JWT & Profile| SupaAuth["Supabase Auth"]
    User -->|HTTPS / FormData + Bearer JWT| API["FastAPI Backend (Docker on Render)"]
    API -->|JWT Verification get_claims| SupaAuth
    API -->|Rate Limit & Usage Check| Usage["UsageService + generation_usage"]
    API -->|Image / Video Validation| Media["Pillow + FFmpeg / FFprobe"]
    Media -->|Multimodal Payload| LLM["OpenRouter Service"]
    LLM -->|Primary: Nemotron 3.5 Super VL| OpenRouter["OpenRouter API"]
    LLM -->|Backup: Gemma 4 26B if Free & Vision-Capable| OpenRouter
    API -->|User-Scoped RLS Queries| Postgres["Supabase PostgreSQL"]
```

---

## 5. Database Schema & Security

Migrations in [supabase/migrations/](file:///c:/Users/NISARG/SMCG_05_02/supabase/migrations):
1. [001_create_caption_generations.sql](file:///c:/Users/NISARG/SMCG_05_02/supabase/migrations/001_create_caption_generations.sql) — Initial `caption_generations` table with RLS.
2. [002_phase2_auth_history_favorites_preferences.sql](file:///c:/Users/NISARG/SMCG_05_02/supabase/migrations/002_phase2_auth_history_favorites_preferences.sql) — Extends `caption_generations`, creates `saved_captions` and `user_preferences`, and enforces `auth.uid()` RLS policies for `SELECT`, `INSERT`, `UPDATE`, and `DELETE`.
3. [003_phase3_usage_and_indexes.sql](file:///c:/Users/NISARG/SMCG_05_02/supabase/migrations/003_phase3_usage_and_indexes.sql) — Adds `generation_usage` for quota tracking and indexes on `saved_captions(generation_id)` and `saved_captions(platform)`.
4. [004_admin_ai_usage_logs.sql](file:///c:/Users/NISARG/SMCG_05_02/supabase/migrations/004_admin_ai_usage_logs.sql) — Adds `ai_usage_logs` for per-attempt OpenRouter token & actual cost tracking with strict RLS.

**Security Measures**:
- `OPENROUTER_API_KEY` and `SUPABASE_SECRET_KEY` reside strictly on the backend.
- Authenticated `user_id` is derived exclusively from verified Supabase JWT `sub` claims.
- Uploaded images and videos are processed in memory or isolated temp directories and deleted immediately after processing.
- Client IPs for guest rate limiting are SHA-256 hashed before storage.

---

## 6. API Endpoints

| Method | Endpoint | Auth | Description |
|---|---|---|---|
| `GET` | `/api/health` | Public | Basic service & configuration status |
| `GET` | `/api/ready` | Public | Readiness check (OpenRouter, Supabase, FFmpeg) |
| `POST` | `/api/generate` | Optional | Generate 3 captions/platform (text, image, video + personalization) |
| `POST` | `/api/generations` | Required | Save generation to user history |
| `GET` | `/api/history` | Required | Paginated, filterable user generation history |
| `GET` | `/api/history/{id}` | Required | Get single owned generation |
| `DELETE` | `/api/history/{id}` | Required | Delete owned generation |
| `POST` | `/api/favorites` | Required | Save individual caption to favorites |
| `GET` | `/api/favorites` | Required | Paginated user favorites |
| `DELETE` | `/api/favorites/{id}` | Required | Remove favorite caption |
| `GET` / `PUT` | `/api/preferences` | Required | Get or update default personalization settings |
| `GET` | `/api/usage` | Required | Daily generation usage and remaining quota |
| `DELETE` | `/api/account` | Required | Delete user data and Supabase Auth account |
| `GET` | `/api/admin/me` | Admin | Verify administrator authorization |
| `GET` | `/api/admin/overview` | Admin | Date-filtered overview (visitors, users, generations, AI costs) |
| `GET` | `/api/admin/analytics` | Admin | PostHog website & product funnel analytics |
| `GET` | `/api/admin/users` | Admin | Paginated registered accounts & generation counts |
| `GET` | `/api/admin/ai-usage` | Admin | OpenRouter actual cost breakdown by model, modality, platform |
| `GET` | `/api/admin/model-performance` | Admin | Per-model latency, success/failure rate, fallbacks, tokens |
| `GET` | `/api/admin/system-health` | Admin | Health, readiness, Supabase/OpenRouter/FFmpeg, 7d error counts |
| `GET` | `/api/admin/activity-logs` | Admin | Paginated `ai_usage_logs` |

---

## 7. Local Installation & Running

### Backend
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 127.0.0.1 --port 8000
```

### Frontend
```powershell
cd frontend
npm install
copy .env.example .env
npm run dev
```

### Database Migrations
```powershell
npx supabase link --project-ref <your-project-ref>
npx supabase db push --remote
```

---

## 8. Production Deployment Guide (All-in-One on Vercel)

This project is configured with **Vercel Services** (in Beta on all plans) in the root [vercel.json](file:///c:/Users/NISARG/SMCG_05_02/vercel.json) so both the React/Vite frontend and FastAPI backend deploy together in a single Vercel project:

- **Frontend (`frontend/`)**: Served on `/*` with SPA fallback to `/index.html`.
- **Backend (`backend/`)**: FastAPI Python service (`app/main.py`) served on `/api/*` on the same origin (no cross-origin CORS issues).

### Deploy via Vercel CLI
1. Install/login to Vercel CLI (`npm i -g vercel; vercel login`).
2. Link and configure environment variables in the Vercel Dashboard (or `vercel env add`):
   - **Frontend public env vars**: `VITE_SUPABASE_URL`, `VITE_SUPABASE_PUBLISHABLE_KEY` (leave `VITE_API_BASE_URL` empty since `/api/*` is routed to the backend service on the same origin).
   - **Backend secret env vars**: `ENVIRONMENT=production`, `OPENROUTER_API_KEY`, `OPENROUTER_BASE_URL=https://openrouter.ai/api/v1`, `OPENROUTER_MODEL=nvidia/nemotron-3.5-super-vl:free`, `BACKUP_MODEL=google/gemma-4-26b-a4b-it:free`, `ALLOW_PAID_FALLBACK=false`, `SUPABASE_URL`, `SUPABASE_PUBLISHABLE_KEY`, `SUPABASE_SECRET_KEY`.
3. Deploy preview and production:
   ```powershell
   vercel
   vercel --prod
   ```

*(Alternative: `backend/Dockerfile` is also preserved if you ever choose to host the backend separately on Render or a container runtime.)*

### Supabase Production Checklist
- Configure **Authentication → URL Configuration** with your Vercel production URL as Site URL and Redirect URL.
- Configure a custom SMTP provider in Supabase Auth for production email verification/password resets.
- Enable **Daily Backups / PITR** in Supabase Project Settings.

---

## 9. Testing

```powershell
# Backend unit, API, security, and regression tests
cd backend
.\.venv\Scripts\pytest.exe -v

# Frontend production build check
cd frontend
npm run build
```

GitHub Actions CI ([.github/workflows/ci.yml](file:///c:/Users/NISARG/SMCG_05_02/.github/workflows/ci.yml)) automatically runs both suites on pushes and pull requests to `main`.

---

## 10. Known Limitations & Future Scope

- **Known Limitations**: Video understanding analyzes visual frames/scenes and user descriptions (no speech/audio transcription); OpenRouter's native `input_video` requires a $1+ credit balance on OpenRouter, otherwise the FFmpeg frame-extraction fallback is used automatically.
- **Future Scope**: Direct social media publishing/scheduling, team workspaces, and audio/speech transcription.
