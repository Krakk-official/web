CREATE TABLE IF NOT EXISTS mabar_posts (
 id INTEGER PRIMARY KEY AUTOINCREMENT,
 squad_id TEXT NOT NULL UNIQUE,
 game TEXT NOT NULL,
 nickname TEXT NOT NULL,
 player_id TEXT,
 rank TEXT,
 role TEXT,
 mode TEXT,
 play_at TEXT NOT NULL,
 note TEXT,
 created_at TEXT NOT NULL,
 expires_at TEXT NOT NULL,
 ip_hash TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_mabar_expiry ON mabar_posts(expires_at);
CREATE INDEX IF NOT EXISTS idx_mabar_ip_created ON mabar_posts(ip_hash,created_at);
