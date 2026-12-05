PRAGMA foreign_keys = ON;

-- The user's confirmed profile. Single-user app, so only row id = 1 is allowed.
CREATE TABLE IF NOT EXISTS profile (
    id            INTEGER PRIMARY KEY CHECK (id = 1),
    name          TEXT NOT NULL,
    email         TEXT,
    city          TEXT,
    education     TEXT NOT NULL DEFAULT '[]',   -- JSON list
    experience    TEXT NOT NULL DEFAULT '[]',   -- JSON list
    skills        TEXT NOT NULL DEFAULT '[]',   -- JSON list
    interests     TEXT NOT NULL DEFAULT '[]',   -- JSON list
    target_roles  TEXT NOT NULL DEFAULT '[]',   -- JSON list
    created_at    TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

-- A startup in the hand-built database.
CREATE TABLE IF NOT EXISTS company (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    name          TEXT NOT NULL UNIQUE,
    description   TEXT,
    sector        TEXT,
    stage         TEXT,
    city          TEXT,
    website       TEXT,
    domain        TEXT,
    founded_year  INTEGER,
    source        TEXT,          -- where the facts came from
    why_included  TEXT           -- why you'd want to work here
);

-- A founder or key person at a company.
CREATE TABLE IF NOT EXISTS person (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    company_id      INTEGER NOT NULL REFERENCES company(id) ON DELETE CASCADE,
    name            TEXT NOT NULL,
    role            TEXT,
    education       TEXT NOT NULL DEFAULT '[]',   -- JSON list
    past_companies  TEXT NOT NULL DEFAULT '[]',   -- JSON list
    skills          TEXT NOT NULL DEFAULT '[]',   -- JSON list
    linkedin_url    TEXT,
    email           TEXT,
    email_status    TEXT NOT NULL DEFAULT 'unchecked'
                    CHECK (email_status IN ('unchecked', 'checked')),
    source          TEXT
);

-- Stored ranking of each person against the profile.
CREATE TABLE IF NOT EXISTS match (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id      INTEGER NOT NULL REFERENCES profile(id) ON DELETE CASCADE,
    person_id       INTEGER NOT NULL REFERENCES person(id) ON DELETE CASCADE,
    score           REAL NOT NULL,
    reasons         TEXT NOT NULL DEFAULT '[]',   -- JSON list of {type, text}
    reason_summary  TEXT,
    created_at      TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (profile_id, person_id)
);

-- Every draft and sent email. Doubles as the outbox and the tracker.
CREATE TABLE IF NOT EXISTS email (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    profile_id  INTEGER NOT NULL REFERENCES profile(id) ON DELETE CASCADE,
    person_id   INTEGER NOT NULL REFERENCES person(id) ON DELETE CASCADE,
    to_email    TEXT,
    subject     TEXT NOT NULL,
    body        TEXT NOT NULL,
    facts_used  TEXT NOT NULL DEFAULT '[]',       -- JSON list of {type, text}
    status      TEXT NOT NULL DEFAULT 'draft'
                CHECK (status IN ('draft', 'sent', 'replied', 'no_response', 'meeting_booked')),
    notes       TEXT NOT NULL DEFAULT '',
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    sent_at     TEXT,
    updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_person_company ON person(company_id);
CREATE INDEX IF NOT EXISTS idx_match_score    ON match(profile_id, score DESC);
CREATE INDEX IF NOT EXISTS idx_email_status   ON email(status);