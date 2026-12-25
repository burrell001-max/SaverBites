-- SaverBites email alerts. No table is reachable from the public internet:
-- only the Worker's D1 binding can run these queries.
PRAGMA foreign_keys = ON;

CREATE TABLE subscribers (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  email TEXT NOT NULL UNIQUE,
  language TEXT NOT NULL DEFAULT 'en',
  status TEXT NOT NULL CHECK (status IN ('pending', 'confirmed', 'unsubscribed')),
  confirm_token_hash TEXT UNIQUE,
  confirm_expires_at INTEGER,
  consent_at INTEGER NOT NULL,
  consent_version TEXT NOT NULL,
  consent_source TEXT NOT NULL,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  confirmed_at INTEGER,
  unsubscribed_at INTEGER,
  suppressed_at INTEGER,
  suppression_reason TEXT CHECK (
    suppression_reason IS NULL OR suppression_reason IN ('bounce', 'complaint', 'manual')
  ),
  CHECK (suppressed_at IS NULL OR suppression_reason IS NOT NULL)
);

CREATE INDEX idx_subscribers_status ON subscribers (status, suppressed_at);

-- Short-lived abuse counters. Bucket keys are keyed hashes, never raw IPs or emails.
CREATE TABLE rate_events (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  bucket_key TEXT NOT NULL,
  created_at INTEGER NOT NULL
);

CREATE INDEX idx_rate_events_bucket ON rate_events (bucket_key, created_at);

CREATE TABLE announcements (
  campaign_key TEXT PRIMARY KEY,
  slugs_json TEXT NOT NULL,
  payload_json TEXT NOT NULL,
  created_at INTEGER NOT NULL
);

CREATE TABLE announcement_sends (
  campaign_key TEXT NOT NULL REFERENCES announcements (campaign_key) ON DELETE CASCADE,
  subscriber_id INTEGER NOT NULL REFERENCES subscribers (id) ON DELETE CASCADE,
  status TEXT NOT NULL CHECK (status IN ('sending', 'sent', 'retry', 'failed')),
  resend_message_id TEXT,
  error_code TEXT,
  created_at INTEGER NOT NULL,
  updated_at INTEGER NOT NULL,
  sent_at INTEGER,
  PRIMARY KEY (campaign_key, subscriber_id)
);

CREATE INDEX idx_announcement_sends_status ON announcement_sends (campaign_key, status);

-- Resend message IDs are stored only so a signed bounce or complaint event
-- can find the subscriber without keeping or logging the address.
CREATE TABLE messages (
  id TEXT PRIMARY KEY,
  subscriber_id INTEGER NOT NULL REFERENCES subscribers (id) ON DELETE CASCADE,
  kind TEXT NOT NULL CHECK (kind IN ('confirmation', 'announcement')),
  campaign_key TEXT,
  created_at INTEGER NOT NULL
);

CREATE INDEX idx_messages_subscriber ON messages (subscriber_id);

-- Each notification gets a fresh unsubscribe token. Only its hash is stored;
-- the raw token exists only in the email that was sent.
CREATE TABLE unsubscribe_tokens (
  token_hash TEXT PRIMARY KEY,
  subscriber_id INTEGER NOT NULL REFERENCES subscribers (id) ON DELETE CASCADE,
  created_at INTEGER NOT NULL
);

CREATE INDEX idx_unsubscribe_tokens_subscriber ON unsubscribe_tokens (subscriber_id);
