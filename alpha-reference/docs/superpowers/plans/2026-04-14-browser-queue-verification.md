# Browser Queue Verification Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Spin up Sandhi in Docker, queue astrological events via the real browser UI, and produce a results file for JHora verification.

**Architecture:** Docker Compose runs backend (FastAPI:8001) + frontend (nginx:80). We create a test client with known birth data via the API, then use Playwright MCP to queue events through the Comms tab UI exactly as a real user would. Queue results are read back from `GET /api/queue` and written to a markdown file for manual JHora cross-check.

**Tech Stack:** Docker Compose, FastAPI, Playwright MCP (browser_navigate / browser_snapshot / browser_click / browser_fill_form), `curl` for API calls.

**Note:** Disk was full before restart. After restart, Docker and tmp should be clear.

---

## File Map

| File | Role |
|------|------|
| `docker-compose.yml` | Defines backend + frontend services |
| `scripts/generate_test_data.py` | Seeds `sandhi.db` with synthetic clients/appointments |
| `sandhi_cli/api_v2.py` | `POST /api/clients`, `POST /api/queue`, `GET /api/queue` |
| `docs/jhora-verification-results.md` | **OUTPUT** — queued messages for JHora check |

---

### Task 1: Clean up Docker and verify disk

**Files:** None (system commands only)

- [ ] **Step 1: Check disk is free after restart**

```bash
df -h /
```
Expected: `/` partition has > 5 GB free. If not, run `docker system prune -f` before continuing.

- [ ] **Step 2: Remove any stale Sandhi containers and images**

```bash
docker ps -a --filter "name=sandhi" --format "{{.Names}}"
docker rm -f sandhi-backend sandhi-frontend 2>/dev/null || true
docker rmi $(docker images --filter "reference=sandhi*" -q) 2>/dev/null || true
```
Expected: Containers removed. Images removed or "no images" — no errors.

- [ ] **Step 3: Verify ephe files present (required for ephemeris)**

```bash
ls /Users/gaura/Sandhi/ephe/*.se1 | head -5
```
Expected: At least a few `.se1` files listed. If none, backend health check will fail — copy them from backup before proceeding.

---

### Task 2: Generate test data and start Docker stack

**Files:** `scripts/generate_test_data.py`, `.env`, `docker-compose.yml`

- [ ] **Step 1: Generate fresh sandhi.db**

```bash
cd /Users/gaura/Sandhi
source .venv/bin/activate
rm -f sandhi.db
python scripts/generate_test_data.py
```
Expected: `sandhi.db` created in project root. Output shows stats table with 50 clients.

- [ ] **Step 2: Set up .env if not present**

```bash
cd /Users/gaura/Sandhi
[ -f .env ] || cp .env.example .env
```
Leave `EMAIL_PROVIDER=` and `SMS_PROVIDER=` empty — dry-run mode. Messages queue but nothing sends.

- [ ] **Step 3: Start Docker stack**

```bash
cd /Users/gaura/Sandhi
docker-compose up --build -d
```
Expected: Both services start. Use `docker-compose logs -f` to watch. Proceed once you see:
```
sandhi-backend   | INFO:     Application startup complete.
```

- [ ] **Step 4: Verify backend health**

```bash
curl -s http://localhost:8001/api/now | python3 -m json.tool
```
Expected: JSON with `"status": "ok"` and current time. If 404/connection refused, check `docker logs sandhi-backend`.

- [ ] **Step 5: Verify frontend health**

```bash
curl -s -o /dev/null -w "%{http_code}" http://localhost
```
Expected: `200`

---

### Task 3: Create test client with known birth data via API

**Files:** None (API call only)

We need a client whose birth data matches the JHora test case (15/11/2000 22:27 Canberra ACT) so results can be cross-checked.

- [ ] **Step 1: Create the test client**

```bash
curl -s -X POST http://localhost:8001/api/clients \
  -H "Content-Type: application/json" \
  -d '{
    "name": "JHora Test — Gaura",
    "email": "test@sandhi.local",
    "phone": "",
    "category": "VIP",
    "birthDate": "2000-11-15",
    "birthTime": "22:27",
    "birthPlace": "Canberra ACT"
  }' | python3 -m json.tool
```
Expected: JSON response with `"id": "<number>"`. **Note the client ID** — needed in Task 4.

- [ ] **Step 2: Confirm client appears in client list**

```bash
curl -s "http://localhost:8001/api/clients?search=JHora" | python3 -m json.tool
```
Expected: Array with one client whose `name` = "JHora Test — Gaura".

---

### Task 4: Queue events via browser UI (Playwright)

**Files:** None (browser automation)

The Comms tab in the frontend is the real user-facing entry point. Use Playwright MCP to navigate and queue events exactly as a user would.

- [ ] **Step 1: Open the app in browser**

Use Playwright MCP `browser_navigate`:
```
URL: http://localhost
```
Expected: Sandhi UI loads. Take a screenshot to confirm.

- [ ] **Step 2: Navigate to Comms tab**

Use `browser_snapshot` to find the "Comms" tab button reference, then `browser_click` it.
Expected: Comms panel visible with event builder and client selector.

