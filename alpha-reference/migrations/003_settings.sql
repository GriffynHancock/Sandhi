-- Settings table: key/value store for runtime configuration.
-- Replaces .env for settings that need to be editable from the web UI.
-- Stored in the SQLite DB (volume-mounted), so persists across container restarts
-- and is editable remotely without SSH access.

CREATE TABLE IF NOT EXISTS settings (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT (datetime('now'))
);
