SCHEMA = (
    """CREATE TABLE IF NOT EXISTS review_runs (
        id TEXT PRIMARY KEY,
        installation_id INTEGER NOT NULL,
        repository_id INTEGER NOT NULL,
        repository TEXT NOT NULL,
        number INTEGER NOT NULL,
        base_sha TEXT NOT NULL,
        head_sha TEXT NOT NULL,
        status TEXT NOT NULL DEFAULT 'queued',
        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        attempt INTEGER NOT NULL DEFAULT 0,
        lease_until REAL,
        detail TEXT,
        UNIQUE (installation_id, repository_id, number, base_sha, head_sha)
    )""",
    """CREATE TABLE IF NOT EXISTS webhook_deliveries (
        id TEXT PRIMARY KEY,
        digest TEXT NOT NULL,
        run_id TEXT NOT NULL REFERENCES review_runs (id)
    )""",
    """CREATE TABLE IF NOT EXISTS review_publications (
        run_id TEXT PRIMARY KEY REFERENCES review_runs (id),
        preview TEXT NOT NULL,
        github_review_id INTEGER
    )""",
    """CREATE TABLE IF NOT EXISTS review_feedback (
        run_id TEXT NOT NULL REFERENCES review_runs (id),
        user_id INTEGER NOT NULL,
        disposition TEXT NOT NULL,
        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
        PRIMARY KEY (run_id, user_id)
    )""",
    """CREATE TABLE IF NOT EXISTS review_agent_runs (
        run_id TEXT NOT NULL REFERENCES review_runs (id),
        attempt INTEGER NOT NULL,
        agent TEXT NOT NULL,
        status TEXT NOT NULL,
        duration_ms INTEGER,
        PRIMARY KEY (run_id, attempt, agent)
    )""",
    """CREATE TABLE IF NOT EXISTS review_dispatches (
        run_id TEXT PRIMARY KEY REFERENCES review_runs (id) ON DELETE CASCADE,
        next_dispatch_at REAL NOT NULL DEFAULT 0
    )""",
)
