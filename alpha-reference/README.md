# alpha-reference/ — Sandhi alpha codebase (frozen)

This directory holds the **alpha** version of Sandhi — the original implementation that proved the astrological engine, the comms-rule UI patterns, and the broad CRM shape. It is preserved here as a **read-only reference** while the rewrite-MVP is built fresh at the repo root.

**Do not modify anything in this directory.** If you need to evolve the project, change the new code at the repo root. The alpha is here so the new build can:

- Cross-check astrological calculations against a known-working baseline
- Re-read alpha UI patterns (5-concept Comms model: Events / Event Groups / Routines / Routine Groups / Templates) when building the equivalent in the MVP
- Reuse `sandhi_cli/scheduler.py` and `chart.py` substantially as-is in the new engine
- Recover any one-off scripts, fixtures, or chart screenshots that turn out to be useful

The original git history of the alpha lives in the `Sandhi-old` GitHub repo. This directory is a flattened snapshot.

---

## Notable files in this snapshot

- `sandhi_cli/scheduler.py` — 4-operator transit engine (transit, conjunction, retrograde, natal_return)
- `sandhi_cli/workflow.py` — chart resolution + queue persistence bridge
- `sandhi_cli/chart.py` — pyswisseph chart calculation
- `Sandhi UI/src/components/CommsContent.tsx` — 1416-line alpha Comms UI (the 5-concept model)
- `migrations/` — alpha SQL schema (precursor to the MVP schema in §4 of the MVP spec)
- `docs/jhora-verification-results.md` — alpha JHora-vs-engine verification notes
- `docs/superpowers/plans/` — alpha-era implementation plans (mostly historical now)

For the canonical MVP design see `../docs/superpowers/specs/2026-04-17-sandhi-mvp-design.md`.

---

## Original alpha README (preserved below for context)

The alpha README, exactly as it was at handover:

> # Sandhi
>
> A CRM built for astrology practitioners. Manage clients, schedule appointments, and send astrologically-timed communications — all from one interface.
>
> ![Status](https://img.shields.io/badge/status-alpha-orange) ![Version](https://img.shields.io/badge/version-0.6-blue)
>
> ## Tech Stack
>
> - **Backend**: Python 3.13 + FastAPI, SQLite
> - **Frontend**: React 18 + TypeScript + Vite, Tailwind CSS v4, shadcn/ui
> - **Deployment**: Docker Compose or Azure App Service
>
> ## Run Locally (alpha — for reference only, paths now relative to `alpha-reference/`)
>
> ```bash
> cd alpha-reference
> python -m venv .venv
> source .venv/bin/activate
> pip install -r requirements.txt
> python -m sandhi_cli.api_v2
>
> cd "Sandhi UI"
> npm install
> npm run dev
> ```
