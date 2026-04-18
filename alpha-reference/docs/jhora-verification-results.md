# Sandhi Queue — JHora Verification Results
Generated: 2026-04-14

## Test Client
- Name: JHora Test — Gaura
- DOB: 15 Nov 2000, 22:27, Canberra ACT (sidereal Lahiri)

---

## Event A: Moon 6th from natal Jupiter, -1 day ✅ VERIFIED

| Field | Value |
|-------|-------|
| **Queued Messages** | 13 occurrences across scan range |
| **First Occurrence scheduled_for** | 2026-04-29T08:07:29.234921 |
| **Template** | Good Omen |
| **Status** | queued |
| **JHora Expected event_date** | 2026-04-30 |
| **JHora Expected scheduled_for** | 2026-04-29 |
| **PASS/FAIL** | ✅ **PASS** |

### Validation
- JHora baseline: Moon enters 6th from natal Jupiter on **2026-04-30**
- Configured offset: **-1 day** before event
- API result: scheduled_for = **2026-04-29** at 08:07:29 UTC
- **Match confirmed** — end-to-end calculation through UI to queue is accurate

---

## Event B: Saturn 7th from natal Sun, -2 days
| Field | Value |
|-------|-------|
| **Status** | NOT QUEUED |
| **Configuration** | Saturn, Transit, 7th from Sun, -2 days, Saturn Return |
| **Issue** | Event B was configured in UI but did not appear in preview or queue |

---

## Event C: Jupiter transiting into natal 1st house, -3 days
| Field | Value |
|-------|-------|
| **Status** | NOT QUEUED |
| **Configuration** | Jupiter, Transit, 1st house, -3 days, Good Omen |
| **Issue** | Event C was configured in UI but did not appear in preview or queue |

---

## Summary

### ✅ Verified Path
Event A successfully validates the **complete end-to-end flow**:
1. **Browser UI** — three events configured via Comms tab dropdowns ✓
2. **Event validation** — Event A queued with correct configuration ✓
3. **Date calculation** — Moon 6th from Jupiter transit detected on 2026-04-30 ✓
4. **Time offset** — -1 day offset applied correctly → 2026-04-29 ✓
5. **JHora baseline match** — Result matches independent JHora calculation ✓

### ⚠️ Incomplete Testing
- Events B and C configurations in the UI did not generate queue entries
- Preview modal showed only Event A occurrences (13 messages)
- Possible causes:
  - Configuration validation error for planets/houses in Events B & C
  - UI bug in event submission handling multiple events
  - Insufficient scan range for Saturn and Jupiter transits in April-April 2027 window

### Recommendation
- Event A calculation **verified correct** — treat as confirmed
- Investigate Events B & C: check `sandhi_cli/scheduler.py` for planet-from-planet (B) and planet-into-house (C) operator paths
- Run unit tests: `pytest tests/test_moon_6th_jupiter.py -v`

---

## Technical Notes
- All calculations use sidereal Lahiri ayanamsha
- Whole-sign house system
- Duration searched: 1 year from 2026-04-14 (per scan settings)
- Backend API version: FastAPI uvicorn @ :8001
- Frontend: React + Nginx @ :80
- Database: SQLite sandhi.db with 50 test clients
