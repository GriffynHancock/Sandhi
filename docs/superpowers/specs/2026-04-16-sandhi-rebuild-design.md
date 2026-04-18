# Sandhi Rebuild — Design Spec

**Date:** 2026-04-16
**Status:** Approved for planning. Implementation plan to follow.
**Scope:** Greenfield rebuild of Sandhi (the alpha CRM at `/Users/gaura/Sandhi`) into a new repo with a new stack. Replaces ~40k LoC mixed Python/React with a smaller, simpler, single-language codebase.

---

## 1. Overview

### Product
Sandhi is a CRM for solo mystic healers (jyotishi practising sidereal or tropical astrology). It is the *business* tool of the practice — clients, bookings, session notes, charts, and astrologically-triggered comms. Not a chart-interpretation assistant. Not a full ERP.

### Why rebuild
The current alpha (~5.4k LoC Python backend, ~12k LoC React frontend, large fraction unused shadcn UI primitives) carries duplicated API layers, hardcoded test data in production paths, and a frontend stack that is heavier than the product warrants. Rebuilding is cheaper than untangling, given the rebuild also needs to add: encryption, multi-device sync, MFA, recovery, telemetry, an Insights page, and cross-platform packaging — none of which exist in the alpha.

### Success criteria
- One installer per OS (macOS 11+, Windows 10+, Ubuntu 20.04+ / equivalent Linux). Trivial install for non-technical operators.
- Client PII never leaves the operator's machine in readable form.
- Telemetry sufficient to prove warm-client lift in the pilot cohort and answer "did template X cause booking Y" causality queries.
- All current alpha features present: clients, bookings, session notes, charts, comms email+SMS, queue, scheduler, transit-triggered automation, templates.
- Plus: Insights page (operator-facing metrics), local auth with TOTP MFA, encryption at rest, multi-device sync, recovery passphrase + passkey support, auto-update.

### Non-goals (v1)
Mobile app, i18n, custom PDF report generation, video calls, in-app payments, AI chart interpretation, vargas beyond D1 + D9, client self-service portal, public API, marketplace/plugins.

---

## 2. Stack (locked)

### Desktop
| Layer | Choice | Why |
|---|---|---|
| Language | Python 3.12+ | Reuses verified `pyswisseph` astro layer; one language across whole app |
| Web framework | FastAPI | Already in the alpha; serves localhost on `127.0.0.1:<random_port>` |
| Templates | Jinja2 | Server-side rendering; HTMX returns partials |
| Frontend | HTMX + Alpine.js + Tailwind | No Node toolchain, no TypeScript, no build step beyond Tailwind CSS compile |
| Desktop shell | pywebview | Native OS webview pointed at local FastAPI; ~5 yr stable |
| System tray | pystray | Cross-platform tray icon for "running in background" |
| Local DB | SQLite via SQLCipher | Transparent AES encryption of the whole DB file |
| Background jobs | APScheduler (in-process) | Idle-relock timer, sync coordination, monthly horizon extension |
| Astro engine | pyswisseph (Swiss Ephemeris) | JHora cross-checked; reused from alpha |
| Packaging | PyInstaller | Single installer per OS; ~60–80MB |
| Auto-update | tufup | TUF-based signed delta updates |

### Server
| Layer | Choice | Why |
|---|---|---|
| Language | Python 3.12+ | Same as desktop, shared models possible |
| Framework | FastAPI | Same as desktop |
| Database | PostgreSQL 15+ | Telemetry + sync metadata |
| Object storage | AWS S3 (Sydney bucket) | Encrypted blob bytes |
| Background jobs | APScheduler (in-process) | Comms dispatcher, telemetry rollup, sync GC |
| Migrations | Alembic | Standard SQLAlchemy migration tool |
| Reverse proxy | Caddy | Automatic Let's Encrypt TLS |
| Hosting | Single AWS `ap-southeast-2` VM (~$30/mo) | AU privacy law requires AU residency; scales to 4000-user cap |

### Identity / cryptography
| Layer | Choice | Why |
|---|---|---|
| KDF | Argon2id | Modern memory-hard KDF |
| Symmetric | AES-256-GCM | Authenticated encryption |
| Asymmetric (signing) | Ed25519 | Per-device signing keypair for sync blob authenticity |
| Asymmetric (encryption) | RSA-4096 | Server's comms-payload encryption key (hybrid encryption) |
| MFA | TOTP RFC 6238 (`pyotp`) | Google Authenticator compatible |
| Passkey | WebAuthn | Optional alternative login |

---

## 3. Desktop module decomposition

```
sandhi/
├── app.py                   # FastAPI factory, route registration, pywebview bootstrap
├── config.py                # pydantic-settings: paths, ports, URLs, env
├── auth/
│   ├── master_key.py        # Argon2id KDF, MK derivation, MFA verify
│   ├── envelope.py          # DEK wrap/unwrap, key rotation
│   ├── session.py           # in-memory unlocked-state, idle-timeout relock
│   └── passkey.py           # WebAuthn registration + assertion
├── storage/
│   ├── db.py                # SQLCipher connection, migrations runner
│   ├── hlc.py               # Hybrid Logical Clock (~50 LoC)
│   ├── models.py            # SQL schema files + Pydantic row dataclasses
│   ├── repo_clients.py      # client CRUD
│   ├── repo_bookings.py     # booking CRUD
│   ├── repo_notes.py        # append-only notes
│   ├── repo_comms.py        # local comms queue mirror, scheduling intents
│   └── repo_telemetry.py    # local engagement event buffer
├── astro/
│   ├── engine.py            # pyswisseph wrapper (port from current chart.py)
│   ├── transits.py          # transit detection + materialize_schedule
│   ├── varga.py             # divisional charts (D1 + D9 v1)
│   ├── dasha.py             # vimshottari periods
│   └── chart_render.py      # SVG generation (north + south Indian styles)
├── comms/
│   ├── templates.py         # template loading, Jinja variable substitution
│   ├── triggers.py          # rule engine (component combos → fire dates)
│   └── queue_local.py       # local intent queue, ships to server
├── sync/
│   ├── client.py            # push/pull/ack against AU server
│   ├── deltas.py            # row-version → delta encoding
│   ├── encryption.py        # AES-GCM wrap/unwrap with DEK_sync_blobs + Ed25519 signing
│   └── conflict_log.py      # records LWW losers for recovery UI
├── telemetry/
│   ├── events.py            # event constructors, local buffer
│   └── shipper.py           # batched POST to server (5 min cadence)
├── routes/
│   ├── ui_clients.py        # HTMX endpoints returning Jinja partials
│   ├── ui_bookings.py
│   ├── ui_notes.py
│   ├── ui_comms.py          # incl. comms queue management
│   ├── ui_insights.py       # Insights page
│   ├── ui_settings.py       # incl. sync history, conflict log, telemetry transparency
│   └── ui_auth.py           # login, MFA, recovery, device pairing
├── templates/               # Jinja2 layouts + partials per route
├── static/                  # tailwind output, htmx.min.js, alpine.min.js
└── desktop/
    ├── window.py            # pywebview bootstrap, close → minimize-to-tray
    └── tray.py              # pystray menu: Open / Sync status / Quit
```

**Why this shape:** one aggregate per repo file (each <300 LoC); subsystems (`astro/`, `sync/`, `auth/`) self-contained with tight interfaces; routes are thin (parse → call repo → render template); templates mirror routes 1:1.

**Process behaviour:** closing the window does NOT exit. `window.events.closing` is intercepted; the window hides; `pystray` shows a tray icon. Background threads (sync, telemetry, comms uploader) continue running. "Quit Sandhi" from the tray flushes pending sync deltas, closes SQLCipher, exits cleanly.

---

## 4. Local data model (SQLCipher schema)

Every mutable + synced table includes:
```sql
hlc_ts        INTEGER NOT NULL,    -- HLC timestamp (logical)
hlc_node      TEXT NOT NULL,       -- device ID that wrote this row
tombstone     INTEGER DEFAULT 0,   -- soft delete for sync (1 = deleted)
tombstone_at  TEXT                 -- when tombstoned, for purge job
```

