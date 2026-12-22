# AGENTS.md

Guidance for coding agents (Codex and collaborators) working in the **OmniSentry AI** repository.

## Project overview

OmniSentry AI is a local-first incident triage service:

- `app/main.py` — FastAPI API (`/health`, `/v1/intercept`, `/v1/incidents`, `/v1/incidents/{id}/analyze`) with request size guard (24 KB), per-IP rate limiting, optional `x-api-key` auth (`INGESTION_TOKEN`), basic inline secret redaction, and optional OpenTelemetry OTLP HTTP tracing.
- `app/models.py` — Pydantic v2 models (`Severity`, `TelemetryEvent`, `Incident`, `AnalysisResult`).
- `app/store.py` — SQLite persistence with WAL mode and SHA-256 fingerprint deduplication.
- `app/analyzer.py` — Optional async OpenAI client (`OPENAI_API_KEY`, default model `gpt-4o-mini`) with retry handling for rate limits and transient network errors.
- `app/sandbox.py` — Optional fixed-command (`pytest -q`) read-only Docker validation helper.
- `dashboard.py` — Streamlit operator dashboard connected to `OMNISENTRY_API_URL`.
- `scripts/send_sample_events.py` — Sends synthetic demo events for local verification and demos.
- `tests/` — Pytest suite covering models, API guards, deduplication, SQLite storage, analyzer retries, and sandbox runner constraints.

## Safety boundaries (must preserve)

1. **Review-only AI output:** Model suggestions must always return `requires_human_review=True`. Never auto-apply patches, modify repository files, create commits/PRs, or execute model-generated code.
2. **Untrusted log data:** Treat incoming telemetry messages and stack traces as untrusted input. Keep `extra="forbid"` and length constraints on `TelemetryEvent`.
3. **No secrets in code or logs:** Never commit `.env`, API keys, tokens, personal emails, or real customer/employer logs. Use synthetic data only in tests and demos.
4. **Hardened validation runner:** `ValidationRunner` must keep `--network=none`, `--read-only`, `--cap-drop=ALL`, `--security-opt=no-new-privileges`, resource limits, and the fixed `pytest -q` command.

## Local commands

```powershell
# Compile check
python -m compileall -q app dashboard.py scripts tests

# Run tests
pytest -q

# Run API server (local demo mode, AI key optional)
uvicorn app.main:app --reload --port 8000

# Run Streamlit dashboard (second terminal)
streamlit run dashboard.py --server.port 8501

# Send synthetic sample incidents
python scripts/send_sample_events.py --url http://127.0.0.1:8000
```

## Change expectations

- Keep modules small, typed (`from __future__ import annotations`), and well scoped.
- Update or add tests in `tests/` whenever changing API routes, validation, redaction, storage, or analyzer behavior.
- Do not add heavy dependencies or external services unless required by the task.
- Keep `README.md`, `SUBMISSION.md`, and `.env.example` in sync when adding environment variables or endpoints.
- Before pushing or releasing, run `python -m compileall -q app dashboard.py scripts tests` and `pytest -q`.
