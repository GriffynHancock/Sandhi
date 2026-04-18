# Moon 6th From Natal Jupiter Queue Test — Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Verify that the comms queue system correctly identifies Moon entering the 6th sign from natal Jupiter (~April 30, 2026) and enqueues a message scheduled for April 29, 2026 (1 day prior), given birth data for 15/11/2000 22:27 Canberra ACT.

**Architecture:** Three-layer test — (1) natal chart accuracy for the given birth data, (2) scheduler transit detection returning the correct date, (3) end-to-end enqueue producing a DB row with `scheduled_for = 2026-04-29`. Each layer is independently testable. Bugs found at each layer are fixed before proceeding.

**Tech Stack:** Python 3.13, pytest, swisseph (pyswisseph), sqlite3, sandhi_cli.chart / scheduler / workflow / queue

---

## Background: What "6th from natal Jupiter" means in this codebase

`scheduler._check_condition_at_time` with:
- `planet` = "Moon"
- `operator` = "transit"
- `target_type` = "planet"
- `target_value` = "Jupiter"
- `house_offset` = 6

Computes:
```python
natal_p_house = get_house_number(asc_sign_index, jupiter_sign_id)  # Jupiter's whole-sign house
target_house_num = (natal_p_house + 6 - 2) % 12 + 1               # = (H + 4) % 12 + 1
# Then checks: Moon's current house == target_house_num
```

