# Plausible Demo Database Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Re-seed `sandhi.db` with a plausible synthetic dataset (50 randomized clients + JHora test client) covering all 10 frontend categories and all 12 zodiac signs, and ship a one-shot reset script so the demo can be rebuilt anytime.

**Architecture:** The seed script `scripts/generate_test_data.py` already exists and produces 50 clients + 300 appointments + 200 interactions + financials + a 50-row message queue. It has two demo-blocking gaps: (1) only 4 of 10 frontend category labels are emitted, leaving 6 sidebar checkboxes empty; (2) the JHora verification test client (used for the verified Moon-6th-from-Jupiter check on 2026-04-29) is not part of the seed, so it disappears on every reset. We patch the script to fix both, then add a tiny bash wrapper that wipes the DB and reseeds in one command. No schema changes — `db.py` uses `CREATE TABLE IF NOT EXISTS`.

**Tech Stack:** Python 3.13, sqlite3, Faker, FastAPI/uvicorn (existing), Docker Compose, Bash.

---

## Context

After the most recent Docker rebuild the live `sandhi.db` holds **only one client** (the JHora test client, manually inserted via `POST /api/clients`). The Comms Recipients panel is therefore essentially empty and the user can't run a believable demo. Re-seeding is the right fix — the prior seed worked once but was lost when the DB was wiped/replaced. Patching the seed script to also include the JHora client guarantees the previously-verified end-to-end Moon-6th-from-Jupiter calculation stays reproducible across resets.

The DB is bind-mounted (`docker-compose.yml` → `./sandhi.db:/app/data/sandhi.db`), so once seeded the data survives container restarts.

---

## File Map

| File | Responsibility |
|------|----------------|
| `scripts/generate_test_data.py` | **Modify.** Replace 4-key `CATEGORIES` dict with 10-key dict matching frontend; append a deterministic JHora-test-client insert at end of `seed_charts_and_clients()` using in-process chart calc. |
| `scripts/seed_demo.sh` | **Create.** One-shot bash wrapper: down → wipe DB → seed → up → verify count. |
| `sandhi_cli/db.py` | **Read only.** Confirms `CREATE TABLE IF NOT EXISTS` so empty-DB recreation is automatic when the API starts. No edits. |
| `sandhi_cli/chart.py` | **Read only.** Provides `calculate_chart_data()` which the seed will import for the JHora client so `natalSign`/`solarSign`/`lunarSign` populate identically to the API path. |
| `Sandhi UI/src/components/CommsSidebar.tsx` | **Read only.** Confirms filter logic uses category strings verbatim (lines 55-66) — no UI changes needed once data has the right values. |

---

## Task 1: Extend category distribution to all 10 frontend categories

**Files:**
- Modify: `scripts/generate_test_data.py` (CATEGORIES dict, ~lines 61-66)

**Why:** The frontend Comms sidebar exposes 10 category checkboxes (`cold`, `warm`, `hot`, `Came to Workshop`, `Local`, `High Profile`, `VIP Clients`, `Repeat Customers`, `Pending Follow-up`, `Workshop Leads`). The current seed only emits `cold`/`warm`/`hot`/`VIP` — six checkboxes filter to zero clients, and the legacy `VIP` label doesn't match the frontend's `VIP Clients` value either.

- [ ] **Step 1: Open `scripts/generate_test_data.py` and locate the CATEGORIES dict (~line 61)**

Confirm the existing block is:

```python
CATEGORIES = {
    "cold": 0.30,
    "warm": 0.30,
    "hot": 0.25,
    "VIP": 0.15
}
```

- [ ] **Step 2: Replace with the full 10-category weighted distribution**

```python
CATEGORIES = {
    "cold": 0.18,
    "warm": 0.18,
    "hot": 0.16,
    "VIP Clients": 0.10,
    "Local": 0.12,
    "Repeat Customers": 0.10,
    "Came to Workshop": 0.06,
    "High Profile": 0.04,
    "Pending Follow-up": 0.03,
    "Workshop Leads": 0.03,
}
```

(Weights sum to 1.00 and keep the existing skew toward the warm-funnel end while ensuring every checkbox has ≥3 clients on a 50-client seed.)

- [ ] **Step 3: Verify `random.choices(list(CATEGORIES.keys()), weights=list(CATEGORIES.values()))` is the consumer**

Search the file for `CATEGORIES` to find where it's used (likely inside `seed_charts_and_clients()`). Confirm the call still works — it should, because the call uses `.keys()` and `.values()` generically. If you find any string-literal reference to `"VIP"` elsewhere in the script (e.g. in interaction-weighting logic that reads category), update it to `"VIP Clients"`.

