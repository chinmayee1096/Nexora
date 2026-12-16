# NEXORA

NEXORA is an opportunity-first career document engineering platform. It turns a reusable Career DNA knowledge base into role-specific professional documents, with transparent job-fit analysis, versioned editing, AI suggestions that require approval, and PDF, DOCX, TXT and HTML exports.

## Architecture

```mermaid
flowchart LR
  UI[React + Vite workspace] --> API[FastAPI REST API]
  API --> DB[(SQLite / SQLAlchemy)]
  API --> Engine[Opportunity and composition engines]
  Engine --> AI[Configured LLM or deterministic fallback]
  API --> Export[PDF, DOCX, TXT, HTML exporters]
```

The normalized data model stores career profile, education, skills, projects, experience, certifications, achievements, opportunities, requirements, matches, documents, sections, versions, AI suggestions and export history separately. SQLite is the local default; configure a PostgreSQL SQLAlchemy URL for deployment.

The application name is NEXORA. The attached CNP EXPORT brief is the base assignment; NEXORA applies the requested career-knowledge and opportunity-first product identity.

## Start locally (Windows PowerShell)

1. Backend:

```powershell
cd backend
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload
```

2. Frontend in a second terminal:

```powershell
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. API docs: http://localhost:8000/docs. The API creates its tables on startup; `python -m app.seed` adds a clearly labeled demo profile to a dedicated demo account only.

Demo account after seeding: `demo@nexora.local` / `NexoraDemo2026!` (fictional data). To use the versioned migration instead of startup table creation, run `alembic upgrade head` from `backend` before starting the API. Local verification commands are `python -m pytest -q` in `backend` and `npm run build` in `frontend`.

## Configuration

Set `DATABASE_URL`, `JWT_SECRET`, `CORS_ORIGINS`, `AI_PROVIDER`, `GEMINI_API_KEY`, and optionally `GEMINI_MODEL` in `backend/.env`. Without a provider key, AI uses deterministic local suggestions and labels them as such. API keys remain on the backend.

## Product areas

- Career DNA and relationship map; editable profile, skills, education, projects, experience, certifications and achievements.
- Opportunity manager with explicit weighted coverage: technical skills 55%, experience/education evidence 25%, preferred terms 20%; absent categories are excluded and remaining weights renormalized. The score never creates credentials.
- Composer and three-panel studio with ten different template renderers, section controls, style settings, autosave and version snapshots.
- Intelligence center for deterministic quality checks and reviewable AI suggestions.
- Export laboratory generates actual PDF, DOCX, TXT and HTML files and records export history.

## Security and privacy

Passwords use bcrypt hashing; JWTs authenticate API calls, and every user-owned record is queried through its owner. Set a unique random JWT secret for any deployment, restrict CORS, and use HTTPS and PostgreSQL in production. Demo seed data is isolated from ordinary registrations.

## Tests and verification

Backend tests: `cd backend; python -m pytest -q`. Frontend production build: `cd frontend; npm run build`. API and export behavior have deterministic local paths. Run the backend and frontend separately for an end-to-end workflow.

## Known limits

Local SQLite is intended for demonstration and single-user development, not concurrent production traffic. Browser print/PDF uses the browser's print renderer; backend PDF export uses ReportLab. External Gemini calls require a key and network access. The project does not claim external AI availability when that integration is absent.