This is equivalent to: target sign = (jupiter_sign_index + 5) % 12 (count 5 signs forward from Jupiter's sign, inclusive = "6th from Jupiter").

**Verification:** If Jupiter is in sign index J, the target sign is (J+5)%12. On April 30, 2026 JHora says Moon enters that sign. The test must confirm this.

---

## File Map

| File | Action | Purpose |
|------|---------|---------|
| `tests/test_moon_6th_jupiter.py` | **Create** | All tests for this feature |
| `sandhi_cli/scheduler.py:28-29` | **May fix** | Cast `house_offset` to int to guard against string input |
| `sandhi_cli/workflow.py:enqueue_for_client` | **May fix** | Ensure `houseOffset` is cast to int when mapping |

---

## Task 1: Verify natal chart — Jupiter's position for birth data

**Files:**
- Create: `tests/test_moon_6th_jupiter.py`

- [ ] **Step 1: Write the failing test (chart layer)**

```python
# tests/test_moon_6th_jupiter.py
"""
End-to-end test: Moon transiting 6th from natal Jupiter
Birth data: 15/11/2000 22:27 Canberra ACT
JHora baseline: Moon enters 6th from natal Jupiter on April 30, 2026
Expected queue: message scheduled_for = 2026-04-29 (1 day before)
"""
import pytest
from datetime import datetime, date
from sandhi_cli.chart import calculate_chart_data, SIGNS

# Birth data constants
DOB = "15/11/2000"
TOB = "22:27"
CITY = "Canberra"
COUNTRY = "Australia"

# JHora baseline
TRANSIT_DATE = date(2026, 4, 30)
EXPECTED_SEND_DATE = date(2026, 4, 29)


@pytest.fixture(scope="module")
def natal_chart():
    """Calculate natal chart for user's birth data. Module-scoped to avoid repeated geocoding."""
    return calculate_chart_data("TestUser", DOB, TOB, CITY, COUNTRY)


def test_natal_chart_calculates_successfully(natal_chart):
    """Chart calculation returns required keys."""
    assert "planetary_positions" in natal_chart
    assert "ascendant" in natal_chart
    assert "Jupiter" in natal_chart["planetary_positions"]
    assert "Moon" in natal_chart["planetary_positions"]


def test_natal_jupiter_has_valid_sign(natal_chart):
    """Jupiter has a valid sidereal sign in the chart."""
    jupiter = natal_chart["planetary_positions"]["Jupiter"]
    assert jupiter["sign"] in SIGNS
    assert 0 <= jupiter["sign_id"] <= 11
    print(f"\n[INFO] Natal Jupiter: {jupiter['sign']} (sign_id={jupiter['sign_id']}, house={jupiter['house']})")


def test_sixth_from_jupiter_sign_identified(natal_chart):
    """The 6th sign from natal Jupiter can be calculated and is valid."""
    jupiter_sign_id = natal_chart["planetary_positions"]["Jupiter"]["sign_id"]
    sixth_from_sign_id = (jupiter_sign_id + 5) % 12
    sixth_from_sign = SIGNS[sixth_from_sign_id]
    print(f"\n[INFO] Jupiter in {SIGNS[jupiter_sign_id]}, 6th from Jupiter = {sixth_from_sign}")
    assert sixth_from_sign in SIGNS
```

- [ ] **Step 2: Run test to verify it fails (geocoding not mocked, may pass outright)**

```bash
cd /Users/gaura/Sandhi
source .venv/bin/activate
pytest tests/test_moon_6th_jupiter.py::test_natal_chart_calculates_successfully -v -s
```

Expected: PASS or geocoding network error. If network error, skip to Task 4 fix.

- [ ] **Step 3: Run all chart tests**

```bash
pytest tests/test_moon_6th_jupiter.py -k "natal" -v -s
```

Expected: All PASS. If fail, inspect error and fix (likely geocoding or ephemeris path issue).

- [ ] **Step 4: Commit**

```bash
git add tests/test_moon_6th_jupiter.py docs/superpowers/plans/2026-04-14-moon-6th-jupiter-queue-test.md
git commit -m "test: add natal chart verification for moon-6th-jupiter test"
```

---

## Task 2: Verify scheduler finds Moon entering 6th from Jupiter around April 30, 2026

**Files:**
- Modify: `tests/test_moon_6th_jupiter.py` (append tests)

- [ ] **Step 1: Append scheduler test to the file**

Add after the existing tests in `tests/test_moon_6th_jupiter.py`:

```python
def test_scheduler_finds_moon_transit_near_april_30(natal_chart):
    """
    Scheduler finds Moon entering 6th from natal Jupiter within 2 days of April 30, 2026.
    Uses JHora-verified date as the acceptance window.
    2-day tolerance covers the ~30-minute binary-search precision and any sub-day timezone offset.
    """
    from sandhi_cli.scheduler import find_event_dates

    event_config = {
        'planet': 'Moon',
        'operator': 'transit',
        'target_type': 'planet',
        'target_value': 'Jupiter',
        'house_offset': 6,
    }

    # Scan from April 15 so we catch April 30 without running from now()
    start = datetime(2026, 4, 15)
    dates = find_event_dates(natal_chart, event_config, duration_days=30, start_date=start)

    assert len(dates) > 0, "No transit dates found in April-May 2026 window"

    # At least one date should be within 2 days of April 30
    near = [d for d in dates if abs((d.date() - TRANSIT_DATE).days) <= 2]
    assert len(near) > 0, (
        f"No date within 2 days of {TRANSIT_DATE}. Found: {[d.date() for d in dates]}"
    )
    print(f"\n[INFO] Moon 6th-from-Jupiter transit dates found: {[d.date() for d in dates]}")
    print(f"[INFO] Closest to April 30: {min(dates, key=lambda d: abs((d.date() - TRANSIT_DATE).days)).date()}")


def test_scheduler_event_date_is_april_30(natal_chart):
    """
    The FIRST transit date found from April 15 onwards is April 29 or 30, 2026.
    (Strict test against JHora baseline.)
    """
    from sandhi_cli.scheduler import find_event_dates

    event_config = {
        'planet': 'Moon',
        'operator': 'transit',
        'target_type': 'planet',
        'target_value': 'Jupiter',
        'house_offset': 6,
    }

    start = datetime(2026, 4, 15)
    dates = find_event_dates(natal_chart, event_config, duration_days=30, start_date=start)

    assert len(dates) > 0, "No transit dates found"
    first = dates[0].date()
    assert first in (date(2026, 4, 29), date(2026, 4, 30), date(2026, 5, 1)), (
        f"First transit date {first} not within expected window (Apr 29 – May 1). "
        f"Check JHora baseline or sidereal settings."
    )
```

- [ ] **Step 2: Run scheduler tests**

```bash
pytest tests/test_moon_6th_jupiter.py -k "scheduler" -v -s
```

Expected: PASS. If fail:
- "No transit dates found" → house_offset not triggering (see Task 3 fix)
- Date is wrong by >2 days → ayanamsa mismatch or sign-index off-by-one (see Task 3 fix)

- [ ] **Step 3: Commit if passing**

```bash
git add tests/test_moon_6th_jupiter.py
git commit -m "test: verify scheduler finds Moon 6th-from-Jupiter near April 30"
```

---

## Task 3: Fix scheduler house_offset type safety (if Task 2 fails)

Only perform this task if Task 2 tests fail with "No transit dates found" or arithmetic error.

**Files:**
- Modify: `sandhi_cli/scheduler.py:28-30`

- [ ] **Step 1: Identify the bug**

Run with debug print:
```bash
python -c "
import sys; sys.path.insert(0,'.')
from sandhi_cli.scheduler import find_event_dates
from sandhi_cli.chart import calculate_chart_data
chart = calculate_chart_data('T','15/11/2000','22:27','Canberra','Australia')
cfg = {'planet':'Moon','operator':'transit','target_type':'planet','target_value':'Jupiter','house_offset':6}
from datetime import datetime
dates = find_event_dates(chart, cfg, duration_days=30, start_date=datetime(2026,4,15))
print('Dates:', dates)
"
```

- [ ] **Step 2: Fix house_offset cast in scheduler.py**

In `sandhi_cli/scheduler.py`, find the `elif target_type == "planet":` block (~line 25-31):

```python
        elif target_type == "planet":
            natal_p_sign_index = natal_positions[target_value]['sign_id']
            natal_p_house = get_house_number(asc_sign_index, natal_p_sign_index)
            
            if house_offset:
                target_house_num = (natal_p_house + int(house_offset) - 2) % 12 + 1
            else:
                target_house_num = natal_p_house
            
            if get_house_number(asc_sign_index, p_sign_index) == target_house_num:
                return True
```

Change `house_offset` to `int(house_offset)` in the arithmetic line.

- [ ] **Step 3: Fix house_offset cast in workflow.py**

In `sandhi_cli/workflow.py`, the `enqueue_for_client` function maps the event config:

```python
            mapped_event = {
                'planet': event_config.get('planet'),
                'operator': event_config.get('operator'),
                'target_type': event_config.get('targetType'),
                'target_value': event_config.get('target'),
                'house_offset': int(event_config['houseOffset']) if event_config.get('houseOffset') else None,
                't_offset_value': event_config.get('tOffsetValue'),
                't_offset_unit': event_config.get('tOffsetUnit'),
            }
```

Same change in `preview_for_client`.

- [ ] **Step 4: Re-run Task 2 tests**

```bash
pytest tests/test_moon_6th_jupiter.py -k "scheduler" -v -s
```

Expected: PASS

- [ ] **Step 5: Commit fixes**

```bash
git add sandhi_cli/scheduler.py sandhi_cli/workflow.py
git commit -m "fix: cast house_offset to int in scheduler and workflow to prevent type error"
```

---

## Task 4: End-to-end — enqueue produces message scheduled for April 29, 2026

**Files:**
- Modify: `tests/test_moon_6th_jupiter.py` (append end-to-end test)
- Modify: `tests/conftest.py` (if additional fixture needed)

- [ ] **Step 1: Append end-to-end test**

Add to `tests/test_moon_6th_jupiter.py`:

```python
def test_enqueue_moon_6th_jupiter_schedules_april_29(test_db, create_test_client, natal_chart):
    """
    End-to-end: Create a client with user birth data, call enqueue_for_client with
    'Moon 6th from natal Jupiter, 1 day before' config, and verify the queued message
    has scheduled_for = 2026-04-29.
    
    This is the JHora-verified acceptance test.
    """
    import json
    from sandhi_cli.workflow import enqueue_for_client
    from sandhi_cli import queue

    # Create client with birth data stored in profile JSON
    client_id = create_test_client(
        name="JHora Test User",
        profile=json.dumps({
            "birthDate": "2000-11-15",
            "birthTime": "22:27",
            "birthPlace": "Canberra ACT",
        })
    )

    event_config = {
        'planet': 'Moon',
        'operator': 'transit',
        'targetType': 'planet',    # frontend field name (mapped by workflow)
        'target': 'Jupiter',       # frontend field name (mapped by workflow)
        'houseOffset': 6,
        'tOffsetValue': -1,
        'tOffsetUnit': 'days',
        'templateId': 'good-omen-1',
        'priority': 10,
    }

    result = enqueue_for_client(
        client_id=client_id,
        events=[event_config],
    )

    # Workflow must succeed
    assert result['status'] == 'success', f"Workflow error: {result}"
    assert result['messageCount'] == 1, f"Expected 1 message, got: {result}"

    # Verify queued message
    msg_id = result['messageIds'][0]
    msg = queue.get_message(msg_id)

    assert msg is not None
    assert msg['status'] == 'queued'
    assert msg['planet'] == 'Moon'
    assert msg['operator'] == 'transit'
    assert msg['target_value'] == 'Jupiter'
    assert msg['house_offset'] == 6

    # Core assertion: scheduled_for must be April 29, 2026
    assert msg['scheduled_for'] is not None, "scheduled_for is None — event date not found"
    scheduled_date = datetime.fromisoformat(msg['scheduled_for']).date()
    assert scheduled_date == EXPECTED_SEND_DATE, (
        f"Message scheduled for {scheduled_date}, expected {EXPECTED_SEND_DATE}.\n"
        f"event_date in msg: {msg.get('event_date')}\n"
        f"Full message: {msg}"
    )
    print(f"\n[PASS] Message queued for {scheduled_date} (event_date={msg.get('event_date')})")
```

- [ ] **Step 2: Run the end-to-end test**

```bash
pytest tests/test_moon_6th_jupiter.py::test_enqueue_moon_6th_jupiter_schedules_april_29 -v -s
```

Expected: PASS. 

If fail with "Client not found" → `create_test_client` fixture doesn't persist through workflow's `get_db()` call — see Step 3.

If fail with "Insufficient birth data" → profile JSON key format mismatch — see Step 4.

If fail with wrong date → scheduler found a different ingress — see Step 5.

- [ ] **Step 3 (if needed): Fix DB isolation for workflow tests**

The workflow calls `get_db()` from `sandhi_cli.db`, which uses its own `DB_PATH`. The `test_db` fixture patches `api_v2.DB_PATH` and `db_module.DB_PATH`. Verify `workflow.py`'s import chain reaches the same patched `DB_PATH`.

In `sandhi_cli/workflow.py`, `get_db` is imported from `.db`. Ensure the conftest also patches `sandhi_cli.workflow`:

In `tests/conftest.py`, inside the `test_db` fixture, add:
```python
import sandhi_cli.workflow as workflow_module
monkeypatch.setattr(workflow_module, "get_db", lambda: sqlite3.connect(test_db_path, check_same_thread=False))
```

Or simpler — patch `sandhi_cli.db.DB_PATH` (already done) and ensure `sandhi_cli.db.get_db` uses the module-level `DB_PATH` variable, not a cached value.

Check `sandhi_cli/db.py`:
```python
def get_db():
    conn = sqlite3.connect(DB_PATH)  # uses module-level var
```

If `DB_PATH` is module-level and monkeypatched, this will work. Confirm and move on.

- [ ] **Step 4 (if needed): Fix birth data format in profile parsing**

The workflow's `_get_chart_for_client` reads `profile.birthDate` as `YYYY-MM-DD` then converts:
```python
bd_dt = datetime.strptime(birth_date, "%Y-%m-%d")
dob_formatted = bd_dt.strftime("%d/%m/%Y")
```

And `birthPlace` is split on comma:
```python
place_parts = birth_place.split(",")
city = place_parts[0].strip()
country = place_parts[1].strip() if len(place_parts) > 1 else "Australia"
# ACT suffix handling:
au_states = ["ACT", "NSW", ...]
if any(city.endswith(state) for state in au_states) and len(place_parts) == 1:
    country = "Australia"
    for state in au_states:
        if city.endswith(state):
            city = city.replace(state, "").strip()
```

So `"Canberra ACT"` → city = `"Canberra"`, country = `"Australia"`. This is correct.

If geocoding fails in the test environment, the test will error. Add a pytest mark to skip if network is unavailable:

```python
@pytest.mark.integration
def test_enqueue_moon_6th_jupiter_schedules_april_29(test_db, create_test_client, natal_chart):
    ...
```

Run with: `pytest tests/test_moon_6th_jupiter.py -m integration -v -s`

- [ ] **Step 5 (if needed): Debug wrong scheduled date**

If `scheduled_date != 2026-04-29`, check what event_date was found:

```bash
python -c "
import sys; sys.path.insert(0,'.')
from sandhi_cli.scheduler import find_event_dates, calculate_send_date
from sandhi_cli.chart import calculate_chart_data
from datetime import datetime

chart = calculate_chart_data('T','15/11/2000','22:27','Canberra','Australia')
cfg = {'planet':'Moon','operator':'transit','target_type':'planet','target_value':'Jupiter','house_offset':6}
start = datetime(2026, 4, 1)
dates = find_event_dates(chart, cfg, duration_days=60, start_date=start)
for d in dates:
    send = calculate_send_date(d, -1, 'days')
    print(f'  event={d.date()}  send={send.date()}')
"
```

If event date is April 30 but send date is wrong: check `calculate_send_date` with offset -1.
If event date is different: chart's Jupiter sign is different from JHora — check ayanamsa year epoch.

- [ ] **Step 6: Run the full test suite**

```bash
pytest tests/test_moon_6th_jupiter.py -v -s
```

Expected: All 6 tests PASS.

- [ ] **Step 7: Commit**

```bash
git add tests/test_moon_6th_jupiter.py sandhi_cli/scheduler.py sandhi_cli/workflow.py
git commit -m "test: end-to-end moon 6th from natal Jupiter queues message for April 29 2026"
```

---

## Task 5: Push branch and open PR

- [ ] **Step 1: Run full existing test suite to check for regressions**

```bash
pytest tests/ -v --ignore=tests/test_moon_6th_jupiter.py -x
```

Expected: All pass (or same failures as before this branch).

- [ ] **Step 2: Push branch**

```bash
git push -u origin test/moon-6th-jupiter
```

- [ ] **Step 3: Open PR**

```bash
gh pr create --base Sandhi-Alpha-0.6 --head test/moon-6th-jupiter \
  --title "test: Moon 6th from natal Jupiter → queue April 29, 2026" \
  --body "JHora-verified transit test. Confirms enqueue_for_client produces scheduled_for=2026-04-29 given birth data 15/11/2000 22:27 Canberra ACT."
```

---

## Known Risk: Geocoding in tests

`calculate_chart_data` calls Nominatim (OSM) for geocoding. In CI or offline environments this will fail. The `natal_chart` fixture is `scope="module"` to call it once. If the tests need to run fully offline, the next step would be to cache the chart result or hardcode coordinates — but that's out of scope for this plan.