### Core CRM

```sql
clients (
  id              TEXT PRIMARY KEY,  -- UUID
  full_name       TEXT NOT NULL,
  email           TEXT,
  phone           TEXT,
  date_of_birth   TEXT,              -- ISO date
  birth_time      TEXT,              -- HH:MM, nullable
  birth_city      TEXT,
  birth_lat       REAL,
  birth_lon       REAL,
  timezone        TEXT,              -- Olson name (e.g. "Australia/Sydney"), NOT UTC offset
  zodiac_system   TEXT DEFAULT 'sidereal',  -- 'sidereal' | 'tropical'
  ayanamsa        TEXT DEFAULT 'lahiri',
  profile_photo   BLOB,
  photo_mime      TEXT,              -- MIME type for serving the photo
  tags            TEXT,              -- JSON array
  notes_general   TEXT,
  created_at      TEXT NOT NULL,
  hlc_ts, hlc_node, tombstone, tombstone_at
);
CREATE INDEX idx_clients_hlc ON clients(hlc_ts);

bookings (
  id              TEXT PRIMARY KEY,
  client_id       TEXT NOT NULL REFERENCES clients(id),
  scheduled_at    TEXT NOT NULL,
  duration_min    INTEGER,
  service_type    TEXT,
  amount_cents    INTEGER,
  currency        TEXT DEFAULT 'AUD',
  status          TEXT DEFAULT 'scheduled',
  created_at      TEXT NOT NULL,
  hlc_ts, hlc_node, tombstone, tombstone_at
);
CREATE INDEX idx_bookings_hlc ON bookings(hlc_ts);
CREATE INDEX idx_bookings_client_id ON bookings(client_id);

note_entries (                    -- append-only, no merge conflicts
  id              TEXT PRIMARY KEY,
  booking_id      TEXT REFERENCES bookings(id),
  client_id       TEXT NOT NULL REFERENCES clients(id),
  content         TEXT NOT NULL,
  created_at      TEXT NOT NULL,
  hlc_ts, hlc_node, tombstone, tombstone_at
);
CREATE INDEX idx_note_entries_hlc ON note_entries(hlc_ts);
CREATE INDEX idx_note_entries_client_id ON note_entries(client_id);
```

### Astro

```sql
chart_cache (                      -- derived data, NOT synced
  id              TEXT PRIMARY KEY,
  client_id       TEXT NOT NULL REFERENCES clients(id),
  chart_type      TEXT NOT NULL,   -- 'natal'|'transit'|'varga_d9'
  params_hash     TEXT NOT NULL,   -- SHA256(utc_ts + lat + lon + ayanamsa + zodiac_system + chart_type)
  result_json     TEXT NOT NULL,
  svg_cache       TEXT,
  computed_at     TEXT NOT NULL
);
```

**Cache key invariants:** hash is computed from the **UTC timestamp** (derived from local time + Olson timezone), NOT local time + zone string. This avoids DST-boundary ambiguity. `zodiac_system` is in the hash because tropical and sidereal yield different positions for the same birth data.

### Comms

```sql
comms_templates (
  id              TEXT PRIMARY KEY,
  name            TEXT NOT NULL,
  kind            TEXT NOT NULL,   -- 'system' | 'custom'
  channel         TEXT NOT NULL,   -- 'email' | 'sms'
  subject         TEXT,
  body_template   TEXT NOT NULL,   -- Jinja with {{client.name}} etc.
  created_at      TEXT NOT NULL,
  hlc_ts, hlc_node, tombstone, tombstone_at
);
CREATE INDEX idx_comms_templates_hlc ON comms_templates(hlc_ts);

comms_trigger_rules (
  id              TEXT PRIMARY KEY,
  name            TEXT NOT NULL,
  rule_json       TEXT NOT NULL,
  components      TEXT NOT NULL,   -- JSON enum array: ['moon_house','lunar_phase']
  zodiac_system   TEXT NOT NULL,   -- 'sidereal' | 'tropical' (rule was built under)
  template_id     TEXT REFERENCES comms_templates(id),
  horizon_months  INTEGER DEFAULT 12,
  generation      INTEGER DEFAULT 1,  -- bumped on edit, used for race-safe queue cleanup
  enabled         INTEGER DEFAULT 1,
  created_at      TEXT NOT NULL,
  hlc_ts, hlc_node, tombstone, tombstone_at
);
CREATE INDEX idx_comms_trigger_rules_hlc ON comms_trigger_rules(hlc_ts);

comms_queue (                       -- materialized schedule; each row = one concrete message
  id              TEXT PRIMARY KEY,
  client_id       TEXT NOT NULL REFERENCES clients(id),
  template_id     TEXT REFERENCES comms_templates(id),
  trigger_rule_id TEXT REFERENCES comms_trigger_rules(id),
  rule_generation INTEGER NOT NULL,  -- which generation of the rule produced this row
  channel         TEXT NOT NULL,
  recipient       TEXT NOT NULL,     -- phone or email; stays local
  rendered_body   TEXT NOT NULL,
  zodiac_system   TEXT NOT NULL,
  fire_at         TEXT NOT NULL,
  status          TEXT DEFAULT 'pending_upload',
    -- 'pending_upload' → 'uploaded' → 'sent' | 'failed' | 'cancelled' | 'superseded'
  server_ref      TEXT,              -- ID returned by server after upload
  created_at      TEXT NOT NULL,
  hlc_ts, hlc_node, tombstone, tombstone_at
);
CREATE INDEX idx_comms_queue_hlc ON comms_queue(hlc_ts);
CREATE INDEX idx_comms_queue_client_id ON comms_queue(client_id);
CREATE INDEX idx_comms_queue_status_fire ON comms_queue(status, fire_at);
```

### Auth / device

```sql
devices (
  id                  TEXT PRIMARY KEY,
  name                TEXT NOT NULL,    -- "Gaura's MacBook"
  registered_at       TEXT NOT NULL,
  last_seen_at        TEXT,
  revoked             INTEGER DEFAULT 0,
  signing_public_key  TEXT NOT NULL,    -- Ed25519 base64
  signing_private_key TEXT NOT NULL     -- encrypted with DEK_local_db
);

local_keyring (                          -- DEKs wrapped by MK
  domain              TEXT PRIMARY KEY,  -- 'sync_blobs' | 'attachments' | etc
  wrapped_dek         BLOB NOT NULL,
  created_at          TEXT NOT NULL
);
```

### Telemetry buffer + sync state

```sql
telemetry_outbox (                       -- local-only, NOT synced
  id              TEXT PRIMARY KEY,
  event_type      TEXT NOT NULL,         -- 'engagement' | 'business' | 'comms'
  payload_json    TEXT NOT NULL,
  created_at      TEXT NOT NULL,
  shipped         INTEGER DEFAULT 0
);

sync_state (
  id              TEXT PRIMARY KEY,      -- 'push' | 'pull'
  last_hlc_ts     INTEGER NOT NULL,
  last_hlc_node   TEXT NOT NULL,         -- composite tie-breaker
  last_synced_at  TEXT NOT NULL
);

conflict_log (
  id              TEXT PRIMARY KEY,
  table_name      TEXT NOT NULL,
  row_id          TEXT NOT NULL,
  loser_data      TEXT NOT NULL,         -- full JSON of overridden row
  winner_device   TEXT NOT NULL,
  loser_device    TEXT NOT NULL,
  winner_hlc      INTEGER NOT NULL,
  loser_hlc       INTEGER NOT NULL,
  resolved_at     TEXT,
  resolution      TEXT,                  -- 'accepted' | 'restored'
  created_at      TEXT NOT NULL
);

schema_migrations (
  version         INTEGER PRIMARY KEY,
  applied_at      TEXT NOT NULL
);
```

---

## 5. Sync protocol

### Hybrid Logical Clock

