# Build with Codex: One-Month Challenge — Submission Guide

## Required submission items

1. **Public GitHub repository** containing source code, commit history, [`AGENTS.md`](AGENTS.md), and [`tests/`](tests/).
2. **Codex Evidence Pack** (upload 1 file, max 10 MB): `outputs/OmniSentry-Codex-Evidence-Pack.pdf` (companion public summary in [`docs/CODEX_EVIDENCE.md`](docs/CODEX_EVIDENCE.md) and [`docs/codex_telemetry_summary.json`](docs/codex_telemetry_summary.json)).
3. **Live Project URL / Runnable Release Link**: deploy using [`render.yaml`](render.yaml) on Render's free tier, or publish `outputs/OmniSentry-AI-v1.0.0.zip` as a GitHub Release with setup instructions in [`README.md`](README.md).

## Eligibility & honesty reminder

Checked against the [official GeeksforGeeks × OpenAI event page](https://www.geeksforgeeks.org/build-with-codex/) on 4 December 2026:

- The public page describes an invite-only program for working software professionals with at least one year of full-time experience. Confirm eligibility and your workshop attendance date directly with GeeksforGeeks before submitting. Do not misstate age or work history.
- Keep your repository free of confidential employer code, customer data, credentials, `.env` files, and personal email addresses.

## Steps to publish & submit

1. Create a new **public, empty** repository on GitHub (e.g., `omnisentry-ai`). Do not initialize it with a README or license.
2. Push this local repository:

   ```powershell
   git remote add origin https://github.com/<your-username>/omnisentry-ai.git
   git branch -M main
   git push -u origin main
   ```

3. Verify **GitHub Actions** runs cleanly on `main` (`.github/workflows/ci.yml`).
4. Create a **Live URL / Release**:
   - **Free hosted live link:** On [Render](https://render.com), choose **New → Blueprint**, select the repo (`render.yaml`), then set `OMNISENTRY_API_URL` on `omnisentry-dashboard` to your `omnisentry-api` URL.
   - **Runnable release link:** On GitHub, create Release `v1.0.0` and attach `outputs/OmniSentry-AI-v1.0.0.zip`.
5. Upload `outputs/OmniSentry-Codex-Evidence-Pack.pdf` in the **Codex Evidence Pack File** field on the submission form.
6. Confirm your workshop attendance date falls within the one-month submission window.

## Suggested project description

> OmniSentry AI groups repeated service errors, redacts common inline secret patterns, stores incidents locally in SQLite, and gives operators optional review-only AI diagnostic guidance through a FastAPI + Streamlit interface. It enforces a strict human-review safety boundary and ships with pytest coverage, Docker packaging, GitHub Actions CI, a weekly scheduled audit workflow, and a Render deployment blueprint.
