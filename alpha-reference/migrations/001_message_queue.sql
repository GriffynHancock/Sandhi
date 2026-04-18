-- Sandhi Message Queue System Migration
-- Created: 2026-02-10
-- Purpose: Persistent message queue for astrological event-based communications

-- Message Queue Table
CREATE TABLE IF NOT EXISTS message_queue (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  
  -- Relationships
  client_id INTEGER NOT NULL,
  user_id TEXT,
  
  -- Status and Workflow
  status TEXT NOT NULL DEFAULT 'queued',
  priority INTEGER DEFAULT 10,
  
  -- Scheduling
  scheduled_for TEXT,
  timezone TEXT,
  
  -- Astrological Event Metadata
  planet TEXT,
  operator TEXT,
  target_type TEXT,
  target_value TEXT,
  house_offset INTEGER,
  
  -- Offset Configuration (T- X days/months/years)
  t_offset_value INTEGER,
  t_offset_unit TEXT,
  event_date TEXT,
  
  -- Message Content
  subject TEXT,
  body TEXT,
  template_id TEXT,
  
  -- Tracking and Audit
  metadata TEXT,
  jhora_timestamp TEXT,
  
  -- Timestamps
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL,
  sent_at TEXT,
  
  FOREIGN KEY(client_id) REFERENCES clients(id) ON DELETE CASCADE
);

-- Indexes for efficient querying
CREATE INDEX IF NOT EXISTS idx_mq_client_id ON message_queue(client_id);
CREATE INDEX IF NOT EXISTS idx_mq_status ON message_queue(status);
CREATE INDEX IF NOT EXISTS idx_mq_scheduled_for ON message_queue(scheduled_for);
CREATE INDEX IF NOT EXISTS idx_mq_created_at ON message_queue(created_at);
CREATE INDEX IF NOT EXISTS idx_mq_status_scheduled ON message_queue(status, scheduled_for);

-- Email Templates Table (for extensibility)
CREATE TABLE IF NOT EXISTS email_templates (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  template_id TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  subject TEXT NOT NULL,
  body TEXT NOT NULL,
  created_at TEXT NOT NULL
);

-- Seed default templates
INSERT OR IGNORE INTO email_templates (template_id, name, subject, body, created_at)
VALUES 
  ('good-omen-1', 'Good Omen', 'Auspicious Transit Ahead', 'The stars align in your favor! A period of auspicious growth and positive energy begins as {event}. Stay open to new opportunities.', datetime('now')),
  ('bad-omen-1', 'Bad Omen', 'Caution Advised', 'Caution is advised. As {event}, the planetary configuration suggests temporary obstacles. Remain patient and avoid major risks.', datetime('now')),
  ('marriage-1', 'Marriage', 'Union and Partnership', 'A significant union is highlighted. The transit of {event} brings themes of partnership and deep commitment to the forefront. Harmony prevails.', datetime('now')),
  ('business-1', 'Business', 'Strategic Opportunity', 'Strategic moves are favored! {event} signals a potent time for commercial ventures, negotiations, and establishing long-term stability.', datetime('now')),
  ('saturn-return-1', 'Saturn Return', 'Saturn Return Phase', 'Your Saturn Return is approaching. This transformative cycle invites deep reflection and renewal. {event}.', datetime('now')),
  ('transformation-1', 'Transformation', 'Transformation Cycle', 'A powerful transformative phase is upon you. {event} marks significant inner and outer change.', datetime('now')),
  ('blocked-energy-1', 'Blocked Energy', 'Energy Shift', 'A temporary shift in energy. The configuration of {event} suggests a pause for reflection rather than action.', datetime('now')),
  ('sade-sati-1', 'Sade Sati', 'Saturn''s Passage', 'Sade Sati is in effect. As {event}, remain grounded and trust the long-term unfolding of your path.', datetime('now'));

-- Routines Table (for saved event configurations)
CREATE TABLE IF NOT EXISTS comms_routines (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  routine_id TEXT UNIQUE NOT NULL,
  name TEXT NOT NULL,
  description TEXT,
  events TEXT NOT NULL,  -- JSON array of event configurations
  created_at TEXT NOT NULL,
  updated_at TEXT NOT NULL
);

-- Index for routine lookups
CREATE INDEX IF NOT EXISTS idx_routines_routine_id ON comms_routines(routine_id);