Per device:
```
HLC = (wall_clock_ms, logical_counter, node_id)
HLC.now():
    wall = current_wall_clock_ms()
    if wall > last.wall:
        return (wall, 0, node_id)
    else:
        return (last.wall, last.logical + 1, node_id)
HLC.merge(remote):
    wall = max(local.wall, remote.wall, current_wall_clock_ms())
    logical = (
        local.logical + 1 if wall == local.wall else
        remote.logical + 1 if wall == remote.wall else
        0
    )
    return (wall, logical, node_id)
```

Stored on each row as `hlc_ts INTEGER` (packed `wall<<16 | logical`) and `hlc_node TEXT`. Total ordering: `(hlc_ts, hlc_node)` lexicographic.

### Push flow

```
1. Local write → row.hlc = HLC.now(), row.hlc_node = this_device
2. Sync thread (every 30s, or manual "Sync now"):
   SELECT * FROM <table> 
   WHERE hlc_ts > :last_hlc 
      OR (hlc_ts = :last_hlc AND hlc_node > :last_hlc_node)
   ORDER BY hlc_ts, hlc_node
   LIMIT 1000;
3. Group rows into delta bundle (JSON: [{table, row_id, op, row_data}, ...])
4. SHA256 hash of plaintext bundle → sign with this device's Ed25519 private key
5. Encrypt bundle with DEK_sync_blobs (AES-256-GCM)
6. POST /sync/push {
     account_id, device_id, encrypted_blob, hlc_min, hlc_max,
     plaintext_hash, signature
   }
7. Server stores blob in S3, metadata + signature in Postgres
8. Update sync_state: last_hlc_ts, last_hlc_node = max of pushed
```

### Pull flow

```
1. GET /sync/pull {account_id, device_id, since_hlc_ts}
2. Server returns blob refs from OTHER devices, ordered by hlc_min ASC
3. For each blob:
   a. Download bytes from S3
   b. Verify Ed25519 signature using sender's public key (cached)
   c. If signature invalid → log + skip + alert (compromised server)
   d. Decrypt with DEK_sync_blobs
   e. For each row in delta:
      Compare incoming (hlc_ts, hlc_node) vs local (hlc_ts, hlc_node)
      Tombstone-aware LWW (both directions):
        - incoming wins (greater HLC) → apply (set/restore/delete as op dictates),
          log local row in conflict_log if it had data
        - local wins → log incoming in conflict_log, do nothing locally
        - row missing locally → insert (no conflict)
      note_entries: always insert (append-only)
4. POST /sync/ack {account_id, device_id, blob_ids}
5. Server records ack; when all active devices have acked → blob GC-eligible
```

### Tombstone semantics
- Edit then delete on device A, edit on device B, both offline → on reconnect:
  - If A's tombstone HLC > B's edit HLC → B's edit logged as loser, row deleted
  - If B's edit HLC > A's tombstone HLC → A's tombstone logged as loser, row resurrected with B's data

### New-device bootstrap (default = manual)

```
1. New device launches, asks for pairing
2. Existing device generates pairing token (10-min one-time)
3. Token displayed as QR + 6-digit fallback
4. New device sends POST /sync/devices/register with:
     pairing_token, device_id, name, signing_public_key
5. Server validates token, creates server_devices row
6. Server returns max_hlc_seen for the account
7. New device initializes local HLC = max(max_hlc_seen + 1, wall_clock)
8. New device has empty DB. Operator manually exports archive from 
   existing device (encrypted bundle of DB + uploads), transfers via 
   USB/AirDrop/email, imports on new device
9. Once imported, new device begins normal sync (push/pull)
```

Server-side snapshots (auto-bootstrap from server) deferred to post-v1.

### Edge cases handled
| Case | Behaviour |
|---|---|
| Both offline, edit same row | Both push on reconnect. Server stores both. Each pulls the other. LWW resolves. Loser logged. |
| Device lost forever | Operator revokes via dashboard. Server records `revoked_at`. GC ignores acks from this device for blobs created after revocation. |
| App crashes mid-sync | `sync_state` persisted. On restart, resume from last known HLC. Blobs are idempotent. |
| Clock skew between devices | HLC handles this by design. |
| Compromised server injects fake blob | Ed25519 signature verification fails → blob rejected, alert raised. |
| Tombstone purge | Rows with `tombstone_at < now() - 30d` AND fully-acked deltas are physically deleted by weekly job. |

### Server sync API (5 endpoints)
| Method | Path | Auth | Purpose |
|---|---|---|---|
| `POST` | `/sync/push` | JWT | Upload signed encrypted delta blob |
| `GET` | `/sync/pull` | JWT | List blobs from other devices since HLC |
| `GET` | `/sync/blob/{id}` | JWT | Download blob bytes |
| `POST` | `/sync/ack` | JWT | Mark blobs received |
| `POST` | `/sync/devices` | JWT + TOTP | Register/revoke device |

What the server **never** sees: row contents, client names, birth data, notes, phone numbers, message bodies. Server sees: account_id, device_id, blob bytes (encrypted), HLC ranges, signatures, sizes, timestamps.

---

## 6. AU server (separate repo: `sandhi-server/`)

### Module layout

```
sandhi-server/
├── app.py                    # FastAPI factory, middleware, startup/shutdown
├── config.py                 # pydantic-settings
├── auth/
│   ├── accounts.py           # account CRUD, subscription status check
│   ├── devices.py            # device registration, revocation, public key store
│   ├── pairing.py            # pairing_tokens table + flow
│   ├── jwt.py                # short-lived JWT + refresh token rotation
│   └── middleware.py         # auth + subscription check on every request
├── sync/
│   ├── routes.py             # 5 sync endpoints
│   ├── storage.py            # S3 put/get/delete
│   ├── gc.py                 # weekly: prune fully-acked blobs
│   └── hlc_tracker.py        # max_hlc_seen per account
├── comms/
│   ├── routes.py             # POST /comms/enqueue, GET /comms/status, DELETE /comms/{id}
│   ├── queue.py              # Postgres-backed queue
│   ├── dispatcher.py         # hourly cron: hand off to provider in 35d window
│   ├── providers/
│   │   ├── twilio_sms.py
│   │   ├── resend_email.py
│   │   └── smsgate_sms.py
│   ├── purge.py              # post-send: wipe payload bytes after 7d
│   └── public_key.py         # GET /comms/public-key for desktop hybrid encryption
├── telemetry/
│   ├── routes.py             # POST /telemetry/ingest (batched)
│   ├── rollup.py             # nightly: events → users_daily_rollup
│   └── admin_queries.py      # cross-user aggregates
├── db/
│   ├── models.py             # SQLAlchemy
│   ├── migrations/           # Alembic
│   └── session.py
├── jobs/
│   ├── scheduler.py          # APScheduler: hourly comms, nightly rollup, weekly GC
│   └── health.py             # queue depth, sync lag, S3 reachability
└── admin/
    ├── routes.py             # internal: user list, subscription override, metrics
    └── dashboard.py          # Jinja2 admin pages (M4)
```

### PostgreSQL schema

