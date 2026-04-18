-- Communication Logs Migration
-- Created: 2026-04-03
-- Purpose: Track all email/SMS send attempts for auditing and debugging

CREATE TABLE IF NOT EXISTS communication_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,

    -- Link to queued message
    message_id INTEGER NOT NULL,

    -- Communication details
    channel TEXT NOT NULL CHECK(channel IN ('email', 'sms')),
    recipient TEXT NOT NULL,
    status TEXT NOT NULL CHECK(status IN ('sent', 'failed', 'dry_run', 'queued')),

    -- Provider information
    provider_id TEXT,  -- ID from provider (e.g., Resend message ID, Twilio SID)
    error TEXT,        -- Error message if failed

    -- Additional metadata
    metadata TEXT,     -- JSON with provider-specific details

    -- Timestamps
    created_at TEXT NOT NULL,

    FOREIGN KEY(message_id) REFERENCES message_queue(id) ON DELETE CASCADE
);

-- Indexes for efficient querying
CREATE INDEX IF NOT EXISTS idx_comm_logs_message_id ON communication_logs(message_id);
CREATE INDEX IF NOT EXISTS idx_comm_logs_channel ON communication_logs(channel);
CREATE INDEX IF NOT EXISTS idx_comm_logs_status ON communication_logs(status);
CREATE INDEX IF NOT EXISTS idx_comm_logs_created_at ON communication_logs(created_at);
CREATE INDEX IF NOT EXISTS idx_comm_logs_recipient ON communication_logs(recipient);
