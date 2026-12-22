# Codex Evidence Summary — OmniSentry AI

This document summarizes the verified local **Codex Desktop** rollout record for **OmniSentry AI** alongside the follow-up repository verification pass. Personal emails, account IDs, and hidden chain-of-thought reasoning are intentionally excluded.

## Session Metadata

| Field | Value |
|---|---|
| Session ID | `01a23d75-c22b-70a0-988f-523ca2ea9f7f` |
| Client / Version | `Codex Desktop` / `0.173.0-alpha.4.1` (`vscode`) |
| Provider | `openai` |
| Model | `gpt-6-luna` |
| Reasoning Effort | `medium` |
| Main Rollout Start | 2026-12-04 01:23:37 IST |
| Completed Turns | 3 (plus 1 interrupted 2.4s initial turn on 4 Dec 2026, 01:20 IST) |
| Total Active Runtime | 60m 24.6s (3624.6 sec) |
| API Calls | 73 |
| Tool Calls | 69 |
| Visible Messages | 25 |

## Cumulative Token Usage (Main Rollout JSONL)

| Metric | Tokens |
|---|---:|
| Input tokens | 10,411,993 |
| Cached input tokens | 10,097,167 |
| Cache write input tokens | 0 |
| Output tokens | 50,630 |
| Reasoning output tokens | 23,693 |
| **Total tokens** | **10,462,623** |

## Per-Turn Telemetry

| # | Turn ID | Started (IST) | Completed (IST) | Duration | Model | Effort | API Calls | Tool Calls | Total Tokens |
|---:|---|---|---|---|---|---|---:|---:|---:|
| 1 | `01a23d78` | 2026-12-04 01:23:37 IST | 2026-12-04 01:28:33 IST | 4m 55.5s (295.5 sec) | `gpt-6-luna` | `medium` | 14 | 13 | 761,750 |
| 2 | `01a2665c` | 2026-12-11 23:57:54 IST | 2026-12-11 23:58:20 IST | 25.7 sec | `gpt-6-luna` | `medium` | 2 | 1 | 165,933 |
| 3 | `01a28ed2` | 2026-12-19 20:31:51 IST | 2026-12-19 21:26:55 IST | 55m 3.4s (3303.4 sec) | `gpt-6-luna` | `medium` | 57 | 55 | 9,534,940 |

## Codex Capabilities Observed

| Capability / Event | Count |
|---|---:|
| `CommandExecution` | 32 |
| `shell_execution (exec_command)` | 28 |
| `codex_exec_js` | 14 |
| `file_editing (apply_patch)` | 11 |
| `web_research (web__run)` | 9 |
| `McpToolCall` | 8 |
| `web.search` | 8 |
| `FileChange` | 8 |
| `wait` | 4 |
| `vision (view_image)` | 3 |

## Attribution & Integrity

- **Initial build, event research, ZIP packaging, first Evidence Pack PDF, and activation checks** were performed by **Codex Desktop (`gpt-6-luna`, medium effort)** from 4 Dec to 19 Dec 2026.
- **Repository completion & verification** (`AGENTS.md`, `LICENSE`, `pytest` suite, CI upgrade, scheduled audit workflow, `render.yaml`, local `.venv` verification, Git commit history, and this updated evidence pack with raw JSONL token telemetry) was performed in a follow-up pass using **Antigravity (Gemini Helium High)**.
- Runtime application model configuration (`OPENAI_MODEL`, default `gpt-4o-mini` in `app/analyzer.py`) is separate from Codex build-time usage; no live OpenAI API calls were made during offline verification.
