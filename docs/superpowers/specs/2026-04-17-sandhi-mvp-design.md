# Sandhi MVP — Design Spec

**Date:** 2026-04-17
**Status:** Draft for review
**Companion doc:** `2026-04-16-sandhi-rebuild-design.md` (V1 vision)

---

## 0. Purpose of this doc

The V1 spec describes where Sandhi is going. **This doc describes what ships first** — the Minimum Viable Product whose only job is to answer one experimental question:

> **Does Sandhi reduce churn and help astrologers triage their clients for upsell?**

Everything in the V1 spec that is not strictly necessary to answer that question is cut from MVP. If a feature in this doc looks small relative to V1, that is the point.

---

## 1. Goals & non-goals

### Goals

1. **Ship a usable single-machine desktop app** to 3 (max 5) Australian pilot astrologers.
2. **Prove the warm-rate lift hypothesis** with measurable cohort comparison: clients who received Sandhi-driven comms vs clients who did not.
3. **Capture enough telemetry** to support the lift claim externally (engagement → booking attribution per template).
4. **Be reinstall-and-rebuild-friendly** for white-glove updates: gaura SSHes / screen-shares into pilot machines, edits code directly via VSCode + GitHub, restarts the app. No auto-update infrastructure.
5. **Encrypt local data at rest** with master password + BIP39 recovery seed. TLS for outbound API calls. That is the security floor.

### Non-goals (explicitly cut from MVP — deferred to V1)

- Multi-device sync (HLC/LWW/conflict log)
- AU server, dumb-pipe sync transport, server-side anything
- TOTP MFA, WebAuthn passkeys, QR device pairing
- Auto-update (tufup, code signing, OV→EV cert) — replaced by screen-share update model
- Dashas (Vimshottari etc.), ashtakavarga, pancha pakshi, varga beyond D9
- Internal/aggregate cross-pilot insights dashboard (gaura builds separately)
- License enforcement / soft-degrade
- Calendly OAuth or any live OAuth import — file-based imports only
- pywebview / Electron / Tauri shell — opens in default browser
- Provider-side spend monitoring beyond per-account hard caps

---

## 2. Pilot operations model

This shapes the MVP. The MVP is **not** a freely-distributed app; it is an instrumented prototype installed by hand.

### Install
1. gaura screen-shares into pilot machine (Zoom).
2. Installs VSCode (if absent), logs pilot into gaura's GitHub via VSCode auth.
3. Clones the Sandhi repo locally, creates app-data dir, runs install script.
4. Walks pilot through master-password set + recovery-seed display + verification.
5. Imports pilot's existing client data via mapping wizard (CSV/ICS/JSON, per pilot).
6. Configures their Twilio sub-account creds + Resend sender + spending cap.
7. Sends a test message to pilot's own phone/email to verify pipeline.
8. Hands over.

### Updates
- gaura pushes code to GitHub.
- On the next weekly Zoom check-in, gaura screen-shares, runs `git pull && restart`.
- No version checks, no signed updates, no rollback infra. Pilot scale (≤5) makes this fine.

### Telemetry collection
- During each weekly Zoom, gaura uses hidden hotkey **`Cmd+Shift+E` (Win: `Ctrl+Shift+E`)** which copies telemetry SQLite DB to pilot's Desktop. gaura grabs file via screen-share or asks pilot to drop in shared Proton folder.
- Settings page also has a manual "Export Telemetry" button → password-protected zip → pilot drops in Proton folder. This is the V1-track path; MVP relies primarily on the screen-share grab.