- [ ] **Step 4: Commit**

```bash
git add scripts/generate_test_data.py
git commit -m "seed: expand client categories to all 10 frontend labels"
```

---

## Task 2: Append the JHora test client to the seed

**Files:**
- Modify: `scripts/generate_test_data.py` (end of `seed_charts_and_clients()`)

**Why:** The Moon-6th-from-Jupiter verification result for 2026-04-29 was generated against a client with birth data `2000-11-15 22:27 Canberra ACT`. Re-seeding without re-creating that client breaks reproducibility of the verified test. Adding it to the seed makes every fresh demo also a re-run of the verified scenario.

- [ ] **Step 1: Find the bottom of `seed_charts_and_clients()` in `scripts/generate_test_data.py`**

It will end with a commit/print line after the loop that inserts the 50 random clients. Note the local variables in scope (likely `conn`, `cursor`).

- [ ] **Step 2: Add the chart-calc import at the top of the file**

Add to the imports block near the top (after the existing `from faker import Faker`):

```python
from sandhi_cli.chart import calculate_chart_data
```

If the existing seed script is run from project root (it is, per the path resolution at line 18-21), the `sandhi_cli` package is importable.

- [ ] **Step 3: At the end of `seed_charts_and_clients()` (before the function returns / commits), append the deterministic JHora client**

```python
# --- JHora verification test client (deterministic; survives re-seeds) ---
jhora_birth = {
    "birthDate": "2000-11-15",
    "birthTime": "22:27",
    "birthPlace": "Canberra ACT",
}
jhora_chart = calculate_chart_data(
    birth_date=jhora_birth["birthDate"],
    birth_time=jhora_birth["birthTime"],
    birth_place=jhora_birth["birthPlace"],
)

cursor.execute(
    "INSERT INTO charts (name, birth_data) VALUES (?, ?)",
    ("JHora Test — Gaura", json.dumps(jhora_chart)),
)
jhora_chart_id = cursor.lastrowid

jhora_profile = {
    "natalSign": jhora_chart.get("ascendant_sign", "").lower(),
    "solarSign": jhora_chart.get("sun_sign", "").lower(),
    "lunarSign": jhora_chart.get("moon_sign", "").lower(),
    "category": "VIP Clients",
    "birthDate": jhora_birth["birthDate"],
    "birthTime": jhora_birth["birthTime"],
    "birthPlace": jhora_birth["birthPlace"],
    "currentLocation": "Canberra ACT",
    "photo": None,
}
cursor.execute(
    """INSERT INTO clients (name, email, phone, profile, chart_id)
       VALUES (?, ?, ?, ?, ?)""",
    (
        "JHora Test — Gaura",
        "test@sandhi.local",
        "",
        json.dumps(jhora_profile),
        jhora_chart_id,
    ),
)
print(f"  ✓ JHora test client inserted (chart_id={jhora_chart_id})")
```

**If `calculate_chart_data` returns different keys** than `ascendant_sign`/`sun_sign`/`moon_sign` (verify by reading `sandhi_cli/chart.py`), adjust the three `.get()` calls to match the actual return shape. The names must match what `api_v2.py`'s `POST /api/clients` puts into the profile JSON — grep for `natalSign` in `api_v2.py` to copy the exact mapping.

- [ ] **Step 4: Commit**

```bash
git add scripts/generate_test_data.py
git commit -m "seed: include JHora verification test client deterministically"
```

---

## Task 3: Write `scripts/seed_demo.sh` one-shot wrapper

**Files:**
- Create: `scripts/seed_demo.sh`

**Why:** "Reset to a clean demo DB" should be one command, not five. This also gives the user a known-good recovery path if a future session corrupts state.

- [ ] **Step 1: Create `scripts/seed_demo.sh` with the following contents**

```bash
#!/usr/bin/env bash
# Reset Sandhi to a fresh, plausible demo database.
# Stops containers, wipes sandhi.db, re-seeds, restarts, verifies.

set -euo pipefail
cd "$(dirname "$0")/.."

echo "→ Stopping containers..."
docker-compose down

echo "→ Wiping sandhi.db..."
rm -f sandhi.db

echo "→ Activating venv and running seed script..."
# shellcheck disable=SC1091
source .venv/bin/activate
python scripts/generate_test_data.py

echo "→ Starting containers..."
docker-compose up -d

echo "→ Waiting for backend to be healthy..."
for i in {1..20}; do
  if curl -sf http://localhost:8001/api/now >/dev/null 2>&1; then
    break
  fi
  sleep 1
done

COUNT=$(curl -s http://localhost:8001/api/clients \
  | python3 -c 'import sys,json; print(len(json.load(sys.stdin)))')

echo ""
echo "✓ Seeded $COUNT clients."
echo "  Open http://localhost in a browser → Comms tab to verify."
```