```sql
-- ─── Accounts ───
accounts (
  id                      TEXT PRIMARY KEY,
  email                   TEXT UNIQUE NOT NULL,
  password_hash           TEXT NOT NULL,    -- Argon2id of derived auth credential
  totp_secret             TEXT,             -- encrypted at rest
  timezone                TEXT,             -- Olson, for comms dispatch in operator's local time
  subscription_status     TEXT DEFAULT 'trial',  -- 'trial'|'active'|'lapsed'|'whiteglove'
  subscription_expires_at TIMESTAMP,
  created_at              TIMESTAMP NOT NULL
);

server_devices (
  id                  TEXT PRIMARY KEY,
  account_id          TEXT NOT NULL REFERENCES accounts(id),
  name                TEXT NOT NULL,
  signing_public_key  TEXT NOT NULL,        -- Ed25519
  registered_at       TIMESTAMP NOT NULL,
  last_seen_at        TIMESTAMP,
  revoked_at          TIMESTAMP             -- null = active
);

pairing_tokens (
  token             TEXT PRIMARY KEY,       -- random short-lived
  account_id        TEXT NOT NULL REFERENCES accounts(id),
  created_by_device TEXT NOT NULL,
  expires_at        TIMESTAMP NOT NULL,     -- creation + 10 min
  used_by_device    TEXT,                   -- set when claimed (one-time use)
  created_at        TIMESTAMP NOT NULL
);

refresh_tokens (
  token_hash        TEXT PRIMARY KEY,
  account_id        TEXT NOT NULL REFERENCES accounts(id),
  device_id         TEXT NOT NULL REFERENCES server_devices(id),
  expires_at        TIMESTAMP NOT NULL,     -- creation + 30d
  rotated_at        TIMESTAMP,              -- non-null = invalidated by use
  created_at        TIMESTAMP NOT NULL
);

-- ─── Sync ───
sync_blobs (
  id           TEXT PRIMARY KEY,
  account_id   TEXT NOT NULL REFERENCES accounts(id),
  device_id    TEXT NOT NULL REFERENCES server_devices(id),
  s3_key       TEXT NOT NULL,
  hlc_min      BIGINT NOT NULL,
  hlc_max      BIGINT NOT NULL,
  size_bytes   INTEGER NOT NULL,
  signature    TEXT NOT NULL,               -- Ed25519
  created_at   TIMESTAMP NOT NULL
);
CREATE INDEX idx_sync_blobs_account_hlc ON sync_blobs(account_id, hlc_max);
CREATE INDEX idx_sync_blobs_account_created ON sync_blobs(account_id, created_at);

sync_acks (
  blob_id    TEXT NOT NULL REFERENCES sync_blobs(id),
  device_id  TEXT NOT NULL REFERENCES server_devices(id),
  acked_at   TIMESTAMP NOT NULL,
  PRIMARY KEY (blob_id, device_id)
);

account_hlc_watermark (
  account_id    TEXT PRIMARY KEY REFERENCES accounts(id),
  max_hlc_seen  BIGINT NOT NULL
);

-- ─── Comms queue ───
comms_queue (
  id            TEXT PRIMARY KEY,
  account_id    TEXT NOT NULL REFERENCES accounts(id),
  channel       TEXT NOT NULL,
  recipient_enc BYTEA NOT NULL,             -- AES-GCM, server KEK
  body_enc      BYTEA NOT NULL,
  subject_enc   BYTEA,
  fire_at       TIMESTAMP NOT NULL,
  status        TEXT DEFAULT 'pending',     -- 'pending'→'scheduled'→'sent'|'failed'|'cancelled'
  provider      TEXT,
  provider_ref  TEXT,
  attempts      INTEGER DEFAULT 0,
  last_error    TEXT,
  created_at    TIMESTAMP NOT NULL,
  sent_at       TIMESTAMP,
  purged_at     TIMESTAMP
);
CREATE INDEX idx_comms_queue_fire ON comms_queue(status, fire_at);
CREATE INDEX idx_comms_queue_account_status ON comms_queue(account_id, status);

-- ─── Telemetry ───
events_engagement (
  user_id      TEXT NOT NULL REFERENCES accounts(id),
  ts           TIMESTAMP NOT NULL,
  event_name   TEXT NOT NULL,
  value_int    INTEGER,
  value_str    TEXT,
  PRIMARY KEY (user_id, ts, event_name)
) PARTITION BY RANGE (ts);

events_business (
  user_id          TEXT NOT NULL REFERENCES accounts(id),
  ts               TIMESTAMP NOT NULL,
  event_name       TEXT NOT NULL,
  client_hash      TEXT NOT NULL,           -- HMAC-SHA256(client_id, per_user_salt)
  booking_seq_no   INTEGER,
  days_since_prev  INTEGER,
  amount_cents     INTEGER,
  currency         TEXT,
  service_type     TEXT,
  status           TEXT,
  notes_chars      INTEGER
) PARTITION BY RANGE (ts);

events_comms (
  user_id              TEXT NOT NULL REFERENCES accounts(id),
  ts_queued            TIMESTAMP NOT NULL,
  fire_at              TIMESTAMP NOT NULL,
  ts_sent              TIMESTAMP,
  client_hash          TEXT NOT NULL,
  channel              TEXT NOT NULL,
  template_id          TEXT NOT NULL,       -- plaintext for system; per-user opaque ID for custom
  template_kind        TEXT NOT NULL,       -- 'system' | 'custom'
  trigger_recipe_hash  TEXT,
  trigger_components   TEXT,                -- JSON enum array
  zodiac_system        TEXT NOT NULL,
  status               TEXT NOT NULL,
  delivery_provider    TEXT,
  linked_booking_seq   INTEGER
) PARTITION BY RANGE (ts_queued);

users_daily_rollup (
  user_id            TEXT NOT NULL REFERENCES accounts(id),
  date               DATE NOT NULL,
  bookings_created   INTEGER, bookings_cancelled INTEGER,
  comms_queued       INTEGER, comms_sent INTEGER, comms_failed INTEGER,
  notes_chars        INTEGER, app_opens INTEGER, minutes_active INTEGER,
  active_clients     INTEGER, new_clients INTEGER,
  templates_used     INTEGER, recipes_used INTEGER,
  PRIMARY KEY (user_id, date)
);
```

### Garbage collection logic (race-safe)

```sql
-- Sync blob GC: only wait for acks from devices active when blob was created
SELECT b.id
FROM sync_blobs b
WHERE NOT EXISTS (
  SELECT 1 FROM server_devices d
  WHERE d.account_id = b.account_id
    AND d.revoked_at IS NULL
    AND d.registered_at <= b.created_at
    AND NOT EXISTS (
      SELECT 1 FROM sync_acks a
      WHERE a.blob_id = b.id AND a.device_id = d.id
    )
);
```

### Subscription enforcement (soft-degrade)
```python
# middleware.py
def check_subscription(account):
    if account.subscription_status in ('trial', 'active', 'whiteglove'):
        return
    if account.subscription_status == 'lapsed':
        if request.path.startswith(('/sync/', '/comms/', '/telemetry/')):
            raise HTTPException(403,
              "Subscription lapsed. Local app still works. Renew to restore sync + comms.")
```

### Cron jobs
| Job | Frequency | Action |
|---|---|---|
| `comms_dispatcher` | Hourly | `fire_at <= now()+35d AND status='pending'` → schedule with provider |
| `comms_purge` | Daily | `status='sent' AND sent_at < now()-7d` → wipe payload bytes |
| `telemetry_rollup` | Nightly | Aggregate raw events → `users_daily_rollup` |
| `sync_gc` | Weekly | GC fully-acked blobs (query above) |
| `pairing_cleanup` | Hourly | Delete expired/used pairing tokens |
| `health_check` | Every 5 min | S3 reachable, Postgres up, queue depth bounded; alert on failure |
| `pg_dump_backup` | Nightly | `pg_dump → S3` with 30-day retention |

### Server API surface (complete)
| Group | Endpoint | Auth | Purpose |
|---|---|---|---|
| **Sync** | `POST /sync/push` | JWT | Upload signed encrypted delta |
| | `GET /sync/pull` | JWT | List blobs since HLC |
| | `GET /sync/blob/{id}` | JWT | Download blob |
| | `POST /sync/ack` | JWT | Mark received |
| | `POST /sync/devices/pair` | JWT | Generate pairing token |
| | `POST /sync/devices/register` | pairing_token | New device joins account |
| | `POST /sync/devices/revoke` | JWT + TOTP | Revoke a device |
| **Comms** | `POST /comms/enqueue` | JWT | Queue encrypted message |
| | `GET /comms/status` | JWT | Status updates |
| | `DELETE /comms/{id}` | JWT | Cancel queued message |
| | `GET /comms/public-key` | JWT | Server's RSA public key (pinned) |
| **Telemetry** | `POST /telemetry/ingest` | JWT | Batch upload events |
| **Account** | `POST /accounts/register` | none | Create account |
| | `POST /accounts/login` | derived_credential + TOTP | Returns JWT + refresh token |
| | `POST /accounts/refresh` | refresh_token | Returns new JWT + rotated refresh token |
| | `POST /accounts/recover` | passphrase + TOTP | Reset auth credential |
| **Admin** | `GET /admin/*` | admin key | Internal dashboard, subscription overrides |

