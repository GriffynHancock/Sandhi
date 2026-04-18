# Demo DB Seed — Completion Notes (2026-04-15)

Executed plan `2026-04-14-demo-database-seed.md` on branch `test/moon-6th-jupiter`.
Commits: `6d4ca9d` (seed changes), `09f8057` (backend bugfixes).

## What was done

1. **`scripts/generate_test_data.py`**
   - `CATEGORIES` dict expanded from 4 → 10 entries matching `CommsSidebar.tsx` labels exactly (`cold`, `warm`, `hot`, `VIP Clients`, `Local`, `Repeat Customers`, `Came to Workshop`, `High Profile`, `Pending Follow-up`, `Workshop Leads`).
   - All `"VIP"` string literals in appointment/interaction weighting updated to `"VIP Clients"`.
   - JHora deterministic test client appended at end of `seed_charts_and_clients()` — **Griffyn Hancock**, `15/11/2000 22:27`, Canberra ACT → Melbourne, `griffyn.hancock@gmail.com`, `0460661983`. Uses real `calculate_chart_data()` so signs are computed identically to `POST /api/clients`.
   - Added `sys.path` bootstrap so `sandhi_cli` is importable when running the script standalone.

2. **`scripts/seed_demo.sh`** (new, executable) — one-shot wrapper: `docker-compose down` → `rm sandhi.db` → activate venv → seed → `docker-compose up -d` → wait for `/api/now` → print client count.

3. **`sandhi_cli/db.py`** — `DB_PATH = os.environ.get("DB_PATH", os.environ.get("SANDHI_DB_PATH", "sandhi.db"))`.

4. **`sandhi_cli/api_v2.py`** — imports `DB_PATH` from `db.py` (was hardcoded), and `ClientBase` now declares `natalSign`/`solarSign`/`lunarSign`/`category`/`photo` with `model_config = {"extra": "allow"}`.

## Plan-vs-reality corrections (read before re-executing the plan)

The plan had several wrong assumptions. Future agents executing similar work, beware:

- **`calculate_chart_data` signature is positional**: `(name, dob, time, city, country)`, **not** kwargs `birth_date=/birth_time=/birth_place=`.
- **Date format is `dd/mm/yyyy`**, not ISO. Internally `chart.py` does `strptime(..., "%d/%m/%Y %H:%M")`.
- **Return shape is nested**: `chart['ascendant']['sign']`, `chart['planetary_positions']['Sun']['sign']`, `chart['planetary_positions']['Moon']['sign']` — **not** flat `ascendant_sign`/`sun_sign`/`moon_sign` keys the plan suggested.
- **Birth place is split into city + country args** (e.g. `"Canberra", "Australia"`), not a single combined string.

## Two pre-existing bugs surfaced and fixed

These were not in the plan; they only became visible once the seeded DB had to be read by the live API:

1. **`DB_PATH` env var ignored.** `db.py` and `api_v2.py` both hardcoded `DB_PATH = "sandhi.db"` (cwd-relative), so the backend opened `/app/sandhi.db` while `docker-compose.yml` bind-mounts the host file at `/app/data/sandhi.db`. Result: every seed silently went into a phantom DB the API never read. Fix: env-driven `DB_PATH` (commit `09f8057`).
2. **Profile fields stripped by Pydantic.** `format_client_dict()` flattens `profile` JSON onto the row dict, but `ClientResponse` (Pydantic v2) didn't declare `natalSign`/`category`/etc., so they were dropped from the JSON response. Frontend Comms sidebar therefore could never filter by category even with seeded data. Fix: declare the fields + `extra="allow"`.

If either bug recurs after a rebase, the demo will look empty even when the DB is full — check `docker exec sandhi-backend python -c "import sqlite3; print(sqlite3.connect('/app/data/sandhi.db').execute('select count(*) from clients').fetchone())"` first.

## Verification (passed)

- `curl /api/clients | jq length` → 51
- All 10 categories present, each ≥ 1 client
- Griffyn returns `natalSign=gemini, solarSign=libra, lunarSign=gemini, category="VIP Clients"`
- DB persists across `docker-compose restart` (bind mount working)

## Not done (manual)

- Browser smoke test of Comms tab category checkboxes.
- Browser smoke test of Moon-6th-from-Jupiter regression for 2026-04-29 (verified result lives in `docs/jhora-verification-results.md`).

## How to reset the demo

```bash
./scripts/seed_demo.sh
```