- [ ] **Step 3: Select the JHora test client**

In the client sidebar/selector, find and select "JHora Test — Gaura". Use `browser_snapshot` to get element refs, then click the checkbox or row.

- [ ] **Step 4: Configure Event A — Moon 6th from natal Jupiter, 1 day before (JHora baseline)**

In the event builder, set:
- Planet: **Moon**
- Operator: **Transit (→)**  
- Denominator type: **Planet** (natal planet target)
- Target planet: **Jupiter**
- House offset: **6**
- Time offset: **-1 day**
- Template: **Good Omen**

Use `browser_snapshot` to get field refs, then `browser_fill_form` / `browser_select_option` / `browser_click` for each field.

Expected: Event config shows "Moon → 6th from natal Jupiter, 1 day before".

- [ ] **Step 5: Configure Event B — Saturn 7th from natal Sun, 2 days before (far future)**

Add a second event (click "Add event" if UI supports it, or submit A first then add B). Set:
- Planet: **Saturn**
- Operator: **Transit (→)**
- Denominator type: **Planet**
- Target planet: **Sun**
- House offset: **7**
- Time offset: **-2 days**
- Template: **Saturn Return**

Expected: Second event added to the list.

- [ ] **Step 6: Configure Event C — Jupiter entering natal 1st house (return-type)**

Add a third event:
- Planet: **Jupiter**
- Operator: **Transit (→)**
- Denominator type: **House**
- Target house: **1**
- House offset: **1** (transit into house 1)
- Time offset: **-3 days**
- Template: **Good Omen**

- [ ] **Step 7: Click "Preview" or "Queue" to submit**

Use `browser_snapshot` to find the submit/queue button, then `browser_click`.
Expected: Success modal or queue count confirmation. Screenshot the result.

---

### Task 5: Read queue results from API and write verification file

**Files:** Create `docs/jhora-verification-results.md`

- [ ] **Step 1: Pull all queued messages from API**

```bash
curl -s "http://localhost:8001/api/queue?status=queued&limit=50" | python3 -m json.tool > /tmp/queue_dump.json
cat /tmp/queue_dump.json
```
Expected: Array of message objects. Each has `planet`, `operator`, `target_value`, `house_offset`, `event_date`, `scheduled_for`.

- [ ] **Step 2: Write verification results file**

Create `docs/jhora-verification-results.md` with the following structure, filling in actual values from the API response:

```markdown
# Sandhi Queue — JHora Verification Results
Generated: 2026-04-14

## Test Client
- Name: JHora Test — Gaura
- DOB: 15 Nov 2000, 22:27, Canberra ACT (sidereal Lahiri)

---

## Event A: Moon 6th from natal Jupiter, -1 day
| Field | Value |
|-------|-------|
| planet | Moon |
| operator | transit |
| target | Jupiter |
| house_offset | 6 |
| event_date | [from API] |
| scheduled_for | [from API] |
| **JHora expected event_date** | 2026-04-30 |
| **JHora expected scheduled_for** | 2026-04-29 |
| **PASS/FAIL** | ⬜ (you check) |

---

## Event B: Saturn 7th from natal Sun, -2 days
| Field | Value |
|-------|-------|
| planet | Saturn |
| operator | transit |
| target | Sun |
| house_offset | 7 |
| event_date | [from API] |
| scheduled_for | [from API] |
| **JHora expected event_date** | ⬜ (you check) |
| **PASS/FAIL** | ⬜ (you check) |

---

## Event C: Jupiter transit into natal 1st house, -3 days
| Field | Value |
|-------|-------|
| planet | Jupiter |
| operator | transit |
| target | house 1 |
| house_offset | 1 |
| event_date | [from API] |
| scheduled_for | [from API] |
| **JHora expected event_date** | ⬜ (you check) |
| **PASS/FAIL** | ⬜ (you check) |

---

## Notes
- All calculations use sidereal Lahiri ayanamsha
- Whole-sign house system
- Duration searched: 1 year from today (2026-04-14)
```

Fill `[from API]` with actual values from `queue_dump.json`.

- [ ] **Step 3: Confirm file saved**

```bash
cat docs/jhora-verification-results.md
```
Expected: File readable, all `[from API]` placeholders replaced with real dates.

---

## Self-Review Checklist

- [x] **Task 1**: Covers disk + Docker cleanup after restart
- [x] **Task 2**: Data generation + Docker startup + health checks
- [x] **Task 3**: Creates known test client so results are reproducible
- [x] **Task 4**: Full browser UI flow via Playwright — the actual user path
- [x] **Task 5**: Pulls results and writes verification file with JHora comparison columns
- [x] No placeholders — all commands are concrete, all expected outputs described
- [x] Three distinct event types (planet-from-planet, planet-from-planet different pair, planet-into-house) test different code paths

---

## After Verification

When you return results with PASS/FAIL per event:
- If Event A (Moon 6th from Jupiter) passes → JHora baseline confirmed end-to-end through UI
- If B or C fail → investigation needed in `sandhi_cli/scheduler.py` for those operator paths
