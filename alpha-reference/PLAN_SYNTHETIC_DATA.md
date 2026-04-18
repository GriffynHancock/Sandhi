# Synthetic Data Strategy Review — Sandhi Demo

**Status:** Review
**Date:** 2026-04
**Script:** `scripts/generate_test_data.py`

---

## 1. What the Script Currently Does Well

- **50 diverse clients** with randomised names across multiple locales (en_AU, en_IN, en_US, etc.)
- **300 appointments** (Feb–Jun 2026) with realistic service types and locations
- **200 interactions** weighted by client category (VIP gets 4×, hot 3×, warm 2×, cold 1×)
- **Financial records** with per-service pricing, payment methods, and invoice IDs
- **Locations table** seeded with 100+ global cities covering Australia, USA, UK, India, etc.
- **Data integrity checks** at end of run (orphan detection, sign coverage, date validation)

---

## 2. Issues Found

### 2.1 Schema Mismatch — `message_queue` vs `seed_message_queue`

The `seed_message_queue()` function inserts into a `message_queue` table using columns:
```python
(chart_id, planet, operator, target_type, target_value,
 t_offset_value, t_offset_unit, template_name, message_text, send_date, status)
```

But the actual production table (from `migrations/001_message_queue.sql`) has different columns:
- `client_id` (not `chart_id`) — **wrong foreign key**
- `subject`, `body` (not `message_text`) — **wrong column names**
- `scheduled_for` (not `send_date`) — **wrong column name**
- `template_id` (not `template_name`) — **wrong column name**
- `priority` — **missing from seed**

**Fix required:** Update `seed_message_queue()` to match the production schema and use `client_id` instead of `chart_id`.

### 2.2 `queued_mail` Table No Longer Exists

`seed_queued_mail()` inserts into `queued_mail` which is a legacy table — the production system now uses `message_queue`. This function will fail or silently insert into a dead table.

**Fix:** Remove `seed_queued_mail()` entirely or replace with valid `message_queue` inserts.

### 2.3 `routines` Table Insert Is For Legacy Schema

`seed_routines()` inserts into a `routines` table that may not exist in the current schema. The app currently stores routines in `localStorage` via `CommsContext`, not the database.

**Fix:** Remove `seed_routines()` or skip silently if table doesn't exist.

### 2.4 Charts Have No Actual Calculations

`generate_birth_data()` produces random planetary positions (not calculated). This means:
- Chart data is not astrologically accurate
- The `workflow.py` engine will still use the real ephemeris for queue calculations, but the chart display on the client profile will show synthetic/random values
- For demo purposes this is acceptable for most clients, but the **Griffyn Hancock** profile (client ID 1) uses real chart images from Figma — that client must be seeded with real birth data separately

**Fix for demo:** Keep the random chart data for non-hero clients, but ensure Griffyn Hancock's record isn't overwritten by the seed script.

### 2.5 No Queued Messages With Real Content

The generated messages don't have real subject/body content. The queue browser UI now displays subject lines — generic content like `"Astrological alert for John Smith: Mars trine Libra"` looks weak in a demo.

**Fix:** Populate subject/body using the template strings from `MESSAGE_TEMPLATES`:
```python
template = random.choice(MESSAGE_TEMPLATES)
subject = template["subject"].replace("{{name}}", client["name"])
body = template["body"].replace("{{name}}", client["name"])
```

### 2.6 Appointment Date Range Is Hardcoded to Feb–Jun 2026

```python
start_date = datetime(2026, 2, 1)
end_date = datetime(2026, 6, 30)
```

This will produce stale "past" appointments after June 2026. The calendar now shows the real current month, so all generated appointments will appear in the past.

**Fix:** Use `datetime.now()` as a reference:
```python
start_date = datetime.now() - timedelta(days=60)  # 2 months past
end_date = datetime.now() + timedelta(days=120)   # 4 months future
```

This ensures the calendar always shows some upcoming appointments.

### 2.7 Client Photos Use `pravatar.cc`

```python
"photo": f"https://i.pravatar.cc/300?u={email}"
```

`pravatar.cc` generates consistent but cartoon-style avatar images. For a demo, these work fine but may feel generic.

**Alternative options:**
- `https://api.dicebear.com/9.x/personas/svg?seed={name}` — more professional looking
- Upload a set of real stock photos to local storage and reference them

---

## 3. Recommendations for Demo-Ready Data

### 3.1 Priority Fixes (do before any demo)

| Issue | Action |
|-------|--------|
| `message_queue` schema mismatch | Fix `seed_message_queue()` to use correct columns |
| `queued_mail` table gone | Remove `seed_queued_mail()` |
| Appointment dates stale | Change to relative dates from `datetime.now()` |
| Messages have no real content | Use template strings for subject/body |

### 3.2 Hero Client — Griffyn Hancock

The real demo anchor is Griffyn Hancock (client ID 1). His profile has:
- Real Figma chart images embedded in `ClientProfile.tsx`
- Real birth data (presumably)
- Should have 5–8 **realistic queued messages** pre-loaded

Manually create these queue entries after running the seed:
```sql
INSERT INTO message_queue (client_id, subject, body, template_id, scheduled_for, status, priority)
VALUES
  (1, 'Your Saturn Return Approaches, Griffyn', '...', 'saturn-return-1', '2026-05-12', 'queued', 10),
  (1, 'Mercury Retrograde Alert - April 2026', '...', 'mercury-retrograde-1', '2026-04-14', 'queued', 8),
  (1, 'Jupiter Brings Blessings', '...', 'good-omen-1', '2026-03-25', 'sent', 5);
```

### 3.3 Useful Demo Numbers

For a convincing CRM demo, aim for:

| Metric | Target |
|--------|--------|
| Total clients | 25–50 (not 5, not 1000) |
| Upcoming appointments (next 30 days) | 8–15 |
| Past appointments | 50–100 |
| Queued messages | 10–20 (across 5–10 clients) |
| Sent messages in logs | 20–40 |
| VIP clients with full history | 3–5 |

### 3.4 Data Variation to Maximise Visual Impact

The calendar view looks most impressive when there are **2–4 appointments per day** on busy days and **occasional empty days**. The current uniform random distribution creates even noise — use a weighted approach:

```python
# Busy days (Mon, Tue, Wed, Thu) get more appointments
weekday = appointment_date.weekday()
if weekday >= 4:  # Fri, Sat, Sun
    if random.random() < 0.5:  # 50% chance to skip weekend
        continue
```

---

## 4. Immediate Action Items

1. **Fix `seed_message_queue()`** — update to production schema
2. **Remove `seed_queued_mail()` and `seed_routines()`** — dead code
3. **Change appointment dates to be relative** to `datetime.now()`
4. **Add hero client protection** — check if client ID 1 exists before inserting
5. **Add `--clear` flag** to script — currently it always appends, causing duplicate data on re-runs

### Idempotent Re-Run (Recommended Pattern)

Add `--clear` option to wipe and reseed cleanly:
```python
if '--clear' in sys.argv:
    cursor.execute('DELETE FROM appointments')
    cursor.execute('DELETE FROM interactions')
    cursor.execute('DELETE FROM financials')
    cursor.execute('DELETE FROM message_queue')
    # DO NOT clear clients or charts unless --full-reset
```

---

## 5. Running the Script

```bash
# From project root
cd /Users/gaura/Sandhi
python3 scripts/generate_test_data.py

# After fixes, with clear flag
python3 scripts/generate_test_data.py --clear
```

Dependencies: `pip install faker` (already in `requirements.txt`)