### Topup
- Pilot hits comms cap → in-app banner + email-from-sandhi-noreply + Signal text to gaura.
- Pilot messages gaura to top up; gaura takes payment out-of-band (invoice / direct).
- gaura generates HMAC-signed topup token (`{pilot_id, new_cap_cents, expiry, nonce}` HMAC-SHA256 with gaura's secret) and texts it back.
- Pilot pastes token in Settings → app verifies → bumps local cap → app calls Twilio API to bump provider sub-account cap to match.

---

## 3. Stack (locked)

### Desktop runtime

| Layer | Choice | Why |
|---|---|---|
| Language | Python 3.12 | Existing engine code reusable |
| Web framework | FastAPI | Async, schema-first, fast |
| Templating | Jinja2 | Server-rendered HTML, no SPA build |
| Frontend interactivity | HTMX + Alpine.js | Boring, no toolchain, server-driven |
| Styling | Tailwind (compiled once) | Existing alpha already uses it |
| Local DB | Plain SQLite (stdlib `sqlite3`) | No third-party native dep. SQLCipher swapped out per §5 — column-level encryption via `cryptography` covers the same threat at fraction of the packaging risk. |
| Astro | `pyswisseph` (Swiss Ephemeris) | Already verified vs JHora reference |
| Crypto | `cryptography` (PyCA), `argon2-cffi`, `mnemonic` (BIP39) | Standard primitives, all with first-class PyInstaller wheels on Mac/Win/Linux |
| HTTP client | `httpx` | Async, modern |
| Comms | Twilio SDK, Resend SDK | Provider-native |
| Tray icon | `pystray` + `Pillow` | Cross-platform tray |
| Packaging | PyInstaller (one-folder per OS) | Boring, mature |
| Browser launch | `webbrowser.open(url, new=0)` | Reuse existing window where possible |

### App boot sequence

```
1. PyInstaller bundle launches.
2. Python process starts.
3. Pick random localhost port, write to lockfile.
4. Start FastAPI on that port.
5. Start pystray tray icon (menu: Open Sandhi, Quit).
6. webbrowser.open(f"http://127.0.0.1:{port}/?session={uuid}", new=0)
7. App runs until tray Quit clicked OR heartbeat reaper trips (no browser ping for 45s).
8. On quit: close DB connections, kill FastAPI, kill tray.
```

### Heartbeat reaper (closes-tab-feels-like-quitting)

Per DeepSeek risk: if astrologer Ctrl+W's the browser tab thinking they quit the app, but the FastAPI + tray are still running, they get "port in use" / locked-DB confusion next time. Fix:

- Every page emits a tiny Alpine.js snippet that POSTs `/api/heartbeat` every **10 seconds**.
- FastAPI tracks `last_heartbeat_ts`. If `now - last_heartbeat_ts > 45s`, the reaper kills the FastAPI process and the tray icon. App is fully gone.
- "Open Sandhi" from tray menu therefore re-launches a fresh server. Tab-close = quit, which matches every other web-app mental model the astrologer already has.
- During the gap between server-start and first heartbeat, a 60-second grace period prevents premature reap on slow boots.
- Multi-tab caveat: if astrologer has 2 tabs open and closes one, the other keeps the heartbeat alive. Reaper only fires when ALL tabs are closed (which is what we want — closing the last tab = "I'm done with Sandhi").

This makes "Open Sandhi" from tray reliable: it always opens a new tab against either a still-running or freshly-restarted server, never against a half-dead one. The earlier "browser-tab-reuse via `new=0`" limitation becomes moot — duplicates are fine because every tab keeps the heartbeat alive.

### App data location

| OS | Path |
|---|---|
| macOS | `~/Library/Application Support/Sandhi/` |
| Windows | `%APPDATA%\Sandhi\` |
| Linux | `~/.local/share/Sandhi/` |

Layout:
```
Sandhi/
  sandhi.db                    # Plain SQLite; PII columns AES-GCM encrypted (§5)
  telemetry.db                 # Plain SQLite (no PII), separate from main
  charts/
    <client_id>/
      <uuid>.png               # Imported chart screenshots, plain PNG (not encrypted in MVP)
  imports/
    <pilot_id>/                # Source files dropped here for re-import
  exports/                     # User-initiated CSV/ICS/JSON exports
  logs/
    sandhi.log                 # Rotating
  config.json                  # Non-secret config (port last used, etc.)
```

---

## 4. Local data model

All tables in `sandhi.db` (plain SQLite; PII columns AES-GCM encrypted per §5) unless noted. Telemetry tables in `telemetry.db` (plain, no PII).

### Reference / config tables

```sql
CREATE TABLE settings_kv (
  key TEXT PRIMARY KEY,
  value TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
-- Stores: ayanamsa, default_zodiac_mode (sidereal/tropical), default_house_system (whole_sign/placidus),
--   show_all_operators (bool, default false — escape hatch for hybrid practitioners),
--   timezone, attribution_window_days (default 14), idle_lockout_minutes (default 120),
--   comms_cap_cents, comms_spent_cents, last_topup_token_nonce,
--   auto_handoff_60d (bool, default false), astrologer_display_name,
--   first_launch_completed (bool — gates the zodiac-default modal), etc.

CREATE TABLE session_types (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  per_hour_cents INTEGER NOT NULL,
  archived_at TEXT,
  created_at TEXT NOT NULL
);
-- e.g. ("Initial Consultation", 25000) → $250/hr.

CREATE TABLE booking_sources (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,                -- e.g. "Calendly export Mar 2026"
  source_type TEXT NOT NULL,         -- 'csv' | 'ics' | 'json' | 'manual'
  mapping JSON,                      -- column→field map for csv
  last_imported_at TEXT,
  created_at TEXT NOT NULL
);
```

### Core CRM tables

```sql
CREATE TABLE clients (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  name TEXT NOT NULL,
  email TEXT,
  phone TEXT,
  birth_date TEXT,                   -- ISO YYYY-MM-DD
  birth_time TEXT,                   -- HH:MM:SS local
  birth_place TEXT,                  -- free text "Canberra, Australia"
  birth_tz TEXT,                     -- Olson, e.g. "Australia/Sydney"
  birth_lat REAL,
  birth_lon REAL,
  category TEXT,                     -- free-text category
  notes TEXT,
  photo_path TEXT,                   -- path under charts/<id>/, optional
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE INDEX idx_clients_name ON clients(name);
CREATE INDEX idx_clients_category ON clients(category);

CREATE TABLE client_charts_data (
  client_id INTEGER PRIMARY KEY REFERENCES clients(id) ON DELETE CASCADE,
  chart_layer TEXT NOT NULL DEFAULT 'D1',   -- 'D1' | 'D9' | ...
  ayanamsa TEXT NOT NULL,
  zodiac_mode TEXT NOT NULL,                -- 'sidereal' | 'tropical'
  positions_json TEXT NOT NULL,             -- {planet → {longitude, sign, house, ...}}
  ascendant_json TEXT NOT NULL,
  computed_at TEXT NOT NULL,
  PRIMARY KEY (client_id, chart_layer, ayanamsa, zodiac_mode)
);

CREATE TABLE client_chart_screenshots (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
  filename TEXT NOT NULL,            -- under charts/<client_id>/
  label TEXT,                        -- e.g. "D1 from JHora"
  display_order INTEGER NOT NULL DEFAULT 0,
  created_at TEXT NOT NULL
);

CREATE TABLE bookings (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE RESTRICT,
  session_type_id INTEGER REFERENCES session_types(id),
  source_id INTEGER REFERENCES booking_sources(id),
  starts_at TEXT NOT NULL,           -- ISO with tz offset
  duration_hours REAL NOT NULL,
  price_cents INTEGER NOT NULL,      -- computed at create from session_type, can be overridden
  status TEXT NOT NULL DEFAULT 'scheduled', -- scheduled|completed|cancelled|noshow
  notes TEXT,
  external_id TEXT,                  -- de-dup key for re-imports
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);
CREATE INDEX idx_bookings_starts ON bookings(starts_at);
CREATE INDEX idx_bookings_client ON bookings(client_id, starts_at DESC);
CREATE UNIQUE INDEX idx_bookings_external ON bookings(source_id, external_id) WHERE external_id IS NOT NULL;
```

### Astro rule + queue tables

```sql
CREATE TABLE rules (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  routine_id INTEGER REFERENCES routines(id) ON DELETE SET NULL,
  planet TEXT NOT NULL,
  operator TEXT NOT NULL,            -- transit|conjunction|retrograde|natal_return|aspect|lunar_phase
  target_type TEXT,                  -- sign|house|planet|transit_planet|phase
  target_value TEXT,
  house_offset INTEGER,
  aspect_type TEXT,                  -- conjunction|opposition|trine|square|sextile (when operator='aspect')
  aspect_orb_deg REAL,               -- override default orb (NULL = use default for aspect_type)
  chart_layer TEXT NOT NULL DEFAULT 'D1',
  zodiac_mode TEXT NOT NULL DEFAULT 'sidereal',  -- 'sidereal' | 'tropical' (per-rule, enables hybrid)
  house_system TEXT NOT NULL DEFAULT 'whole_sign', -- 'whole_sign' | 'placidus' (per-rule override of zodiac_mode default)
  t_offset_value INTEGER NOT NULL DEFAULT 0,
  t_offset_unit TEXT NOT NULL DEFAULT 'days', -- days|months|years
  template_id TEXT NOT NULL,
  custom_body TEXT,                  -- when template_id='custom'
  label TEXT,                        -- natural-language label (auto + editable)
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE routines (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  title TEXT NOT NULL,
  description TEXT,
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

CREATE TABLE rule_recipients (
  rule_id INTEGER NOT NULL REFERENCES rules(id) ON DELETE CASCADE,
  client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
  enabled_at TEXT NOT NULL,
  PRIMARY KEY (rule_id, client_id)
);
CREATE INDEX idx_rule_recipients_client ON rule_recipients(client_id);
-- Both FKs CASCADE so deleting a client OR a rule cleans up all junction rows.
-- Verify foreign_keys=ON pragma is set on every connection (SQLite default is OFF — must be set per-connection).

CREATE TABLE message_queue (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  rule_id INTEGER REFERENCES rules(id) ON DELETE SET NULL,
  client_id INTEGER NOT NULL REFERENCES clients(id) ON DELETE CASCADE,
  template_id TEXT NOT NULL,
  channel TEXT NOT NULL,             -- 'email' | 'sms'
  subject TEXT,
  body TEXT NOT NULL,
  event_date TEXT NOT NULL,          -- the astrological event itself
  scheduled_for TEXT NOT NULL,       -- send time (event_date + offset)
  status TEXT NOT NULL DEFAULT 'queued', -- queued|handed_off|sent|failed|cancelled
  provider_id TEXT,                  -- Twilio SID / Resend ID after handoff
  provider_response_json TEXT,
  est_cost_cents INTEGER,            -- estimated at enqueue
  actual_cost_cents INTEGER,         -- if reported by provider
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  handed_off_at TEXT,
  sent_at TEXT,
  failed_at TEXT,
  failure_reason TEXT
);
CREATE INDEX idx_mq_status_scheduled ON message_queue(status, scheduled_for);
CREATE INDEX idx_mq_client ON message_queue(client_id, scheduled_for);
CREATE INDEX idx_mq_rule ON message_queue(rule_id, scheduled_for);

CREATE TABLE comms_log (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  message_id INTEGER REFERENCES message_queue(id),
  client_id INTEGER NOT NULL,
  template_id TEXT NOT NULL,
  channel TEXT NOT NULL,
  sent_at TEXT NOT NULL,
  cost_cents INTEGER,
  provider_id TEXT,
  outcome TEXT NOT NULL              -- 'delivered'|'failed'|'bounced'
);
CREATE INDEX idx_comms_log_client ON comms_log(client_id, sent_at DESC);
CREATE INDEX idx_comms_log_template ON comms_log(template_id, sent_at);
```

### Crypto tables

```sql
CREATE TABLE master_key_wraps (
  id INTEGER PRIMARY KEY,
  wrap_kind TEXT NOT NULL,           -- 'password' | 'recovery_seed'
  kdf_params_json TEXT NOT NULL,     -- {algo, salt, time_cost, mem_cost, parallelism}
  wrapped_dek BLOB NOT NULL,         -- AES-GCM wrapped DEK
  nonce BLOB NOT NULL,
  created_at TEXT NOT NULL,
  rotated_at TEXT
);
-- Two rows always present (one password, one seed). On rotation, both update.
```

### Telemetry tables (in `telemetry.db`, plain SQLite — no encryption needed, no PII)

```sql
CREATE TABLE events_session (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  opened_at TEXT NOT NULL,
  closed_at TEXT,
  duration_seconds INTEGER
);

CREATE TABLE events_page (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id INTEGER NOT NULL,
  page TEXT NOT NULL,                -- 'bookings'|'clients'|'comms'|...
  entered_at TEXT NOT NULL,
  exited_at TEXT,
  ms_active INTEGER
);

CREATE TABLE events_action (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  session_id INTEGER NOT NULL,
  page TEXT NOT NULL,
  action TEXT NOT NULL,              -- 'rule_created'|'queue_confirmed'|'comm_sent'|...
  target_kind TEXT,                  -- 'rule'|'client'|'booking'|...
  target_count INTEGER,              -- e.g. number of clients in batch, no IDs
  occurred_at TEXT NOT NULL
);

CREATE TABLE events_error (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  occurred_at TEXT NOT NULL,
  page TEXT,
  error_class TEXT,
  message_redacted TEXT              -- stack scrubbed of paths/IDs
);
```

**No client PII in telemetry.** Counts and template IDs only.

---

## 5. Auth + crypto MVP

### Why column-level encryption, not SQLCipher
The original plan (SQLCipher full-DB encryption via `sqlcipher3`/`pysqlcipher3`) has a real Windows packaging problem — the C extension is fiddly under PyInstaller, wheels are inconsistent across Python versions, and Day-1 spike failure would block the entire build. Per pilot scale (≤5 astrologers, single-machine, white-glove install), the threat model does not justify that risk. The MVP swaps to **application-level (column-level) encryption** using `cryptography` (PyCA), which is pure-Python + cffi, has rock-solid PyInstaller wheels on every platform, and is in stdlib-adjacent maturity territory.

The DB file itself becomes plain SQLite via stdlib `sqlite3` — no third-party native dep at all. **Day-1 spike is removed from the critical path.**

What we lose: a stolen disk image with a parsed SQLite file reveals schema, row counts, IDs, timestamps, status enums, and astrology rules (none of which are client PII). What we keep: every piece of client PII (names, emails, phones, birth data, notes, comm bodies, chart positions, chart screenshot files) is AES-GCM encrypted at rest with a key derived from master password or recovery seed — same threat coverage for the data that matters.

### Encryption boundary

**Encrypted (AES-GCM, per-row nonce, DEK from key wraps):**
- `clients`: name, email, phone, birth_date, birth_time, birth_place, birth_tz, birth_lat, birth_lon, category, notes, photo_path
- `bookings`: notes
- `client_charts_data`: positions_json, ascendant_json
- `message_queue`: subject, body
- `client_chart_screenshots`: nothing — UUID filenames are plaintext, and the **PNG files themselves are stored plain on disk** (deferred encryption to V1). Rationale: chart images are a relatively low-value PII surface (no name, no contact, no birth data on the image itself in most cases — JHora exports just show the chart wheel), and file-level encryption adds non-trivial complexity (streaming codec, on-demand decrypt for `<img>` tags). Operator-machine OS-level encryption (FileVault / BitLocker) covers the "stolen laptop" threat.
- `settings_kv`: encrypt `value` for keys in a hard-coded SENSITIVE_KEYS set (astrologer_display_name, twilio_creds, resend_creds, etc.) — leave non-sensitive (cap thresholds, attribution_window_days, etc.) plaintext.

**Plaintext (used for queries, analytics, joins):**
- All IDs, FKs, timestamps, status enums, booleans
- `bookings.starts_at`, `duration_hours`, `price_cents`, `status` (Insights needs to aggregate without decrypting every row)
- `rules.*` (astrology rule definitions are the astrologer's own logic library, not client PII)
- `message_queue.event_date`, `scheduled_for`, `status`, `provider_id`, `est_cost_cents`, `actual_cost_cents`, `template_id`
- `comms_log.*` except FK references (template_id, channel, sent_at, outcome, cost_cents, provider_id are needed for `E` analytics)

**Storage format per encrypted column:** `BLOB` containing `nonce(12) || ciphertext || tag(16)`. Helper: `enc(value, dek) → blob` and `dec(blob, dek) → value`. Empty/NULL passes through.

**Search/sort on encrypted columns:** astrologer-scale (≤500 clients per pilot) is small enough to decrypt all client names into a RAM-resident dict on app boot and use that for sidebar filter/sort. Decrypt cost = ~5ms for 500 clients × 8 fields. No index-on-encrypted-column trickery needed.

### Master password
- User sets at first launch (min 12 chars, no other policy).
- Derive key via Argon2id (`time_cost=3, mem_cost=64MB, parallelism=2`) using `argon2-cffi` (well-packaged).
- Use derived key to AES-GCM-wrap the DEK.

### Recovery seed (BIP39-standard)
- Generate 12-word BIP39 mnemonic on first launch.
- Display once with confirmation re-entry (3 random word indices).
- **Derivation is BIP39-spec compliant**:
  ```python
  from mnemonic import Mnemonic
  m = Mnemonic("english")
  seed = m.to_seed(mnemonic_phrase, passphrase="")  # PBKDF2-HMAC-SHA512, 2048 rounds
  # → 64 bytes; first 32 used as AES-GCM key for the seed-wrap
  ```
- Use the derived 64B (truncated to 32) as input to a separate AES-GCM-wrap of the same DEK.
- Both wraps stored in `master_key_wraps`. Either unlocks.

### DEK lifecycle
- DEK = 32 random bytes generated once at first launch via `secrets.token_bytes(32)`.
- Lives in `master_key_wraps` only as ciphertext (two wraps).
- Loaded into a process-local Python variable on unlock; never touches disk in plaintext.
- On idle lockout: variable explicitly overwritten with zeros and re-bound to None.
- On password rotation: in-memory DEK is unchanged (rewrap only). On `Reset → Wipe DEK`: new DEK generated, all encrypted columns re-encrypted in a single transaction (offered as Settings action for paranoid users).

### Reset / rotation flows
- **"I know current pw → rotate":** Settings → Change Password → enter current pw → enter new pw twice → unwrap DEK with current pw → re-wrap with new pw → regenerate fresh recovery seed → re-wrap with new seed → display seed → require confirmation → commit.
- **"Forgot pw → recover":** Login screen → "Use Recovery Seed" → enter 12 words → unwrap DEK with seed → set new master password → re-wrap with new pw → regenerate fresh seed → display + confirm → commit.

### Idle lockout
- Default 120 minutes of no HTTP request from browser. Configurable in Settings.
- On lockout, app routes all requests except `/login` to login screen, in-memory DEK wiped, must re-enter master pw.

### TLS
- Outbound only (Twilio, Resend). Use system CA bundle. No inbound TLS — localhost only.

### What this changes elsewhere in the spec
- **§3 stack:** swap `sqlcipher3` → stdlib `sqlite3` + `cryptography` (PyCA). Day-1 spike narrows to "PyInstaller bundles `cryptography` + `argon2-cffi` cleanly on Mac and Win" — both have first-class wheels, expected to pass trivially.
- **§3 app data:** `sandhi.db` is plain SQLite (no `.sqlcipher` extension); chart screenshot files under `charts/` remain plain PNG (file-level encryption deferred to V1, OS-level FileVault/BitLocker covers the laptop-theft threat).
- **§4 Telemetry tables:** unchanged (already plaintext, no PII).
- **§11 Phase 0:** spike scope narrows; Phase 1 (DB + crypto core) drops sqlcipher integration work, gains a small `crypto/columns.py` module + per-table `_enc_columns` registry.

---

## 6. Astro engine

### Reuse existing alpha code
Port `sandhi_cli/scheduler.py` + `chart.py` + `workflow.py` substantially as-is. Generalize the hard-coded gaura-profile path to per-client.

### Operator set (MVP)
- `transit` (target: sign | house | planet, with optional `house_offset`)
- `conjunction` (target: planet (natal) | transit_planet (mutual)) — special case of `aspect` with angle=0°, kept distinct for back-compat with alpha rules
- `retrograde`
- `natal_return`
- `aspect` — Ptolemaic 5 (conjunction 0°, sextile 60°, square 90°, trine 120°, opposition 180°) with default orbs (see table below); target = natal planet OR transit planet (mutual)
- `lunar_phase` — four exact moments: new (Sun-Moon angle = 0°), first quarter (90°), full (180°), last quarter (270°). target_type='phase', target_value ∈ {new, first_quarter, full, last_quarter}

No dashas, no varga beyond D9.

**Default aspect orbs** (per DeepSeek's minimal config; per-rule override via `aspect_orb_deg`):

| Aspect | Angle | Default orb |
|---|---|---|
| conjunction | 0° | 8° |
| opposition | 180° | 8° |
| trine | 120° | 6° |
| square | 90° | 6° |
| sextile | 60° | 4° |

The pre-existing 3°-orb `conjunction` operator stays as a tighter alternative for users who want it (alpha rules migrate to this). New rules created via Logic page UI default to the 8° orb table above when operator='aspect' with aspect_type='conjunction', or 3° when operator='conjunction' (legacy).

### Adaptive step — scaled to target geometry × fastest body's PEAK speed

The fixed 2h step in alpha is sized for the Moon and re-used for everything, burning ~100× more `swe.calc_ut` calls than necessary on outer-planet searches. The MVP scales the scan step to two factors:

1. **Target angular width** — how big a window the event spans (30° for sign ingress, 2×orb for conjunction, ~0° for retrograde station).
2. **Peak angular speed** of the fastest contributing body — *not mean speed*, because peak is what determines whether we can skip the window in one step.

**Formula.**
```
step_seconds = min(
    safety_factor × target_width_deg / peak_speed_deg_per_sec,
    hard_cap_seconds
)
```
- `safety_factor = 1/3` (event must fall in at least 3 consecutive samples to guarantee detection)
- `peak_speed` uses observed maxima from ephemeris reality, not Keplerian mean (Moon at perigee = 15.5°/d; Mars near station = 0.01°/d but it is *slowing*, not speeding — peak is the worst case for skipping)
- `hard_cap` defends against retrograde-loop edge cases (see #3 below)

**Worked examples (coarse scan):**

| Search | target_width | peak_speed | computed step | applied step |
|---|---|---|---|---|
| Moon → sign ingress | 30° | 15.5°/d | 0.65 d | 0.65 d (~16h) |
| Moon ☌ natal planet (3° orb) | 6° | 15.5°/d | 0.13 d | **3 h** (DeepSeek #1 fix) |
| Sun → sign ingress | 30° | 1.02°/d | 9.8 d | 9.8 d |
| Mars retrograde station | ~0° | 0.79°/d (max) | — | **6 h hard cap** (#2: station is sign-flip, not orb crossing — needs hour-grain) |
| Mars ☌ natal planet (3° orb) | 6° | 0.79°/d | 2.5 d | 2.5 d |
| Jupiter-Saturn ☌ (3° orb) | 6° | 0.13°/d (Jupiter peak prograde) | 15 d | **30 d hard cap** (DeepSeek #3 — see below) |
| Saturn → sign ingress | 30° | 0.13°/d (Saturn at perihelion is slower; use Jupiter-side for pair, Saturn-side for solo) | 76 d | 60 d hard cap |

**Pair searches.** Use the **faster** body's peak speed in the formula (DeepSeek #3 correction — earlier draft said "slower" which is wrong). During retrograde loops the faster body laps the slower one repeatedly; relative crossing rate is dominated by the faster body, not the slower. Jupiter-Saturn coarse scan therefore uses Jupiter's peak prograde speed (~0.13°/d), not Saturn's (~0.13°/d retrograde, but combined relative motion during a Jupiter-retrograde loop crosses 3° orb in days, not months). Hard cap of 30 days catches the looping case where 3 exact crossings occur within ~8 months.

**Single-body searches** (`transit`, `natal_return`, `retrograde` station): use the body itself.

**Refine.** Binary refine halves the bracket until `(t_high - t_low) < target_precision`. Coarse-mode default target is 6h; fine-mode default is 2 min. Both are surfaced as parameters; §12.2 perf benchmark measures cost at 5 min / 2 min / 30 s precision tiers to inform the default.

### Operator-specific search nuances

The same scan-and-refine skeleton is used for all four operators, but the **predicate** and **collection rules** differ. The detection function for each:

| Operator | Predicate (per sample) | Multi-event handling | Refine target |
|---|---|---|---|
| `transit` (sign/house) | `sign_index(planet, t) == target_sign` AND `sign_index(planet, t-step) != target_sign` | Single ingress per sign-occupancy; Moon dedup window 1d, outer dedup 30d | 2 min refine of the ingress moment |
| `transit` (planet, with house_offset) | derived target sign = `(natal_anchor_sign + offset) % 12`; same predicate as above | same as sign | 2 min |
| `conjunction` (natal) | `min_angular_separation(transit_planet, natal_planet, t) < orb_deg` (default 3°) | **Collect all crossings** in the orb-occupancy window; refine each entry/exit pair separately. Outer pairs can produce 3 exacts per season (Jup-Sat retrograde loop) — emit each as its own queued event | 2 min on minimum-separation moment |
| `conjunction` (transit_planet — mutual) | same predicate, both bodies are transit | same multi-crossing handling; pair dedup window = 15d (matches alpha) for outer pairs, 1d for Moon | 2 min |
| `retrograde` station | `sign(speed_t) != sign(speed_t-step)` (zero crossing of `swe.calc_ut(...)` speed component) | Two events per cycle: station-retrograde (prograde→retro) and station-direct (retro→prograde). Emit both with distinct sub-types | 1h refine (stations are time-flat — speed near zero — so sub-hour refine adds little) |
| `natal_return` | `min_angular_separation(planet, natal_longitude, t) < 1°` | Single event per return cycle (Moon ~28d, Sun 1y, Jupiter 12y, Saturn 29.5y) — dedup window = `0.5 × orbital_period` | 2 min |
| `aspect` (natal or mutual) | `min_angular_separation(p1, p2, t) ∈ [aspect_angle - orb, aspect_angle + orb]` for the configured aspect_type | Same multi-crossing handling as conjunction (each local min within orb = one event); per-aspect dedup window | 2 min on exact-angle moment |
| `lunar_phase` | `(moon_lon - sun_lon) % 360 == target_phase_angle` ± refinement bracket | One event per synodic cycle per phase (~29.5d apart) | 2 min on exact-angle moment |

**Three concrete edge cases the implementation must handle:**

1. **Moon-orb skip (DeepSeek #1).** Moon at perigee can enter and exit a 3° orb in <1.5 days. The peak-speed formula above already computes 3h step for Moon conjunctions — the test battery (§12.4) must include a Moon-conjunction-near-perigee chart to regression-test this.
2. **Retrograde overshoot.** When the transiting body is in retrograde during conjunction approach, naive boolean-flip detection ("was outside orb, now inside") fires once on entry but misses the second/third crossings as the body loops. The conjunction predicate uses **continuous `min_angular_separation` tracking with sign-of-derivative changes** to detect each local minimum — emit one event per local min where separation < orb.
3. **Station detection precision.** Speed is small near station, so binary refining on `speed=0` converges slowly. Use Newton's method on speed (refine `t` such that `swe.calc_ut(...).speed ≈ 0`) instead of bisection — converges in 3-5 iterations vs ~30 for bisection.

These edge cases are explicit test cases in §12.4 (reference chart battery).

### Cached planet ephemeris tape (batch perf)
For batch operations (preview across N clients × M rules):
1. Group rules by `planet`.
2. For each planet, scan the ephemeris ONCE across the full horizon at that planet's adaptive step. Cache `(jd, longitude, speed)` tape.
3. For each client × rule, evaluate against the cached tape using their natal positions + ascendant.
4. Result: ephemeris computed once per planet per scan, not N × M times.

This is the single biggest perf win for the comms preview workflow.

### Chart layers as parameter
`chart_layer ∈ {D1, D9}` (MVP set). `D9` computed lazily per client when a rule references it. Pure modular arithmetic on natal longitudes — no engine path change.

### Sidereal vs tropical (with hybrid support)
- Astrologer-level **default** zodiac mode in Settings (sidereal | tropical).
- **Per-rule override:** every rule has its own `zodiac_mode` field (`sidereal` | `tropical`), defaulting to the astrologer setting at creation. This is what enables the **hybrid** use case — the same client can have a sidereal Saturn-return rule AND a tropical Sun-ingress rule running in parallel, each computed in its own mode against the appropriate natal positions.
- Natal positions are cached per (client, chart_layer, ayanamsa, zodiac_mode) — see `client_charts_data` table. Switching modes triggers a per-client recompute on demand.
- Ayanamsa selectable (Lahiri default), only consumed when `zodiac_mode='sidereal'`.
- Add `zodiac_mode TEXT NOT NULL` column to `rules` table.

### House system
Two systems supported; the choice is part of the per-rule zodiac toggle (see below):
- **Whole-sign** (default for `zodiac_mode='sidereal'`) — matches alpha + Vedic norm. `swe.houses_ex(jd, lat, lon, b'W')`.
- **Placidus** (default for `zodiac_mode='tropical'`) — tropical norm. `swe.houses_ex(jd, lat, lon, b'P')`. One-line change in pyswisseph; degenerates near polar latitudes (>66°), so the test battery (§12.4) explicitly covers this and the engine falls back to whole-sign with a logged warning when Placidus computation fails.

The astrologer can override per-rule via a `house_system` column on `rules` (defaults to the zodiac_mode default).

### Zodiac mode + tropical-feature gating

**First-launch prompt.** On very first app boot (after master-password setup, before any other UI), modal asks:
> *"What's your primary zodiac system? You can change this later in Settings, and individual rules can override it."*
> [ Sidereal (Vedic / Lahiri) ] [ Tropical (Western) ]

The selection writes `settings.default_zodiac_mode`. This is the pre-tick on every new rule's zodiac toggle, and it gates which **operator types are visible by default** in the Logic page rule-builder:

| Operator | Visible if `default_zodiac_mode='sidereal'`? | Visible if `default_zodiac_mode='tropical'`? |
|---|---|---|
| transit | ✓ | ✓ |
| conjunction (3°) | ✓ | hidden by default (use `aspect`) |
| retrograde | ✓ | ✓ |
| natal_return | ✓ | ✓ |
| aspect (Ptolemaic 5) | hidden by default | ✓ |
| lunar_phase | hidden by default | ✓ |

**"Hidden by default" means:** the operator does not appear in the rule-builder dropdown unless the astrologer either (a) flips the per-rule `zodiac_mode` toggle to the other system on this rule, or (b) ticks "Show all operators regardless of zodiac mode" in Settings (a single global escape hatch for hybrid practitioners).

This means a sidereal-default user never has to see "lunar phase" or "trine" cluttering their dropdowns, and a tropical-default user never has to see the legacy 3°-orb conjunction. But the underlying engine supports all operators in both modes — gating is purely UX.

Per-rule `zodiac_mode` and `house_system` always win over defaults, enabling the hybrid use case (sidereal Saturn-return rule + tropical lunar-phase rule, both running on the same client).

### Two-tier precision (queue time vs send time)
The engine runs in two modes with different cost/accuracy trade-offs:

- **Coarse mode** (used at queue-time for `materialize_schedule`): per-planet adaptive step + binary refine to **6h precision**. Gets the right calendar day, which is more than enough for messages with 3-week-to-6-month lead times. Cheap; suitable for batches across N clients × M rules.
- **Fine mode** (used at send-time for template autofill): refined search **±24h around the known coarse date**, refined to **2-minute precision**. Only run for the specific event being sent, not the whole batch. Result is interpolated into the message body via the `{event_time}` autofill variable so the recipient sees the precise moment of the event.

This means the queue-time work stays cheap, and only the small per-message refinement at send-time pays the precision cost.

### Performance instrumentation (debugging mode)
Every `materialize_schedule` call records three metrics for performance regression tracking:
- `total_time_ms`
- `swe_calc_count` (number of `swe.calc_ut` calls — proxy for ephemeris work)
- `precision_achieved_seconds` (worst-case event-date error from binary refine)

Logged to `events_action` (without PII) when `SANDHI_DEBUG_PERF=1`. Lets us catch perf regressions in the cached-tape optimization.

### Materialize_schedule API
```python
def materialize_schedule(
    clients: list[Client],
    rule: Rule,
    horizon_start: datetime,
    horizon_end: datetime,
    precision: Literal['coarse', 'fine'] = 'coarse',
) -> list[QueuedComms]:
    """Compute all concrete fire-dates for this rule × these clients in window."""

def refine_event_time(
    client: Client,
    rule: Rule,
    coarse_event_date: datetime,
) -> datetime:
    """Given a coarse-mode date, refine to ±2 min. Used at send-time for autofill."""

def extend_horizon_batch(
    clients: list[Client],
    rules: list[Rule],
    new_window_start: datetime,
    new_window_end: datetime,
) -> list[QueuedComms]:
    """Batch version for nightly horizon extension."""
```

Dedup against existing `message_queue` rows on **`(rule_id, client_id, DATE(event_date))`** before insert (per DeepSeek catch — dedup on the calendar day, not the full timestamp, so a tiny ephemeris delta between runs that shifts an event from `12:00:00` → `12:01:00` does not produce a duplicate row). Use a partial unique index: `CREATE UNIQUE INDEX idx_mq_dedup ON message_queue(rule_id, client_id, DATE(event_date)) WHERE rule_id IS NOT NULL;`

---

## 7. Comms architecture

### Queue model
1. Astrologer creates rules in Comms page, assigns clients.
2. On "Review and Send" → `materialize_schedule` computes fire-dates over selected horizon (default 2y) → preview carousel.
3. On "Confirm" → rows inserted into `message_queue` with `status='queued'`, `scheduled_for=<future>`. Local queue holds full multi-year horizon.
4. **Daily handoff surfacer** (runs on app open + every hour while open):
   - SELECT queued rows where `scheduled_for <= now() + 60 days` AND `status='queued'`.
   - **If Settings `auto_handoff_60d=false` (default):** group into a "handoff batch", surface on Queue page with badge + RYG dot, and (on app open) show the "new since last visit" modal. Astrologer reviews → on explicit approve, app pushes to provider with `send_at` = `scheduled_for`.
   - **If `auto_handoff_60d=true`:** worker pushes eligible rows directly to provider, no review step. Modal shows summary of what was auto-handed-off since last session.
   - On any handoff (manual or auto): update row → `status='handed_off'`, `provider_id=...`, `handed_off_at=now`. Increment `comms_spent_cents` by `est_cost_cents`. Cap is still enforced — auto mode refuses to push messages that would exceed cap; those stay `queued` and surface for manual cap-aware review.
   - Provider fires the actual send at `send_at`. App polls provider for delivery status periodically (or webhook is V1). On confirmed delivery: write `comms_log` row + update `actual_cost_cents` if reported.

**Why 60d window:** providers (Twilio, Resend) typically support `send_at` up to 35-90 days out. Astrologer can't accidentally hand off "happy 1000th-Saturn-return" to provider.

### Cap enforcement (belt-and-suspenders)
- **Provider sub-account hard cap** = the floor. Twilio sub-account spend limit set at install. Resend monthly quota set at install.
- **Local cap + counter** = UX. Estimate cost per message at enqueue (Twilio: ~$0.06/SMS AU, Resend: ~$0.001/email — store a pricing table updateable via Settings). Increment `comms_spent_cents` on handoff.
- **10% remaining**: in-app banner + email-from-noreply@sandhi.com.au + Signal text to gaura.
- **0%**: hard refuse to enqueue further. App + email + Signal alert.
- **Topup**: gaura issues HMAC-signed token (`{pilot_id, new_cap_cents, expiry, nonce}` HMAC-SHA256). Pilot pastes in Settings → app verifies sig + expiry + nonce-not-reused → bumps local cap → app calls Twilio API to bump provider sub-account cap.

### Templates
8 baked-in (from alpha): `good-omen-1`, `bad-omen-1`, `marriage-1`, `business-1`, `saturn-return-1`, `transformation-1`, `blocked-energy-1`, `sade-sati-1` + `custom`. Editable per-rule via custom body. Template renaming / per-pilot template library = V1.

### Template format: Markdown + `{autofill}` variables
Templates and custom bodies are written in **Markdown** (rendered to HTML for email; flattened to plain text for SMS). They support `{variable}` placeholders resolved at send-time:

| Variable | Source |
|---|---|
| `{client_name}` | `clients.name` |
| `{client_first_name}` | first whitespace-delimited token of name |
| `{event_description}` | natural-language formatted from rule (e.g. "Jupiter transiting your 6th house") |
| `{event_date}` | calendar date of event (astrologer's tz) |
| `{event_time}` | refined event time in client's birth tz, computed via `refine_event_time()` at send-time, ±2 min precision |
| `{event_local_time}` | refined event time in astrologer's tz |
| `{days_until_event}` | integer days from send to event |
| `{astrologer_name}` | from settings |
| `{astrologer_email}` | from settings |
| `{astrologer_phone}` | from settings |

Resolution order at send-time:
1. Pull rule + client + event_date from `message_queue` row.
2. Call `refine_event_time()` for the precise event timestamp (only once per message).
3. Resolve all `{vars}` against the resolved context.
4. Render Markdown → HTML (for email) or plain text (for SMS, stripping markdown syntax).
5. Hand off to provider.

Unknown `{vars}` left as-is in the body and logged as a warning (alerts astrologer that template has typo / outdated variable).

### Test send
Settings → Test Comms → channel + recipient + body + dry-run flag. Returns provider_id or error. Doesn't touch the queue.

### Channel selection
Per rule or per template. Default: SMS for short, email for long. Astrologer picks per rule.

### What we can and cannot observe about delivery (attribution truth-table)

The Insights `E` (engagement) term needs honest grounding in what providers actually report. Per-channel:

| Signal | Email (Resend) | SMS (Twilio) |
|---|---|---|
| Sent (handed off to provider) | ✓ webhook `email.sent` | ✓ status callback `queued`/`accepted` |
| Delivered to inbox/handset | ✓ webhook `email.delivered` | ✓ status callback `delivered` (carrier-confirmed for most carriers) |
| Bounced / failed | ✓ webhook `email.bounced` / `email.complained` | ✓ status callback `failed` / `undelivered` |
| **Opened** | ⚠️ tracking-pixel-based (`email.opened`) — increasingly blocked by Apple Mail Privacy Protection (2021+) and most modern clients; pre-fetches inflate opens; **unreliable enough that we treat it as noise, not signal** | ✗ **No standard mechanism for A2P SMS.** No carrier exposes read receipts to senders. iMessage shows them to peers, not to bulk-send providers. |
| **Link click** | ✓ via Resend's URL-wrapping (`email.clicked`) | ✓ if astrologer includes a link AND we wrap it (Twilio doesn't auto-wrap; would need our own redirect service — out of MVP scope) |
| Reply | ✗ | ⚠️ technically possible via Twilio inbound webhook, but routing replies back to astrologer is its own UX problem (deferred to V1) |

**MVP decision:** the only delivery signal `E` uses is **`outcome='delivered'`** (which both providers report reliably). Opens and clicks are explicitly NOT collected — no tracking pixels, no URL wrapping. Reasons:

1. Opens are unreliable enough that including them creates false signal (Apple's pre-fetch alone inflates open rate to ~100% on Apple Mail).
2. Tracking pixels and URL-wrapping are privacy-invasive and undermine the "your client's data stays on your machine" sales wedge for the AU market.
3. SMS has no equivalent at all, so including email opens would make the email-vs-SMS comparison meaningless.

**What `E` actually measures:** for each comm row in `comms_log` with `outcome='delivered'`, look forward to the next `bookings.created_at` for the same client_id within the configurable attribution window (default 14d, range 7-90). Credit the most-recent delivered comm. Group by `template_id` to surface per-template lift. This is correlation only — not causation, not "engagement", just "did a booking happen after this template went out". The Insights page must label it honestly: **"Booking-within-window rate per template"** rather than "engagement" or "open rate".

The `comms_log.outcome` enum stays at `delivered|failed|bounced` — no `opened`, no `clicked`. Spec for `comms_log` table in §4 already reflects this; do not add open/click columns.

---

## 8. Page-by-page UX

Nav order: **Bookings | Clients | Comms | Queue | Logic | Insights | Settings**

### First-launch modal (one-time, blocks app entry)
On very first boot — after master-password setup but before any nav page renders — a modal asks the astrologer their primary zodiac system (sidereal | tropical). Selection writes `settings.default_zodiac_mode` AND `settings.default_house_system` (whole-sign for sidereal pick, placidus for tropical pick). Both are editable in Settings later. After save, sets `settings.first_launch_completed=true` so the modal never reappears. See §6 "Zodiac mode + tropical-feature gating" for behavioral consequences.

### Bookings (page 1, daily)
- **Default view:** monthly calendar. Today highlighted. Day cells show count of bookings + miniature dots colored by session type.
- **Click day** → list of that day's bookings (time, client name, session type, duration).
- **Click booking** → drawer with details + "Open client" link → Clients page.
- **Add manually:** button → form (client picker, session type, date/time, duration, notes). Price auto-computed = `session_type.per_hour_cents × duration_hours`, displayed live as user edits, with explicit "override" toggle if the rare custom price applies.
- **Import:** button → mapping wizard (pick file → choose source_type → map columns → preview → confirm). Saves the mapping to `booking_sources` for re-import.
- **Sources:** CSV (any), ICS (any calendar export), JSON (Sandhi export format), manual.

### Clients (page 2, daily)
- **Sidebar (left):** match alpha
  - Search box (filters by name)
  - Sort: Bookings desc / First name / Last name
  - Filters: Natal sign, Sun sign, Moon sign (whole-sign).
  - **Tri-state category filter:** ignore / include / exclude per category. Keep this UX from alpha — better than checkboxes.
- **Profile (right):** match alpha structure
  - Header: name, photo, contact, category
  - Booking history strip (latest 10 with link to full)
  - **Most recent comm card:** template name + channel + sent_at + outcome
  - **Chart screenshot grid:** resizable grid of imported PNGs from `client_chart_screenshots`. Add/reorder/delete. **NOT a rendered chart.**
  - Notes free-text
  - Birth data block (date/time/place/tz/lat/lon)

### Comms (page 3, daily)
Match alpha structure + functionality.
- **Event Configuration panel:** rows of rules being authored (planet × operator × denominator × target × house_offset × tOffset × template). Add/edit/remove/reorder.
- **Routines panel:** saved persistent library, expandable. Apply to current authoring stack.
- **Linking:** select 2+ events → name + describe → creates Event Group + Routine.
- **Recipient sidebar:** uses Clients-page-style filter sidebar to pick recipients.
- **Review and Send:**
  - Configure scan range (default 2 years)
  - Preview carousel: each card = (client, scheduled_for, subject, body, eventDescription)
  - Tick/untick per preview
  - "Accept & Enqueue" → writes to `message_queue`

### Queue (page 4, tinkering — "what's about to fire")
- **Top:** "Next 10 messages" timeline — chronological list of next 10 queued messages with template name, client, channel, scheduled_for, est cost.
- **Below:** monthly calendar of queued messages, dot-coded by template. Hover/click reveals same info.
- **Handoff batch view:** list of messages eligible for provider handoff (next 60d), with per-row checkbox (default checked). Three batch buttons:
  - **Approve Selected & Hand Off** — pushes only checked rows.
  - **Approve All & Hand Off** — convenience: skip the per-row review, push everything in this batch. Confirms with one-line dialog showing total count + total est cost. Per DeepSeek mitigation against modal-fatigue: if astrologer has 50 rows pending, forcing per-row tick wastes their time without adding real safety; batch approve from this view is the same approval level as `auto_handoff_60d=true`, just gated on a click instead of a setting.
  - **Defer All to Next Open** — closes the modal without handing off; rows surface again next session.
  - Hidden entirely when `auto_handoff_60d=true` (auto mode owns the surface).
- **Status filter:** queued / handed_off / sent / failed / cancelled.
- **Cancel** action per row (only valid in queued or handed_off; handed_off cancels via provider API).
- **Spam-check headline:** "X messages going to Y unique clients in the next 30 days. Avg per client: Z." Helps astrologer self-regulate.

### Queue tab indicator (red/yellow/green light)
The Queue nav-tab label gets a colored dot derived from the count of queued-but-not-yet-handed-off messages within the next 60 days. Defaults (configurable in Settings):
- **Green** (•): 0–9 pending
- **Yellow** (•): 10–29 pending
- **Red** (•): 30+ pending
The number is also shown next to the dot (e.g. `Queue • 14`). Recomputed on each page render and after any mutation.

### "New since you were last here" launcher
On every app open (after master-pw unlock), if there are queued messages with `created_at > last_session_closed_at` AND scheduled within next 60d, show a modal:
- "Since you last opened Sandhi, **N new messages** have been queued for handoff in the next 60 days. Total est cost: $X.YZ."
- Buttons: **Approve All & Hand Off Now** (one-click batch handoff, same as Queue page batch button — surfaces here so astrologers don't have to navigate just to clear the modal) | **Review on Queue page** (navigates) | **Dismiss** (records dismissal, won't show again until next batch arrives).
- If `auto_handoff_60d=true`, modal instead reads "**N messages** were auto-handed-off to providers since you last closed Sandhi" with a link to the handoff log.

### Logic (page 5, tinkering — "who gets this rule")
- **Rule library list,** sorted by `recipient_count desc, trigger_count desc` (default).
- Each row: rule label (auto natural-language), planet, operator, recipient count, total triggers fired so far, "edit recipients" button.
- **Edit recipients:** drawer with multi-select client list (using sidebar filters from Clients page). Shows current recipients + global checkbox "all clients" + add/remove.
- **Edit rule logic:** opens Comms-page-style rule editor inline. Rare action but available.
- **Headline:** "X rules total. Y are currently on-everyone. Z have ≤1 recipient (likely orphaned)."

### Insights (page 6, tinkering — the sales surface)
- **Headline metric (top):** Warm-rate this period vs baseline period (sparkline). Period selector (last 30/90/180 days).
- **Cohort panel:** Two columns:
  - Clients contacted in window: count, % rebooked within attribution window, total $ value of those rebookings
  - Clients NOT contacted in window: count, % rebooked, total $ value
- **Triage table (R + F + M):**
  - One row per client. Columns: name, R (days since last booking), F (bookings in last year), M ($ avg per booking last year), R-bucket, F-bucket, M-bucket, RFM-bucket (Champion/Loyal/At-Risk/About-to-Sleep/Lost).
  - Sortable by any column.
  - Click row → Clients page profile.
- **"Booking-within-window rate" panel (per template) — NOT labeled "engagement" or "open rate":**
  - One row per template_id. Columns: template name, sends in period, **booking-within-window count**, **booking-within-window rate**, median lag (days), $ value of those bookings.
  - "Within window" = booking by recipient within `attribution_window_days` (default 14) of comm being marked `delivered`.
- **Bookings trend chart:** monthly booking count last 12 months. Line + bar.

### Insights page copy rules (causation hygiene)
The metrics here are correlations, not causal effects. UI copy must reflect that — both for honesty and for protecting Sandhi's credibility if a pilot's numbers don't match the demo. Required wording patterns:

| ✅ Use | ❌ Avoid |
|---|---|
| "Clients who received this template booked again within 14 days at a rate of X%" | "This template caused X% more bookings" |
| "Booking-within-window rate" | "Engagement rate" / "Open rate" / "Response rate" |
| "Correlation: clients in this RFM bucket who got a comm rebooked at Y% vs Z% who did not" | "Comms drove Y% lift in this segment" |
| "Median lag from delivery to next booking: N days" | "Comms shorten time-to-next-booking by N days" |
| Sparklines and bar charts with explicit "vs baseline period" labels | Hero metrics that imply absolute attribution |

A small grey footnote at the bottom of the page reads: *"All metrics on this page are correlations between message delivery and subsequent bookings. They do not establish causation. Pilot lift may differ from these numbers."*

This is a sales-surface page, but credibility is more durable than a punchy stat. The cohort comparison (contacted vs not-contacted) is the closest thing to a real lift signal because it's a within-pilot quasi-experiment, but even that is observational — clients who get comms may already be different (more recently active, more engaged) than those who don't. Acknowledge this in a tooltip on the cohort panel header.

### Settings (page 7)
Sections:
- **Account**
  - Display name
  - Master password rotate
  - Recovery seed view + regenerate (requires current pw)
- **Comms**
  - Twilio sub-account creds (set at install, view-only)
  - Twilio phone number
  - Resend domain + sender identity
  - Spending cap (cents, view-only — change requires topup token)
  - Spent so far (cents, live counter)
  - Topup token paste field
  - Pricing table (per-msg costs, editable for cost estimation accuracy)
  - Test send dialog
  - **Auto-handoff toggle:** `auto_handoff_60d` (default OFF). When ON, the daily handoff surfacer auto-pushes eligible messages to providers without manual approval. Banner warning when enabling: "This bypasses your review of each handoff batch. Spending caps still enforced. Proceed?"
  - **Queue indicator thresholds:** yellow_at (default 10), red_at (default 30)
- **Astro**
  - **Default zodiac mode** (sidereal | tropical) — applied to every new rule at creation. Set initially via the first-launch modal (§6); editable here afterward. Each rule can override per-rule (see §6 hybrid support), so this is purely the default for new authoring. Existing rules are not retroactively changed when this setting flips.
  - **Default house system** (whole-sign | placidus) — defaults to whole-sign for sidereal mode, placidus for tropical mode at first-launch; editable here. Per-rule override via `rules.house_system`.
  - **Show all operators regardless of zodiac mode** (checkbox, default OFF) — the escape hatch. When OFF (default), Logic page rule-builder hides aspect/lunar_phase for sidereal-default users and hides legacy 3°-orb conjunction for tropical-default users (per §6 gating table). When ON, every operator is always available. Recommended ON for hybrid practitioners.
  - **Ayanamsa** (default Lahiri) — only consumed when zodiac mode is sidereal (per-rule or default).
  - **Default timezone** (Olson tz database string, e.g. `Australia/Sydney`)
- **Sessions**
  - Session types CRUD: name + per-hour cost
- **Data**
  - Import wizard: file picker → source_type → mapping → preview → confirm
  - Saved import sources (re-run to pick up new entries from same source)
  - Export: pick tables (clients/bookings/queue/comms_log/all) → format (CSV/ICS/JSON) → file
- **Telemetry**
  - "Export Telemetry Now" → password-prompted zip
  - Idle lockout (minutes, default 120)
  - Attribution window (days, default 14, options 7/14/30/60/90)
- **About**
  - Version / commit hash
  - "Help — Contact gaura" button → opens mailto

---

## 9. Import/export tooling

### `BookingSource` adapter abstraction
```python
class BookingSourceAdapter(Protocol):
    def parse(self, file_path: Path, mapping: dict) -> list[CanonicalBooking]: ...

# Implementations:
class CsvAdapter:
    """Generic CSV. Mapping = column-name → canonical-field."""

class IcsAdapter:
    """RFC 5545 .ics calendar files. Maps SUMMARY/DTSTART/DTEND/ATTENDEE."""

class JsonAdapter:
    """Sandhi-native export format. No mapping needed."""
```

`CanonicalBooking` = `{external_id, client_match (name|email|phone), starts_at, duration_hours, session_type_hint, notes}`. Client matching is a separate step (offer "create new" or "match to existing" per row).

Per-pilot bespoke adapters: when a pilot's export format is weird, we add a custom subclass to the codebase. Acceptable at pilot scale.

### Client import
Same shape: CSV/JSON adapter producing `CanonicalClient`. ICS doesn't carry client data. Mapping wizard for CSV.

### Export
One emitter per format:
- CSV: per-table flat dump
- ICS: bookings only (calendar import to Google/Apple)
- JSON: full Sandhi schema, suitable for re-import / backup

---

## 10. Telemetry

### What's collected (locally)
- Session opens + duration
- Page time per page (ms_active)
- Action counts per page (no IDs, no PII): rule_created, preview_scanned, queue_confirmed, comm_handed_off, comm_sent, client_added, booking_added, telemetry_exported, etc.
- Errors (page + error class + redacted message)
- Headline metrics snapshot (warm-rate, cohort sizes, RFM bucket counts, attribution rates per template) — recomputed weekly, written as a single `events_snapshot` row with a JSON blob payload of all aggregate metrics. (Add `events_snapshot(id, computed_at, payload_json)` to `telemetry.db`.)

### What's NOT collected
- Client names, emails, phones, birth data
- Comm bodies (just template_id counts)
- Booking specifics (just counts + buckets)
- **Email opens, link clicks, SMS read receipts** — Sandhi never instruments these (no tracking pixels, no URL wrapping, no inbound webhooks). Per §7 attribution truth-table: there is nothing to send because nothing was ever collected. The "your client's PII never leaves your machine" privacy stance is enforced by the absence of the collection mechanism, not by a redaction step. Insights' `E` term is computed locally from `(comms_log.outcome='delivered', bookings.created_at)` correlation only.

### Export
- **Hidden hotkey** `Cmd+Shift+E` / `Ctrl+Shift+E`: copies `telemetry.db` to user's Desktop. Used during Zoom check-ins by gaura.
- **Settings button**: "Export Telemetry Now" → prompts for archive password → emits AES-zipped `telemetry.db` + manifest JSON to `exports/`. Pilot drops in shared Proton folder.
- gaura ingests on receipt: unzip → push into central postgres or DuckDB for cross-pilot analysis.

---

## 11. Build sequencing

**Principle: get the data side working end-to-end first, then build the frontend on top.** Every backend phase is exercised via pytest + a thin CLI driver — no UI required to validate correctness. The frontend layer is mostly a thin templating skin wrapping APIs that already work.

This lets us discover hard problems (PyInstaller crypto packaging, ephemeris perf, Twilio onboarding, attribution math) before any HTML exists, instead of finding them after a week of UI plumbing.

### Backend phases

#### Phase 0: Day-1 packaging spike (1–2 days)
- Verify `cryptography` (PyCA) + `argon2-cffi` bundle cleanly via PyInstaller on Mac AND Windows. Both have first-class wheels — spike is expected to pass quickly, but confirms PyInstaller config end-to-end.
- Build hello-world FastAPI bundle that opens a plain SQLite DB, reads + writes a column-encrypted row using a hardcoded test key, round-trip verified.
- Spike fails → escalate before doing anything else.

#### Phase 1: DB + crypto core (4–6 days)
- Schema migration runner (`migrations/<NNN>_<name>.sql` applied in order, version recorded in `schema_migrations` table).
- All tables from §4 created.
- `master_key_wraps` flow: Argon2id pw key + BIP39-standard seed key, dual-wrap DEK.
- Master-pw set / unwrap / rotate / recover-via-seed paths exposed via CLI commands.
- Idle lockout = in-memory key wipe with auto-relock timer.
- Pytest suite: pw rotate roundtrip, seed recovery roundtrip, dual-unwrap correctness, replay/edge cases.
- Deliverable: `sandhi db init`, `sandhi db unlock`, `sandhi db rotate-pw`, `sandhi db recover` CLI commands work.

#### Phase 2: Astro engine port (1.5 weeks)
- Port `sandhi_cli/scheduler.py` + `chart.py` into the new package, generalize hard-coded gaura-profile to per-client lookup from `clients` + `client_charts_data`.
- Add per-rule `zodiac_mode` (sidereal/tropical hybrid), `chart_layer` (D1/D9 — D9 lazy compute), `ayanamsa` selection.
- Add **adaptive step per planet** table.
- Add **cached planet ephemeris tape** for batch operation (single scan per planet across horizon, evaluate per-client against cached tape).
- `materialize_schedule(clients, rule, start, end)` + `extend_horizon_batch()` API.
- Pytest fixtures: gaura's chart JHora-verified reference JSON; tolerances ±0.1° position, ±6h event date.
- Deliverable: `sandhi astro materialize --rule <id> --clients <ids> --window <start..end>` CLI command produces concrete fire-dates.

#### Phase 3: Comms backend (1.5 weeks)
- Twilio + Resend SDK wrappers with stub providers for tests (no real API calls in pytest).
- `message_queue` write path: dedupe, est_cost_cents calc using pricing table.
- Daily handoff surfacer: eligible-batch query, manual + auto modes (per `auto_handoff_60d` setting), cap-aware refusal.
- Provider handoff: push with `send_at`, capture `provider_id`, write `comms_log` on confirmed delivery.
- HMAC topup token issuer (`tools/issue_topup.py`) + verifier with replay protection (nonce table).
- Test-send dry-run + live path.
- Deliverable: `sandhi comms test-send`, `sandhi comms handoff-eligible`, `sandhi comms approve-batch`, `sandhi comms cap-status` CLI commands work; full simulated send-to-delivery cycle runs in tests.

#### Phase 4: Insights backend (1 week)
- Cohort warm-rate query (contacted vs not, % rebooked within window).
- RFM bucketing query (R = days since last booking, F = booking count last year, M = $ avg from `bookings.price_cents`, quintile bucket per axis, named bucket assignment).
- Attribution query (per template_id: sends, attributed bookings within 14d window, attribution rate, median lag, $ value).
- Snapshot writer: weekly cron-style task writes one `events_snapshot` row to `telemetry.db`.
- Deliverable: `sandhi insights warm-rate --since <date>`, `sandhi insights rfm`, `sandhi insights attribution --window 14`, `sandhi insights snapshot` CLI commands print structured JSON. **At this point, gaura can already produce the sales-demo numbers from a CLI against seed data** — the Insights frontend is purely a viewer.

#### Phase 5: Telemetry backend (3–4 days)
- `telemetry.db` schema + migration runner (separate from main DB).
- Action recorder hook (single `record_event(...)` function called from anywhere in app).
- Page-time tracker (called by frontend later via lightweight ping endpoint).
- Exporter: SQLite dump → AES-zip → drop in `exports/`. Hidden hotkey copies raw `telemetry.db` to Desktop.
- Pytest: events recorded correctly, exporter produces valid encrypted archive.
- Deliverable: `sandhi telemetry export --password <pw>` CLI command.

#### Phase 6: Import/export adapters (3–5 days)
- `BookingSource` adapter protocol + CSV/ICS/JSON implementations.
- Mapping wizard logic (column → field map persisted to `booking_sources.mapping`).
- Client matching (by name/email/phone) with explicit "create new" fallback.
- Export emitters per format.
- Pytest: round-trip JSON, parse messy real-world CSV, parse ICS.
- Deliverable: `sandhi import bookings --file <path> --format ics`, `sandhi import clients`, `sandhi export --tables clients,bookings --format csv` CLI commands.

**End of backend phases.** At this point, Sandhi is a fully functional headless CRM driven via CLI, with all data-side correctness validated by pytest. Pilot data can already be loaded, rules created, comms queued, and insights computed — just no GUI yet.

---

### Frontend phases

#### Phase 7: App shell (4–5 days)
- FastAPI + Jinja2 + Tailwind (compiled once) + HTMX + Alpine.js project skeleton.
- Tray icon (pystray) + Quit + Open Sandhi.
- App boot: random localhost port, write lockfile, open default browser, idle-relock timer.
- Login screen (master pw + "Use recovery seed" link).
- Empty 7-page shell with nav, page titles, route stubs returning placeholder HTML.
- One Playwright e2e: first-launch → set pw → log in → see empty Bookings page → quit.

#### Phase 8: Insights page wired (3–4 days) — **earliest demoable page**
- Live HTML rendering of warm-rate headline, cohort panel, RFM table, attribution table, bookings trend chart.
- Backed by Phase 4 queries; works against any seeded data.
- This is the asset gaura uses to onboard pilots and show ongoing value.

#### Phase 9: Clients page wired (4–5 days)
- Sidebar with search, sort, tri-state category filter, sign filters.
- Profile pane: header, booking history strip, most-recent-comm card, screenshot grid (upload + reorder + delete), notes, birth-data block.
- Photo + screenshot uploads write to `<app-data>/Charts/<client_id>/`.

#### Phase 10: Bookings page wired (3–4 days)
- Monthly calendar grid. Click day → drawer of bookings.
- Manual add form (with auto-priced session display + override).
- Import button → mapping wizard UI flow over Phase 6 backend.
- Click booking → jumps to Clients profile.

#### Phase 11: Comms page wired (1 week)
- Port alpha CommsContent.tsx structure to HTMX + Alpine equivalents (events config + groups + routines + linking dialog).
- Recipient sidebar reuses Clients-page filter component.
- Scan → preview carousel → tick/untick → "Accept & Enqueue" wired to Phase 3 backend.
- Test-send dialog wired.

#### Phase 12: Queue + Logic pages wired (4–5 days)
- Queue: next-10 timeline + monthly calendar + handoff batch view + spam-check headline + cancel actions.
- **RYG indicator dot on nav-tab label** (queued count → green/yellow/red per Settings thresholds).
- **"New since last visit" launcher modal** triggered on app open.
- Logic: rule library list sorted by usage + edit-recipients drawer + inline rule editor.

#### Phase 13: Settings page wired (3–4 days)
- All sections from §8 Settings functional: Account (pw rotate, seed view+regen), Comms (creds view, cap, topup paste, auto-handoff toggle, RYG thresholds, test-send), Astro (default zodiac mode, ayanamsa, timezone), Sessions (CRUD), Data (import/export wizards), Telemetry (export-now button, idle lockout, attribution window), About.

#### Phase 14: Packaging (3–4 days)
- PyInstaller bundles for Mac + Win.
- Install script + first-run experience polish.
- Smoke test on a clean Mac VM and a clean Win VM.

#### Phase 15: Pilot 1 install (1–2 days)
- Per Appendix A runbook.

#### Phase 16: Iterate (ongoing)
- Weekly Zoom check-ins, telemetry dumps, bug fixes, per-pilot import adapter shims.

---

### Why this order

1. **De-risks early.** PyInstaller crypto packaging, Twilio onboarding, ephemeris perf, attribution math all proven before any UI exists.
2. **Insights demoable from CLI as soon as Phase 4 ships.** gaura can show pilots real numbers (against seeded fake data) before there's even an Insights *page*. The page is just a viewer for already-working queries.
3. **Frontend phases are mostly dumb glue.** When backend is solid, each page is ~3–5 days of HTML + HTMX wiring. Bugs concentrate in known UI territory rather than spread across stack.
4. **Per-pilot adapter shims (Phase 16) only need backend — no frontend changes** for new file-format imports.

---

## 12. Testing strategy

### 12.1 Unit tests (pytest)
- **Engine:** each operator + tolerance test against a battery of JHora-verified reference charts (see §12.4).
- **Crypto:** pw rotation roundtrip, seed recovery roundtrip, dual-unwrap correctness, idle lockout key wipe, replay attack on topup token.
- **Adapters:** CSV mapping (incl. messy real-world CSV), ICS parsing, JSON round-trip, malformed-input tolerance.
- **Cap enforcement:** enqueue at boundary, topup token verify, replay attack on nonce, auto-handoff cap-aware refusal.
- **Insights queries:** RFM bucketing against synthetic dataset with known correct buckets; warm-rate cohort math; attribution window correctness incl. boundary cases (booking exactly N days after comm).
- **Template rendering:** all `{vars}` resolve, unknown vars left in place + logged, Markdown → HTML round-trip, SMS plain-text flattening.

### 12.2 Performance / load tests (pytest-benchmark)
This was previously cut. **Adding back** because batch perf is core to UX.
- **Engine throughput:** generate N synthetic clients (see §12.5) × M synthetic rules → run `materialize_schedule` over 2y horizon → assert (a) wall time < threshold, (b) `swe_calc_count` matches expected (proves cached-tape optimization is working), (c) precision_achieved_seconds within tolerance.
- Run with N=10/100/1000 clients × M=5/20 rules. Establishes regression baseline.
- **Precision-tier benchmark.** For a fixed workload (100 clients × 10 rules × 2y horizon), run `materialize_schedule` at three precision targets — **5 min, 2 min, 30 s** — and record (wall_time, swe_calc_count) for each. Output table goes into the perf log so we can pick a default with eyes open. Expectation: each halving of precision target adds ~1 binary-refine iteration, i.e. ~10% more `swe.calc_ut` calls, not 10×. If a tier shows non-linear cost, it's a bug.
- **Per-operator microbenchmark.** Separate benchmark per operator (transit/conjunction/retrograde/natal_return) × per planet-class (fast: Moon/Mercury/Venus/Sun; medium: Mars; slow: Jupiter/Saturn; outer: Uranus/Neptune/Pluto). Catches regressions where a step-size or peak-speed table edit silently 10×'s one operator. Includes the three pathological cases from §6 operator nuances: Moon-perigee 3°-orb conjunction; Jupiter-Saturn pair across a retrograde loop (must emit 3 events); Mars station refine.
- **Insights queries:** synthetic dataset of 1000 clients × 5y bookings × 50k comms → assert each insight query returns in <500ms.
- Run on every CI build, fail if regression > 50%.

### 12.3 e2e tests (Playwright)
**Important framing per gaura:** Playwright is much stronger as a **screenshot-diff visual regression tool** than as a behavioral test runner. Lean accordingly:
- **Primary mode: screenshot diffs.** For each major page state, take a screenshot **cropped to the region of interest** (e.g. just the Insights warm-rate panel, just the Queue calendar, just the Clients sidebar) and compare against a stored baseline. Detects unintended visual regressions; tolerates dynamic content changes only in the allowed regions.
- **Secondary: golden path navigation.** A few flows that exercise multi-page state changes (first-launch setup, import → enqueue → handoff). Trace-on-failure enabled.
- **Don't lean on Playwright for fine-grained interaction testing** of dynamic widgets (drag-resize, carousel, complex form state) — use API-level pytest instead, asserting backend state after the action.
- Cropping rule: the test author specifies a CSS selector or bounding box per screenshot assertion; Playwright crops before comparing.

### 12.4 Reference chart battery (JHora-gathered)
**Replaces the "gaura's chart only" plan.** The user collects a battery of charts via JHora covering deliberate edge cases. Famous public-domain birth data is the source — no pilot chart needed for tests.

Chart battery to gather (target ~12 charts):

| # | Subject | Notable feature being tested |
|---|---|---|
| 1 | Mahatma Gandhi (1869-10-02 07:11 Porbandar IN) | Pre-1900 date, Indian birthplace, sidereal benchmark |
| 2 | Albert Einstein (1879-03-14 11:30 Ulm DE) | European tropical benchmark, near vernal equinox |
| 3 | Carl Sagan (1934-11-09 05:05 Brooklyn US) | Northern hemisphere, DST-era |
| 4 | Frida Kahlo (1907-07-06 08:30 Coyoacán MX) | Mid-latitude, mid-century, summer solstice nearby |
| 5 | Nelson Mandela (1918-07-18 14:45 Mvezo ZA) | Southern hemisphere, low-southern latitude |
| 6 | Sun Yat-sen (1866-11-12 03:00 Cuiheng CN) | East Asia, pre-IANA tz boundary |
| 7 | Captain Cook (1728-10-27 05:30 Marton UK) | 18th century, Julian/Gregorian boundary era |
| 8 | A southern-hemisphere AU astrologer's own chart (gaura's) | Australia/Sydney tz, Canberra-area, used in alpha |
| 9 | Polar latitude test: someone born above 66°N | Tests house system degeneracy near poles (whole-sign degenerates gracefully; Placidus would fail) |
| 10 | Equatorial test: someone born at <5° latitude | Tests house computation symmetry |
| 11 | Same-city DST-vs-not pair: two charts in Sydney, one in Jan (DST), one in July (non-DST), same time-of-day | Tests timezone+DST handling explicitly |
| 12 | Future date: 2050-06-21 12:00 Canberra | Tests ephemeris range and forward-projection |

For each chart, gaura records via JHora in a JSON fixture:
- Natal planetary positions (longitude, sign, house) for D1
- Navamsa (D9) positions
- Ascendant
- A handful of known transit dates (e.g. "Saturn enters Aquarius on YYYY-MM-DD") — at least 5 per chart
- For dasha-eligible charts, dasha period boundaries — **but dashas are deferred from MVP**, so only collect if easy.

Tolerances:
- Planetary positions: **±0.1° (6 arcmin)**
- Coarse-mode event dates: **±6 hours** (matches the queue-time precision tier)
- Fine-mode event times: **±2 minutes** (matches the send-time precision tier)
- Dasha boundaries (if collected): ±6 hours

Spec for what to gather lives in `docs/superpowers/refs/jhora-chart-battery.md` — written before Phase 2 starts.

### 12.5 Synthetic data pipeline (two-stage)

**Stage A: Plausible chart synthesis (used early, by Phase 2 perf tests)**
Generates random-but-plausible birth data for stress-testing the engine with no PII. Output is a list of `(birth_date, birth_time, birth_lat, birth_lon, birth_tz)` tuples.
- Date range: 1900-01-01 to 2010-12-31, uniform.
- Time of day: uniform 24h.
- Location: weighted-random pick from a curated list of ~500 real cities (with proper IANA tz mapping). Avoids polar/equatorial unless the test specifies.
- Output ingested by perf tests as synthetic clients with computed natal charts.
- CLI: `sandhi devtools synth-charts --count 1000 --seed 42 --output charts.jsonl`

**Stage B: Plausible CRM-life synthesis (used later, by Phase 4 insights perf tests + Phase 8+ frontend dev)**
Builds a plausible solo-astrologer practice on top of synthetic charts. Distributions calibrated to gaura's stated reality, not generic SaaS assumptions.

**Window:** 2022-01-01 → 2026-04-17 (≈4.3 years).

**Sessions per week:** 4-10, **median 5.5**. Modeled as a slightly-skewed distribution clamped to [4, 10].

**Day-of-week:** ~85% weekdays (Mon-Fri), ~15% weekends. Weekend bookings exist but are rare.

**Time-of-day:** core 09:00-16:00 local; ~5% outliers outside this range (early morning / evening).

**Session length:** 70% are 1.5h; remaining 30% split between 1h and 2h.

**Rate:** flat **$180 / hour** (90-min session = $270, 1h = $180, 2h = $360). Single rate, no session-type pricing differentiation in synthetic data — astrologer can configure session types in Settings, but synth defaults to one type.

**Cancellations:** 1 cancellation per 4 actually-completed sessions (i.e. ~20% of attempted bookings cancel; cancellations recorded as `status='cancelled'` in bookings table, not deleted).

**Client return cadence (of clients who have had ≥1 session):**
- 60% never return (one-and-done)
- 20% return ~every 6 months
- 9% return ~every 3 months
- 1% return ~every month

These are the **churn weights** the Insights warm-rate metric is designed to surface. The synth dataset must therefore yield a known warm-rate (clients with ≥2 sessions ÷ total clients) of ~40% by construction — Insights tests assert against that known value.

**Names:** random from `faker` (en_AU locale). No deterministic mapping to chart, no celebrity overlap.

**Notes:** lorem ipsum, 50-300 words per session. Not derived from chart, not consistent across sessions for the same client. Sandhi MVP makes no use of note content; this is just to populate the field for UI development.

**Profile photos:** pool of 20 reused images:
- 10 stock professional headshots (royalty-free; bundled with devtools)
- 10 cat photos from `https://cataas.com/cat?id=N` (cached locally on first synth run, then reused)

Clients pick from pool round-robin, so each photo appears across multiple synthetic clients. This is fine — the goal is "every UI element has SOMETHING in it", not photo realism.

**Engagement / comms data: NONE.** Sandhi MVP has no source-of-truth data on how clients are engaging with comms (no read receipts on SMS, no email open tracking, no link-click attribution). The synthetic pipeline must NOT fabricate this. The `comms_log` table will hold delivery-outcome rows (delivered / bounced / failed) for synthesized comms sends, because that data does exist (provider returns it). But anything beyond delivery — opens, clicks, reply correlation, sentiment — does not exist and must not be synthesized. The `E` term in R+F+M+E is computed strictly from `(comm sent timestamp, next booking timestamp)` correlation, which IS synthesizable from booking + comms tables.

**CLI:** `sandhi devtools synth-practice --astrologer-id 1 --years 4 --seed 42 --start 2022-01-01`

Both stages are **devtools commands**, not exposed in production UI. Reproducible via seed.

### 12.6 NOT in MVP test scope
- Sync conflict resolution (no sync)
- Multi-device tests (single device)
- Migration tests (greenfield, no migration story yet)

---

## 13. Out-of-scope cut list (deferred to V1)

| Feature | Why cut from MVP |
|---|---|
| Multi-device sync | Pilot is single-machine. Adds months of work. |
| AU server, dumb-pipe transport | No multi-device → no sync transport needed. |
| TOTP, WebAuthn, QR pairing | Master pw + seed is enough for pilot scale. |
| Auto-update (tufup, signing) | Screen-share update model covers ≤5 pilots. |
| Dashas, ashtakavarga, pancha pakshi | Not requested by pilots. Not validated demand. |
| Varga beyond D9 | D9 covers core Vedic need. Others are V1+ if asked. |
| Internal/aggregate insights | gaura builds separately on the Proton dumps. |
| License enforcement | Trust-based at pilot scale. |
| Calendly OAuth | Manual file imports cover ≤5 pilots. |
| pywebview / Electron | Browser launch is simpler and sufficient. |
| Per-rule template body editor with rich-text / preview | Free-text body sufficient for MVP; rich-text and per-pilot template library deferred. |

---

## 14. Risks & open questions

### Risks
1. **PyInstaller bundling on Windows.** Day-1 spike confirms `cryptography` + `argon2-cffi` + `pyswisseph` all package cleanly. Risk is much lower since SQLCipher was swapped out (§5), but Windows + PyInstaller is always worth a smoke test.
2. **Twilio AU sub-account onboarding.** Twilio's AU sub-account flow has been finicky historically. Confirm before pilot 1 install.
3. **Pilot data import chaos.** White-glove pilot data is messy CSVs/spreadsheets. Mapping wizard must be forgiving.
4. **Browser tab UX.** "Open Sandhi" from tray may spawn duplicates. Documented limitation; pilots will live with it. If it's a regular complaint, V1 revisits pywebview.
5. **Telemetry collection cadence.** Relying on weekly screen-share grabs. If a pilot skips check-ins, data gap. Settings export button is the fallback.

### Open questions to resolve before Phase 1 (DB + crypto core)
- [ ] Do we need to support importing existing photos for clients (matching name → contact photo) or is photo-paste-per-client manual-only? **Default: manual-only.**
- [ ] Do we need to record cancelled/no-show bookings explicitly or just delete them? **Default: explicit status, never delete (telemetry needs it).**
- [ ] What format is the operator HMAC topup token? Suggest `base64url(payload_json) + "." + base64url(hmac_sha256(payload, secret))`. **Default: that.**
- [ ] What's the time-of-day default for `send_at` when only a date is materialized? Suggest 9am in astrologer's tz. **Default: 9am.**

---

## Appendix A: Pilot operations runbook

### Before pilot 1 install
1. Confirm Day-1 spike passed on Mac AND Win.
2. Twilio: master account created, AU sub-accounts available, AU phone numbers purchased per pilot ($3 AUD/mo absorbed).
3. Resend: domain `sandhi.com.au` verified, DNS records (SPF/DKIM/DMARC) in place.
4. Proton Drive shared folder created per pilot (`Sandhi Telemetry — <pilot>`).
5. Topup HMAC secret generated, stored in 1Password / equivalent.
6. Phase 2 Insights stub demo'd to pilot, expectations set.

### At install (Zoom screen-share)
1. Install VSCode if absent.
2. Pilot logs into gaura's GitHub via VSCode account.
3. Clone repo to `~/Sandhi-source/`.
4. Run `./install.sh` (Mac) / `install.bat` (Win) — installs Python deps, builds Tailwind, creates app-data dir.
5. Run `./run.sh` — boots app, opens browser.
6. First-launch flow: set master pw → display + verify recovery seed → **zodiac-default modal (sidereal | tropical)** → set ayanamsa/timezone (house-system pre-set from zodiac choice, editable in Settings) → set session types → enter Twilio creds + phone number + Resend creds + spend cap.
7. Import client data: walk through mapping wizard with pilot's CSV.
8. Import bookings: walk through ICS or CSV.
9. Send test SMS to pilot's own phone.
10. Send test email to pilot's own email.
11. Configure first real rule (e.g. "Saturn return ±6mo, Champions cohort").
12. Preview + enqueue + approve handoff batch + verify in Twilio dashboard.
13. Hand over.

### Weekly check-in (Zoom)
1. Pilot screen-shares Sandhi.
2. Walk through Insights page: warm-rate trend, cohort panel, attribution table.
3. Discuss what rules they've added/cancelled, what messages went out, any complaints from clients.
4. Hidden hotkey `Cmd+Shift+E` to dump telemetry → grab via screen-share.
5. `git pull && restart` for any bug fixes / new features.
6. Note any per-pilot adapter / shim work needed.

### Topup
1. Pilot hits cap → app + email + Signal alert to gaura.
2. Pilot messages gaura, decides amount.
3. gaura takes payment out-of-band.
4. gaura runs `python tools/issue_topup.py --pilot <id> --new_cap_cents <N> --expiry <ts>` → prints token.
5. gaura texts token to pilot.
6. Pilot pastes in Settings → cap bumped locally + on Twilio sub-account.

---

## Appendix B: What gets carried forward to V1

When MVP validates the hypothesis, V1 reuses:
- Astro engine (extended with dashas if validated demand)
- Local data model (extended with sync tables: `hlc_ts, hlc_node, tombstone, tombstone_at` columns added per V1 spec)
- Comms architecture (extended with full provider scheduled-send, server-side comms queue)
- Page UX (largely as-is, polish pass)
- Crypto (extended with TOTP + WebAuthn + envelope encryption per V1 spec)

What gets thrown away:
- Screen-share update model (replaced by tufup auto-update)
- Manual telemetry export (replaced by opt-in phone-home)
- Hardcoded mock Insights stub (replaced by live data — Phase 9 already does this)
- Per-pilot bespoke adapters (replaced by self-serve mapping in V1)

---

**End of MVP design spec.**