### Rate limiting (`slowapi`)
- `/accounts/login`: 5 attempts per IP per minute, 30 per hour
- `/sync/push`: 60 per device per minute
- `/sync/devices/register`: 3 per IP per hour

### Infra
- `t3.small` (2 vCPU, 2 GB RAM) in `ap-southeast-2`, ~$20/mo
- Postgres 15 on same box (RDS deferred until ~50 users)
- S3 Sydney bucket for blobs (~pennies at this scale)
- TLS via Let's Encrypt + Caddy at `api.sandhi.com.au`
- Backups: nightly `pg_dump` → S3, 30-day retention
- Monitoring: health endpoint + email alert (via Resend, dogfooding)

---

## 7. Auth + envelope encryption

### Auth credential derivation
```
master_password (from operator) → Argon2id KDF
  → MK (master key, in-memory only)
       → HKDF(MK, context="sqlcipher")  → SQLCipher key
       → HKDF(MK, context="auth")        → derived auth credential
            → sent to server (server stores Argon2id of this, not the password)
       → HKDF(MK, context="envelope")    → DEK unwrap key
            → unwraps DEKs from local_keyring
```

### Per-domain DEKs (envelope encryption)
Each data domain gets its own AES-256 key, wrapped by MK and stored in `local_keyring`:
- `DEK_local_db` → SQLCipher key (this one *is* the SQLCipher key, not just wrapped)
- `DEK_sync_blobs` → AES-GCM for sync deltas + snapshots before upload
- `DEK_attachments` → AES-GCM for uploaded files in `uploads/`
- `DEK_comms_payload` → for comms uploaded to server. Server uses RSA-4096 hybrid encryption (random per-message AES key encrypted with server's RSA public key); see Comms section.

### Recovery bundle
At signup, operator gets:
1. A 12-word BIP39 recovery passphrase displayed once. Operator must record it.
2. A small JSON file (`sandhi-recovery-<email>.json`) containing MK encrypted under a passphrase-derived KEK. Operator stores this in their password manager.

Recovery flow: operator provides passphrase + recovery file + TOTP → MK reconstructed → DEKs unwrap → access restored.

### Login flow
```
1. Operator enters master password + TOTP code
2. Local: derive MK + auth_credential + DEK_unwrap_key
3. Unlock SQLCipher with DEK_local_db
4. Unwrap DEKs from local_keyring
5. POST /accounts/login {email, derived_auth_credential, totp_code}
6. Server: Argon2id-verify credential, verify TOTP, return JWT (15 min) + refresh_token (30 days)
7. JWT stored in memory; refresh_token encrypted with DEK_local_db on disk
8. Background threads start (sync, telemetry, comms uploader)
```

### Token refresh
- JWT expires after 15 minutes
- Auth middleware on desktop intercepts 401 → triggers refresh
- **Coalescing lock**: only one `/refresh` call active at a time; other threads await the lock then retry with new JWT (prevents refresh stampede)
- Refresh tokens are one-time-use; server rotates and returns a new one
- If refresh token also expired → prompt re-login

### Idle relock
- No mouse/keyboard input for **2 hours** (configurable, default)
- Clears in-memory MK, DEKs, JWT, refresh token
- UI shows lock screen; tray icon **does NOT** change (no visual signal to passersby that the app is locked)
- Background threads pause until unlock

### Passkey (WebAuthn) — optional
- Operator may register a passkey at any time
- Login becomes: passkey OR (master_password + TOTP)
- Passkey-only operators must still set up the recovery passphrase + recovery file (otherwise MK cannot be reconstructed if passkey lost)

### Device pairing (QR + 6-digit fallback)
1. Existing device: `POST /sync/devices/pair` → server returns `pairing_token` (10-min, one-time)
2. Existing device displays token as QR + 6-digit code
3. New device: `POST /sync/devices/register` with token + new device's Ed25519 public key
4. Server validates token (expiry + unused), creates `server_devices` row, returns `max_hlc_seen`
5. New device initializes HLC = `max(max_hlc_seen + 1, wall_clock)`
6. Operator manually exports archive from existing device, imports on new device

---

## 8. Astro engine

### Module layout
```
astro/
├── engine.py         # planet positions, houses (~120 LoC)
├── transits.py       # transit detection + materialize_schedule (~200 LoC)
├── varga.py          # divisional charts (D1, D9; rest deferred) (~80 LoC)
├── dasha.py          # vimshottari periods (~120 LoC)
└── chart_render.py   # SVG generation (~200 LoC)
```

### Engine API
```python
def get_planet_positions(
    dt_local: datetime,
    timezone: str,            # Olson name
    lat: float, lon: float,
    ayanamsa: str = "lahiri",
    zodiac: str = "sidereal"
) -> dict[str, PlanetPosition]: ...

def get_house_cusps(
    dt_local: datetime,
    timezone: str,
    lat: float, lon: float,
    house_system: str = "placidus",
    ayanamsa: str = "lahiri"
) -> list[float]: ...
```

All datetimes converted to UTC via `zoneinfo.ZoneInfo(timezone)` before passing to `pyswisseph`. The Olson timezone resolves correctly across DST boundaries; storing `(local_dt, olson)` and converting at compute time is the source-of-truth pattern, not pre-converted UTC.

### Materialized schedule (no hourly polling)

Key correction over the old design: transit triggers do NOT poll. Instead, when an operator creates or edits a trigger rule, all matching transit dates are pre-computed for the full horizon (default 12 months, configurable per rule), and concrete `comms_queue` rows are written.

```python
def materialize_schedule(
    clients: list[Client],
    rule: CommsTriggerRule,
    horizon_start: datetime,    # UTC-aware
    horizon_end: datetime
) -> list[QueuedComms]:
    """
    Single rule against multiple clients. Returns concrete comms entries
    ready for insertion into comms_queue.
    """

def extend_horizon_batch(
    clients: list[Client],
    rules: list[CommsTriggerRule],
    new_window_start: datetime,
    new_window_end: datetime
) -> list[QueuedComms]:
    """
    Multiple rules, multiple clients. Computes planet positions ONCE per
    client per day, then evaluates all rules against that position set.
    Avoids redundant pyswisseph calls during horizon extension.
    """
```

### When materialization runs
| Trigger | Behaviour |
|---|---|
| Operator creates a new rule | Materialize for all subscribed clients across the rule's horizon. |
| Operator edits a rule | Bump `generation` counter. Show option "Recalculate pending comms? [Yes] [Skip]". On Yes: delete `WHERE trigger_rule_id=X AND rule_generation < current_generation AND status='pending_upload'`, re-materialize. |
| Operator edits a client's birth data | Show option "This client's birth data changed. Recalculate pending comms? [Yes] [Skip]". |
| Operator deletes a rule | Delete pending (not yet uploaded) comms_queue rows for that rule. |
| Operator subscribes a new client to existing rule | Materialize for that client across the rule's horizon. |
| Operator extends a rule's horizon | Compute only the new window (does not recompute existing). |

### Dedup invariant
Before inserting a materialized row, check:
```sql
SELECT 1 FROM comms_queue
WHERE client_id = :client_id
  AND trigger_rule_id = :rule_id
  AND rule_generation = :gen
  AND fire_at = :fire_at
  AND status IN ('pending_upload', 'uploaded');
```
If row exists, skip (already queued).

### Race-safe rule editing
Every materialization writes the rule's current `generation` into each row. When a rule is edited, generation increments. Cleanup deletes rows with `rule_generation < current`. An in-flight horizon-extension job that completes after a rule edit will write rows with the *old* generation, which will be cleaned up by the next operator-triggered "Recalculate" or by a generational sweep.

### Vargas (divisional charts) — v1 scope
- **D1 (rashi):** computed by default for every client.
- **D9 (navamsa):** opt-in per client or globally in settings.
- D2–D60: deferred to post-v1. UI shows "Coming soon" for these.

D9 calculation:
```python
def navamsa_position(longitude_deg: float) -> tuple[int, float]:
    """
    Standard Parashari D9.
    Returns (sign_0_to_11, position_in_sign_degrees).
    """
    sign_pos = longitude_deg % 30
    navamsa_index = int(sign_pos * 9 / 30)
    base_sign = int(longitude_deg / 30)
    # Movable starts from same sign, fixed from 9th, dual from 5th
    element = base_sign % 3
    starts = [base_sign, (base_sign + 8) % 12, (base_sign + 4) % 12]
    nav_sign = (starts[element] + navamsa_index) % 12
    nav_pos_in_sign = (sign_pos * 9) % 30
    return nav_sign, nav_pos_in_sign
```

### Tropical + sidereal both supported
- `clients.zodiac_system` per client
- `comms_trigger_rules.zodiac_system` per rule (rule was built under this system)
- `comms_queue.zodiac_system` per queued message
- `events_comms.zodiac_system` in telemetry (tracks which system operators use)
- `engine.py` toggles `swe.set_sid_mode()` for sidereal; tropical skips it
- UI shows zodiac badge on rules + queued comms so operator never confuses them

### Chart caching
- `chart_cache` table, key = SHA256(utc_timestamp + lat + lon + ayanamsa + zodiac_system + chart_type)
- Cache hit: ~0ms, return stored JSON + SVG
- Cache miss: compute (50–100ms), store
- Invalidation: only on edits to client's birth data or ayanamsa
- NOT synced — each device builds its own cache

### Queue management UI surface
A dedicated "Queue" page distinct from the Comms page:
- **Rule list (left):** name, trigger summary, zodiac system, subscriber count, next fire date, total pending. Actions: edit / extend horizon / view subscribers / delete. "No upcoming transits for this rule" shown when zero matches.
- **Subscriber view (center, per rule):** clients subscribed; add/remove individually; bulk "Add all clients matching [filter]".
- **Pending messages (right, per rule or global):** chronological list of queued comms with `fire_at`, recipient, template; actions: cancel one / cancel all / edit fire_at.

Comms page itself gains:
- Multi-select with filter-based selection: "Select all matching: [Gemini rising] [Leo sun] [warm]" → checkboxes all matching clients.
- Bulk actions: "Queue comms for selected", "Send one-off to selected".

### Verification stance (per memory: only one JHora transit verified)
- `engine.py` planet positions: cross-check against JHora for 10+ reference charts before shipping. Automated test suite asserts ±0.01° tolerance.
- `transits.py`: each transit type must be verified against JHora before it can be enabled as a comms trigger. Unverified transit types flagged in UI: "Experimental — not yet cross-checked."
- `dasha.py`: verify mahadasha start dates against JHora for 5+ reference charts. Tolerance ±6 hours (must land on correct calendar day).
- `varga.py`: verify D9 positions against JHora for 5+ reference charts.

---

## 9. Comms architecture

### Lifecycle
```
1. Operator creates rule + subscribes clients
   → materialize_schedule writes concrete comms_queue rows locally
     (status='pending_upload')

2. Local comms uploader thread (~10/min rate limit, jittered):
   → Find pending_upload rows
   → Encrypt recipient + body using server's RSA public key (hybrid:
     random AES-GCM data key per message, data key encrypted with RSA)
   → POST /comms/enqueue {channel, recipient_enc, body_enc, fire_at, ...}
   → Server returns comms_id
   → Local: status='uploaded', server_ref=comms_id

3. Server hourly cron (`comms_dispatcher`):
   → Find rows where fire_at <= now()+35d AND status='pending'
   → Decrypt payload (RSA private key in env, planned upgrade to KMS)
   → Schedule with provider (Twilio scheduled-SMS / Resend scheduled-email)
   → status='scheduled', provider_ref stored

4. Provider fires message at fire_at
   → Webhook callback: status='sent' or 'failed'
   → After 7 days: payload bytes purged (purge job), telemetry hash retained

5. Desktop pulls comms status on next sync
   → GET /comms/status
   → Local rows updated, telemetry events_comms emitted

6. Catch-up after offline period (rate-limited + dedup):
   → Compute missed materialization windows
   → Dedup: same (client, template, rule) keeps only most-recent
   → Rate limit: max 10 comms queued per minute during catch-up
   → Operator notified: "Sandhi was offline 3 days. 14 messages queued
     during catch-up — review before sending? [Review] [Send all] [Cancel all]"
```

### Privacy contract for comms (TOS-disclosed)
- Comms-in-flight is the **explicit exception** to "data stays local"
- Recipient + body live on server in plaintext (server-decryptable) only because the server must call Twilio/Resend with real values
- Encrypted at rest (server KEK), TLS in transit
- Payload purged 7 days post-send; only telemetry hash + metadata retained

### Provider failover
| Channel | Primary | Fallback |
|---|---|---|
| SMS | Twilio | SMSGate |
| Email | Resend | (none in v1; manual retry) |

After 3 provider failures with backoff: status='failed', operator notified in comms dashboard.

---

## 10. Telemetry schema

### Two streams, one transport

| Stream | Encryption on server | Contents |
|---|---|---|
| Engagement | TLS in transit, encrypted disk at rest, plaintext at app layer | Operator's app usage |
| Business | Same | De-identified client interactions (HMAC client_hash) |
| Comms (subset of business) | Same | Message lifecycle metadata |

### Anonymization protocol
- `client_hash = HMAC-SHA256(client_id, per_user_salt)` — stable per-client per-user, unlinkable across users, unreversible to client identity
- Per-user salt generated at account creation, stored locally only
- TOS uses **"de-identified"** not "anonymous" (theoretically reidentifiable with parallel data; APP-compliant on those grounds)

### Explicitly NOT collected
- Client name, email, phone, DOB, birth time, birth location, address — none leave the device
- Client-specific astro metadata (sun sign of `client_hash X`) — even low-cardinality, this is a reidentification vector when combined with public birth data

### Funding-deck queries enabled
- Warm-client rate per user
- Avg revenue per client per user
- Time-to-second-booking distribution
- Notes-discipline ↔ retention correlation
- Comms causality: "client received template X, then booked Y days later after Z-year gap"
- Feature-adoption ↔ outcome lift

### Operator transparency
Settings → "Telemetry transparency" page lists every field that goes upstream. Pilot cohort cannot opt out (the deal for $450/yr; 2 years free for first 3 astrologers). Post-pilot, paid tier may allow partial customisation.

### Storage scale
4000-user hard cap × ~50 events/day × 365 = ~73M rows/yr. Plain Postgres with monthly partitions. No TimescaleDB in v1.

---

## 11. Desktop ↔ server integration flows

### Startup sequence
```
1. App launches → pywebview window opens → login screen
2. Operator enters master password + TOTP
3. Local: derive MK, auth_credential, DEK_unwrap_key
4. Unlock SQLCipher
5. Unwrap DEKs from local_keyring
6. POST /accounts/login → JWT + refresh_token
7. Background threads start:
   - Sync (push/pull every 30s)
   - Telemetry shipper (batch every 5 min)
   - Comms uploader (ships pending_upload rows)
   - Idle-timeout watcher (default 2h)
```

### Offline-first behaviour
If step 6 fails (no internet):
- App works fully offline. All local features functional.
- Sync/telemetry/comms threads retry with exponential backoff (30s → 1m → 2m → 5m cap)
- Status bar: "Offline — changes saved locally"
- On reconnect: threads resume; push accumulated deltas, ship buffered telemetry, upload pending comms

### Telemetry flow
```
1. UI route handler emits event:
   telemetry.track("page_view", {"page": "client_profile", "dwell_ms": 12340})
2. Event written to telemetry_outbox (local SQLite, NOT synced)
3. Shipper thread (every 5 min):
   - SELECT * FROM telemetry_outbox WHERE shipped=0 LIMIT 500
   - Batch POST /telemetry/ingest
   - On success: shipped=1
   - On failure: retry next cycle (events idempotent by id)
4. Weekly cleanup: DELETE FROM telemetry_outbox 
   WHERE shipped=1 AND created_at < now()-7d
```

### Comms upload flow
```
1. comms_queue rows inserted with status='pending_upload'
2. Comms uploader thread (rate-limited 10/min, jittered):
   a. Fetch server's RSA public key (cached at login, pinned to known hash)
   b. For each pending row:
      - Generate random AES-256-GCM data key
      - Encrypt (recipient + body) with data key
      - Encrypt data key with server RSA public key
      - POST /comms/enqueue {encrypted_payload, encrypted_data_key, fire_at, ...}
      - Update local: status='uploaded', server_ref=returned_id
3. Server stores hybrid-encrypted blob; decrypts only at dispatch time
```

### Token refresh (coalesced)
- JWT expires after 15 min
- First thread to hit 401 acquires `RefreshLock`, calls `/refresh`
- Other threads await lock, then retry with new JWT
- Refresh token rotated on use (one-time-use)
- If refresh token expired (30 days idle): prompt re-login

### Error recovery matrix
| Failure | Behaviour |
|---|---|
| Network down | Full offline mode. Sync/telemetry/comms resume on reconnect. |
| Server 500 | Retry with backoff. Status bar: "Server error — retrying" |
| JWT expired | Auto-refresh via refresh token. Transparent. |
| Refresh token expired | Prompt re-login. No data loss. |
| Sync conflict | LWW resolves. Loser logged. Operator can restore from conflict log. |
| Comms send failure | Server retries 3× with backoff. After 3 failures: status='failed', operator notified. |
| Scheduler missed window after offline period | Catch-up + dedup + rate-limit + operator review prompt. |
| SQLCipher corruption | Fallback chain: local backup → manual archive → server replay (if sync enabled) → data loss (TOS-disclosed). Periodic local backup runs daily. |

---

## 12. Licensing model (soft-degrade, no hard lock)

Trust-based for now. Manual invoice / bank transfer. Stripe AU adoption deferred until ~50 paying users.

If subscription lapses:
- Local CRM stays fully functional (read + write + chart + notes + manual local export)
- Sync to AU server: disabled
- Comms (SMS / email): disabled (we stop paying providers on their behalf)
- Insights page: disabled (we stop processing their telemetry)

The desktop app the operator owns is *theirs*. We do not brick it on non-payment.

**Pilot cohort:** 2 years free at signup. A pilot user signing up in 2026 doesn't owe anything until 2029.

---

## 13. Testing strategy

```
tests/
├── unit/
│   ├── test_engine.py             # planet positions vs JHora
│   ├── test_transits.py           # transit detection
│   ├── test_dasha.py              # mahadasha dates vs JHora (±6h)
│   ├── test_varga.py              # D1, D9 vs JHora
│   ├── test_hlc.py                # monotonicity, tie-breaking
│   ├── test_envelope.py           # KDF, wrap/unwrap round-trip
│   ├── test_sync_deltas.py        # encoding, LWW merge logic
│   ├── test_conflict_log.py       # loser recording, restore
│   ├── test_comms_render.py       # template substitution
│   └── test_trigger_rules.py      # rule evaluation, dedup, generation_id
├── integration/
│   ├── test_sync_flow.py          # 2 simulated devices, push/pull/conflict
│   ├── test_comms_flow.py         # queue → upload → dispatch → status
│   ├── test_telemetry.py          # emit → buffer → ship → rollup
│   ├── test_auth_flow.py          # register → login → refresh → relock
│   └── test_device_pairing.py     # QR pairing, new device bootstrap
├── astro_verification/
│   ├── reference_charts.json      # 10+ JHora-verified charts
│   ├── reference_dashas.json      # 5+ JHora-verified dasha trees
│   ├── reference_transits.json    # 5+ JHora-verified transit events
│   ├── test_accuracy.py           # automated comparison, ±0.01° / ±6h tolerance
│   └── conftest.py
├── performance/
│   ├── test_sync_throughput.py    # 1000 rows push/pull < 5s
│   ├── test_sync_large_delta.py   # 10MB blob round-trip
│   └── test_materialize_perf.py   # 100 clients × 10 rules × 2yr < 60s
├── security/
│   ├── test_encryption_at_rest.py # raw DB unreadable without key
│   ├── test_blob_signing.py       # tampered blob rejected
│   ├── test_token_refresh.py      # expired JWT → 401, refresh works
│   ├── test_rate_limiting.py      # brute force login blocked
│   ├── test_comms_purge.py        # payload bytes gone post-purge
│   └── test_key_rotation.py       # rotate DEK, old data still readable
├── migration/
│   ├── test_schema_upgrade.py     # each Alembic migration up/down
│   ├── test_alpha_import.py       # current alpha SQLite → new schema
│   └── test_export_reimport.py    # archive export → fresh install → import
├── sync/
│   ├── test_concurrent_edits.py   # 2 devices edit same row offline,
│   │                              # reconnect, verify LWW + loser logged
│   ├── test_tombstone_symmetry.py # delete-vs-edit both directions
│   └── test_device_revocation.py  # revoke, GC proceeds
└── e2e/   (Playwright)
    ├── test_client_crud.py
    ├── test_booking_flow.py
    ├── test_comms_queue.py
    └── conftest.py                # trace-on-failure fixtures
```

### Tooling
- `pytest` + `pytest-asyncio` core
- `httpx` ASGI test client for FastAPI
- `factory_boy` for test data (factories respect FK chains and use real SQLCipher with test keys)
- `pytest-playwright` for e2e (`--tracing retain-on-failure`, traces uploaded as CI artifacts)
- `testcontainers` for ephemeral Postgres in server integration tests
- Astro verification: reference JSON files with known-correct data from JHora

### Critical tests
**`test_concurrent_edits.py` is mandatory.** Simulates two devices editing the same row offline, both push, both pull, asserts: winner applied, loser in conflict_log, data converges on both devices. Must pass in CI on every commit.

---

## 14. Packaging + release

### Build matrix
| Platform | Output | Tooling |
|---|---|---|
| macOS (arm64 + x86_64 universal2) | `Sandhi.app` → `Sandhi-macos.dmg` | PyInstaller + `create-dmg` + codesign + notarize |
| Windows (x86_64) | `Sandhi.exe` → NSIS installer | PyInstaller + NSIS + signtool (OV cert v1, EV post-pilot) |
| Linux (x86_64) | `sandhi.AppImage` | PyInstaller + AppImageTool + GPG sign |

Bundled: ephemeris files (~10MB), htmx + alpine + tailwind output (~80KB), Jinja templates, pyswisseph compiled library, Python runtime + deps. Expected installer size: ~60–80MB.

### PyInstaller hooks (custom directory)
```
packaging/
├── pyinstaller_hooks/
│   ├── hook-swisseph.py        # hidden imports + .se1 data files
│   ├── hook-cryptography.py    # backend binaries
│   └── hook-sqlcipher.py       # native lib bundling
├── specs/
│   ├── sandhi-macos.spec
│   ├── sandhi-windows.spec
│   └── sandhi-linux.spec
└── test_bundle.py              # CI: build → launch → /health → exit
```

### Build pipeline (GitHub Actions)
On tag push (e.g. `v0.1.0`):
1. Run full test suite (unit + integration + astro verification + sync conflict test + e2e Playwright + security)
2. Build PyInstaller bundles in 3 parallel jobs (macOS / Windows / Linux)
3. Test the built bundle (`test_bundle.py`)
4. Sign:
   - macOS: codesign + notarize via Apple Developer cert
   - Windows: signtool with OV cert (v1) → EV cert post-pilot (HSM/Azure Key Vault required for EV in CI)
   - Linux: GPG-sign AppImage
5. Generate tufup deltas from the **exact previous release artifact** (downloaded from S3, never rebuilt)
6. Test delta application against a clean install of the previous version
7. Upload bundles as GitHub Release assets
8. Publish to tufup repo (primary: `update.sandhi.com.au`, fallback mirror: S3 direct)
9. Deploy server (if server code changed): SSH → pull → `alembic upgrade` → restart

### Auto-update flow (tufup, background download)
```
1. App checks tufup repo on startup (background thread)
2. New version available → download delta in background
3. Subtle banner: "Update ready — will apply on next restart"
4. On quit/restart:
   a. Close all DB connections
   b. Apply delta
   c. Launch new version
5. If no internet: skip silently, retry next launch
6. If both update.sandhi.com.au + S3 mirror down: app works fine, no update
```

### Rollback plan
- Keep last 3 versions signed in tufup repo
- If update bricks app: download previous installer from `github.com/<org>/sandhi/releases`
- Document manual recovery at `sandhi.com.au/support/rollback`

### Linux AppImage compatibility
- Bundle `appimaged` for desktop integration
- Provide fallback extraction script for distros without FUSE
- CI tests on Ubuntu 22.04 LTS + Fedora latest

### CI caching
- `venv/` cache keyed on `requirements.txt` hash
- PyInstaller `build/` cache keyed on spec hash
- Signing keys via GitHub Secrets, never cached

### Windows code-signing certificate
| Stage | Cert | Cost | Signing in CI |
|---|---|---|---|
| v1 (pilot) | OV cert | ~$200/yr | Standard signtool, no hardware token |
| Post-pilot | EV cert | ~$400/yr + YubiKey | Self-hosted runner with USB OR cloud HSM (Azure Key Vault) |

OV cert ships with v1 (acceptable: shows "unknown publisher" warning on first install for pilot). EV upgrade when revenue justifies the HSM complexity.

---

## 15. Build sequencing

| Milestone | Contents | Release | Audience |
|---|---|---|---|
| **Walking skeleton** (week 1) | Login → one client → one booking → one comms → one telemetry event end-to-end through every layer | Internal only | Dev team |
| **M1 — Local parity + Insights (basic)** | Clients, bookings, session notes, charts, comms (locally), templates. Insights page exists with basic operator-facing metrics. No server yet. | Internal alpha | Dev + close testers |
| **M2 — AU server + sync + telemetry pipeline + comms-proxy** | Dumb-pipe sync, telemetry ingest, Twilio/Resend/SMSGate proxy. Comms queue moves server-side. | Internal beta | Dev + close testers |
| **M3 — Auth hardening + auto-update** | MFA + passkey + recovery passphrase + envelope key hierarchy + tufup auto-update. **First user-facing release.** | Pilot release | First 3 astrologers |
| **M4 — Insights polish + internal cross-user admin dashboard** | Operator Insights polish + internal admin dashboard for cross-user funding-deck queries | Pilot update via auto-update | Pilot cohort |

**Pilot users see no release before M3 is complete.** This is the privacy-and-security floor — shipping anything without MFA + envelope encryption + recovery would betray the trust model.

---

## 16. Out of scope for v1 (explicit cut list)

- Mobile app (phone / tablet)
- Multi-language / i18n
- Custom report generation / PDF export
- Video call integration
- In-app payment processing
- AI-powered chart interpretation
- Vargas beyond D1 + D9
- Client self-service portal
- Public API
- Marketplace / plugin system
- Server-side snapshot bootstrap (manual file transfer covers v1 needs)
- CRDT merge engine (LWW + HLC + append-only-notes is enough for single-operator CRM; revisit if conflict log fills)
- Email-fallback provider for primary email failure
- Full backups to operator-controlled cloud (manual archive export covers v1 needs)
- Advanced subscription billing (Stripe deferred)

---

## Appendix A — JHora reference data collection guide

For automated astro accuracy tests, gather the following from JHora and commit as `tests/astro_verification/reference_*.json`.

### Reference natal charts (≥10)

For each chart, record:
1. **Inputs:** full identifier (anonymous test name), date `YYYY-MM-DD`, time `HH:MM:SS`, city name, latitude (decimal), longitude (decimal), Olson timezone (e.g. `Australia/Sydney`), ayanamsa (`Lahiri` / `Krishnamurti` / etc.), zodiac system (`sidereal` / `tropical`).
2. **Planet outputs:** longitude (degrees, minutes, seconds) for Sun, Moon, Mars, Mercury, Jupiter, Venus, Saturn, Rahu, Ketu.
3. **Lagna:** longitude (DMS) and sign.
4. **House cusps:** all 12 cusp longitudes (DMS).
5. **Moon details:** nakshatra name + pada (1–4).
6. **D9 (navamsa):** sign (0–11) and longitude in sign for all 9 planets.

### Diversity requirements
- ≥2 charts per continent (varied latitudes including tropical, temperate, polar)
- ≥1 chart near a DST transition boundary (test correct offset selection)
- ≥1 chart near midnight local time (test date-boundary correctness)
- ≥1 chart in the southern hemisphere
- ≥1 tropical-system chart (same birth data as a sidereal one, different system)
- ≥1 chart with one or more retrograde planets

### Reference dasha trees (≥5 charts)
For each chart, record all 9 mahadasha periods with start and end dates (YYYY-MM-DD HH:MM). Tolerance: **±6 hours** (must land on correct calendar day).

### Reference transit events (≥5)
For each event, record: transiting planet, natal target (planet or house cusp), aspect type (conjunction / opposition / trine / etc.), exact UTC datetime of peak aspect, orb at peak, applying or separating.

Must include:
- The previously verified moon-6th-house transit
- ≥1 outer planet transit (Saturn or Jupiter — slow, tests long-duration accuracy)

### File format (JSON)
```json
{
  "charts": [
    {
      "id": "ref_001",
      "input": {
        "datetime_local": "1985-03-12T14:30:00",
        "timezone": "Australia/Sydney",
        "lat": -33.8688, "lon": 151.2093,
        "ayanamsa": "Lahiri",
        "zodiac_system": "sidereal"
      },
      "expected": {
        "planets": {
          "sun":  {"lon_deg": 327, "lon_min": 14, "lon_sec": 22, "sign": "aquarius", "retrograde": false},
          "moon": {"lon_deg": 88,  "lon_min": 5,  "lon_sec": 11, "sign": "gemini", "retrograde": false},
          /* ... */
        },
        "lagna": {"lon_deg": 134, "sign": "leo"},
        "house_cusps_deg": [134.5, 165.2, /* ... */],
        "moon_nakshatra": {"name": "Punarvasu", "pada": 4},
        "navamsa": {
          "sun": {"sign": 7, "lon_in_sign": 12.4},
          /* ... */
        }
      }
    }
  ],
  "dashas": [ /* ... */ ],
  "transits": [ /* ... */ ]
}
```

Test asserts position within **±0.01°** for planet longitudes, exact match for nakshatra and signs, **±6h** for dasha dates, **±5min** for transit peak times.

---

## Appendix B — Design decisions with one-line rationale

| Decision | Rationale |
|---|---|
| Python desktop via pywebview, not Tauri | Reuses verified pyswisseph; Tauri+Python sidecar adds Rust without bundle savings |
| HTMX + Alpine + Jinja, not React | KISS; eliminates Node toolchain entirely |
| SQLite + SQLCipher, not Postgres locally | Single-file, encrypted, embeddable, well-trodden |
| HLC + LWW + append-only-notes, not CRDT | Sufficient for single-operator CRM; CRDT is post-v1 escape hatch |
| Dumb-pipe E2EE sync, not platform sync (iCloud/Dropbox) | SQLite conflict-copy hazard; we control the substrate |
| Materialized schedule, not hourly polling | Inspectable queue; zero background CPU; deterministic |
| Server in AU only | APP compliance + privacy positioning |
| Soft-degrade licensing, not hard lock | Operators bought their data; we don't brick the app on non-payment |
| OV cert v1, EV post-pilot | EV requires HSM in CI — defer until revenue justifies |
| Manual file bootstrap for new devices | No server-side snapshots in v1; KISS |
| Win 7/8 dropped | Modern webview unavailable; EOL Jan 2020 |
| Drop the active-device lock | DRM-shaped, hostile to operators; LWW + conflict log is the right answer |
