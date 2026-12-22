# OmniSentry AI

Local-first incident triage for service logs. OmniSentry accepts structured telemetry via FastAPI, redacts common inline credential patterns, deduplicates repeated events using SHA-256 fingerprints, persists incidents in SQLite (WAL mode), and optionally asks an OpenAI model for **review-only** diagnostic guidance. A Streamlit dashboard visualizes incident volume, severity counts, and lets operators trigger AI triage or send a synthetic demo event.

**Safety boundary:** Model output is advice only (`requires_human_review=True`). It is never applied to a repository and never executed. There is no automatic code injection, branch creation, commit, or pull request. The optional validation runner uses Docker with `--network=none`, `--read-only`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`, resource limits, and the fixed `pytest -q` command.

## Architecture

```mermaid
flowchart LR
  S[Services / demo sender] -->|JSON event| API[FastAPI ingestion]
  API --> GUARD[24 KB guard + rate limit + optional API key]
  GUARD --> RED[Validation + basic secret redaction]
  RED --> DEDUP[SHA-256 fingerprint deduplication]
  DEDUP --> DB[(SQLite WAL store)]
  DB --> UI[Streamlit dashboard]
  UI -->|operator requests analysis| LLM[OpenAI API, optional]
  LLM -->|review-only guidance| UI
  HUMAN[Human reviewer] --> DECIDE{Approve next action?}
  UI --> HUMAN
```

## Quick start (local)

Requires Python 3.11 or newer. From the repository root:

```powershell
py -3.11 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
uvicorn app.main:app --reload --port 8000
```

In a second terminal:

```powershell
.venv\Scripts\Activate.ps1
streamlit run dashboard.py --server.port 8501
```

- Dashboard: `http://localhost:8501`
- Interactive API docs: `http://localhost:8000/docs`
- Health check: `http://localhost:8000/health`

Populate synthetic demo incidents (no API key required):

```powershell
python scripts/send_sample_events.py --url http://127.0.0.1:8000
```

Or click **Send synthetic event** in the Streamlit sidebar.

To enable AI analysis, set `OPENAI_API_KEY=...` in your private `.env` file, restart the API, and click **Analyze with AI** on any incident. Never commit `.env` or API keys to Git.

## Testing & verification

```powershell
python -m compileall -q app dashboard.py scripts tests
pytest -q
```

Test coverage (`tests/`):
- `tests/test_api.py` — `/health`, ingestion, redaction, deduplication, `extra="forbid"`, service validation, optional `x-api-key` auth, limit bounds, 413 size guard, 429 rate limit, 404/503/persisted review-only analysis.
- `tests/test_store.py` — SQLite WAL persistence, fingerprint deduplication, analysis updates, missing ID handling.
- `tests/test_analyzer.py` — unavailable without key, enforced `requires_human_review=True` even if model responds `false`.
- `tests/test_sandbox.py` — manifest check, missing Docker error handling, hardened read-only Docker arguments.

## Deployment options

### Option 1: Free cloud deploy (Render Blueprint)

This repository includes [`render.yaml`](render.yaml) defining both `omnisentry-api` and `omnisentry-dashboard` on Render's free tier:

1. Push this repository to a **public GitHub repository**.
2. Go to [Render](https://render.com) → **New** → **Blueprint** → select your GitHub repo.
3. Render deploys `omnisentry-api` (health check `/health`) and `omnisentry-dashboard`.
4. Copy the deployed `omnisentry-api` URL (e.g. `https://omnisentry-api.onrender.com`) and set it as `OMNISENTRY_API_URL` on `omnisentry-dashboard`.
5. Optionally set `INGESTION_TOKEN` on both services and `OPENAI_API_KEY` on the API service. Note: Render's free tier uses ephemeral disk (`/tmp/omnisentry-incidents.db`), so incidents reset on redeploy; attach a persistent disk for production.

### Option 2: Docker Compose (local or VPS)

```powershell
Copy-Item .env.example .env
# Set a unique random INGESTION_TOKEN in .env
docker compose up --build -d
```

Both ports bind to `127.0.0.1` by default (`8000` API, `8501` dashboard). Place behind a reverse proxy with HTTPS, authentication, rate limiting, and persistent storage before exposing publicly.

### Option 3: Runnable release ZIP

Download `OmniSentry-AI-v1.0.0.zip` from the GitHub Release (or local `outputs/`), extract it, and follow **Quick start (local)** above.

## API Reference

| Method | Path | Description |
|---|---|---|
| `GET` | `/health` | Liveness and AI configuration status (`configured` / `disabled`) |
| `POST` | `/v1/intercept` | Ingest a telemetry event (returns `202`); deduplicates by fingerprint; requires `x-api-key` when `INGESTION_TOKEN` is set |
| `GET` | `/v1/incidents?limit=100` | List recent incidents (`1 <= limit <= 500`); same optional auth |
| `POST` | `/v1/incidents/{id}/analyze` | Request review-only AI root cause & remediation guidance; same optional auth |

Sample payload:

```json
{
  "service_name": "checkout",
  "environment": "demo",
  "severity": "critical",
  "message": "Database connection pool exhausted",
  "stacktrace": "TimeoutError: acquire connection"
}
```

## Build with Codex Lifecycle

| Stage | Summary |
|---|---|
| Understand | Defined alert-fatigue problem and reviewed Build with Codex requirements |
| Plan | Designed local-first FastAPI + SQLite + Streamlit + review-only AI architecture |
| Build | Implemented API, models, store, analyzer, sandbox, dashboard, Docker, demo script |
| Test | Added `pytest` suite across API, store, analyzer, and sandbox; verified locally |
| Review | Verified secret redaction, `.gitignore` hygiene, and human-review-only boundary |
| Document | `README.md`, `AGENTS.md`, `SUBMISSION.md`, `docs/CODEX_EVIDENCE.md`, PDF evidence pack |
| Ship | Clean Git commit history, `render.yaml`, Docker Compose, runnable release ZIP |
| Automate | GitHub Actions matrix CI (`3.11–3.13`) + weekly scheduled audit workflow |

See [`docs/CODEX_EVIDENCE.md`](docs/CODEX_EVIDENCE.md) and [`SUBMISSION.md`](SUBMISSION.md) for the full evidence summary and submission checklist.

## License

[MIT](LICENSE)