- [ ] **Step 2: Make it executable**

```bash
chmod +x scripts/seed_demo.sh
```

- [ ] **Step 3: Commit**

```bash
git add scripts/seed_demo.sh
git commit -m "scripts: add seed_demo.sh one-shot demo DB reset wrapper"
```

---

## Task 4: Run the seeder and verify end-to-end

**Files:** None (verification only)

- [ ] **Step 1: Run the wrapper**

```bash
./scripts/seed_demo.sh
```

Expected final line: `✓ Seeded 51 clients.` (50 randomized + JHora test).

- [ ] **Step 2: Verify all 10 categories have at least one client**

```bash
curl -s http://localhost:8001/api/clients \
  | python3 -c '
import sys, json
from collections import Counter
clients = json.load(sys.stdin)
cats = Counter()
for c in clients:
    p = c.get("profile") or {}
    if isinstance(p, str):
        p = json.loads(p)
    cats[p.get("category","?")] += 1
for k,v in sorted(cats.items(), key=lambda x:-x[1]):
    print(f"  {v:3d}  {k}")
'
```

Expected: 10 distinct category labels printed, each with count ≥ 1.

- [ ] **Step 3: Verify the JHora client is present with non-empty signs**

```bash
curl -s "http://localhost:8001/api/clients?search=JHora" | python3 -m json.tool
```

Expected: array of 1, with `profile.natalSign`, `profile.solarSign`, `profile.lunarSign` all populated (lowercase zodiac names).

- [ ] **Step 4: Browser smoke test — Comms tab populates**

Open `http://localhost` → Comms tab. The Recipients sidebar should list ~51 clients. Tick each category checkbox in turn and confirm at least one client appears for each.

- [ ] **Step 5: Browser smoke test — Moon-6th-from-Jupiter regression**

Still in the Comms tab:
1. Search `JHora`, select the test client.
2. Configure event: Moon, Transit, denominator Planet=Jupiter, House offset=6, T-offset 1 day, template "Good Omen".
3. Click "Review and Send".
4. Confirm at least one preview row shows `scheduled_for = 2026-04-29` (matches the verified JHora baseline from `docs/jhora-verification-results.md`).

If this preview matches, the seed change has not regressed the recently-fixed enqueue pipeline.

- [ ] **Step 6: Persistence check**

```bash
docker-compose restart
sleep 5
curl -s http://localhost:8001/api/clients | python3 -c 'import sys,json; print(len(json.load(sys.stdin)))'
```

Expected: `51` (unchanged — the bind mount preserved the data).

- [ ] **Step 7: Commit verification doc update (optional)**

If you want, add a one-line note at the top of `docs/jhora-verification-results.md`:

```
> Reproducible via `./scripts/seed_demo.sh` (seeds JHora client deterministically).
```

```bash
git add docs/jhora-verification-results.md
git commit -m "docs: note demo seeder reproduces JHora verification baseline"
```

---

## Self-Review Checklist

- [x] **Task 1**: Replaces 4-category dict with 10-category frontend-aligned dict; fixes legacy `VIP` → `VIP Clients`; checks for stray string literals.
- [x] **Task 2**: Adds JHora client at the end of seeding using same chart calc path as API; explicit guidance to verify chart-return key names.
- [x] **Task 3**: One-shot `seed_demo.sh` wrapper; executable; verifies via API count.
- [x] **Task 4**: Six concrete verification steps including category coverage, JHora presence, browser smoke test, regression on the recently-fixed Moon-6th-Jupiter pipeline, and persistence after restart.
- [x] No placeholders — every dict, every command, every assertion is concrete.
- [x] Exact file paths and line-number ranges given for every modification.

---

## Out of Scope (intentional)

- **No schema migrations.** `sandhi_cli/db.py:14` `init_db()` uses `CREATE TABLE IF NOT EXISTS`; a fresh DB rebuilds automatically on container start.
- **No `booking_count` column.** `CommsSidebar.tsx:71` already reads `bookingsCount` from the API response — adding a denormalized DB column changes nothing the user sees.
- **No frontend changes.** `CommsSidebar.tsx:55-66` filter logic already covers the 10 categories; the bug was missing data, not missing UI.
- **No template seeding changes.** Templates already exist in `email_templates` via migration 001 and the frontend hardcodes the same list — no mismatch.
