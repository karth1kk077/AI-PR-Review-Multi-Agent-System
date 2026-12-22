import time
from uuid import uuid4

from backend.app.config import MAX_ATTEMPTS
from backend.app.database.session import PostgresConnection, database


class DeliveryConflict(Exception):
    pass


def enqueue(delivery: str, digest: str, identity: tuple):
    """Record a delivery and its revision-specific review in one transaction."""
    with database() as connection:
        seen = connection.execute(
            "SELECT digest, run_id FROM webhook_deliveries WHERE id = ?", (delivery,)
        ).fetchone()
        if seen:
            if seen["digest"] != digest:
                raise DeliveryConflict
            return "duplicate", seen["run_id"]

        created = connection.execute(
            """INSERT INTO review_runs (id, installation_id, repository_id, repository, number, base_sha, head_sha)
               VALUES (?, ?, ?, ?, ?, ?, ?)
               ON CONFLICT (installation_id, repository_id, number, base_sha, head_sha) DO NOTHING
               RETURNING id""",
            (uuid4().hex, *identity),
        ).fetchone()
        run = created or connection.execute(
            """SELECT id FROM review_runs WHERE installation_id = ? AND repository_id = ?
               AND number = ? AND base_sha = ? AND head_sha = ?""",
            (*identity[:2], *identity[3:]),
        ).fetchone()
        delivery_insert = connection.execute(
            """INSERT INTO webhook_deliveries (id, digest, run_id) VALUES (?, ?, ?)
               ON CONFLICT (id) DO NOTHING RETURNING id""",
            (delivery, digest, run["id"]),
        ).fetchone()
        if delivery_insert is None:
            # A concurrent PostgreSQL transaction may have won the delivery ID after the initial lookup.
            replay = connection.execute(
                "SELECT digest, run_id FROM webhook_deliveries WHERE id = ?", (delivery,)
            ).fetchone()
            if replay["digest"] != digest or replay["run_id"] != run["id"]:
                raise DeliveryConflict
            return "duplicate", replay["run_id"]
        connection.execute("INSERT INTO review_dispatches (run_id) VALUES (?) ON CONFLICT (run_id) DO NOTHING", (run["id"],))
        return ("queued" if created else "duplicate"), run["id"]


def _expire_exhausted(connection, now: float):
    # If a worker died around a GitHub POST, retain the publication evidence and its uncertainty.
    connection.execute(
        """UPDATE review_runs SET lease_until = NULL,
               status = CASE WHEN EXISTS (SELECT 1 FROM review_publications p WHERE p.run_id = review_runs.id)
                        THEN CASE WHEN EXISTS (SELECT 1 FROM review_publications p WHERE p.run_id = review_runs.id
                                               AND p.github_review_id IS NOT NULL)
                                  THEN 'published' ELSE 'publication_unknown' END
                        ELSE 'failed' END,
               detail = COALESCE((SELECT preview FROM review_publications p WHERE p.run_id = review_runs.id),
                                 'Worker retries exhausted')
           WHERE status = 'running' AND lease_until <= ? AND attempt >= ?""",
        (now, MAX_ATTEMPTS),
    )


def reserve_dispatch(*, now=None, reservation_seconds=30):
    """Reserve a due outbox item before sending a run ID to the broker."""
    now = time.time() if now is None else now
    with database() as connection:
        _expire_exhausted(connection, now)
        row_lock = "FOR UPDATE OF dispatch SKIP LOCKED" if isinstance(connection, PostgresConnection) else ""
        return connection.execute(
            f"""UPDATE review_dispatches SET next_dispatch_at = ? WHERE run_id = (
                   SELECT dispatch.run_id FROM review_dispatches dispatch JOIN review_runs run ON run.id = dispatch.run_id
                   WHERE dispatch.next_dispatch_at <= ? AND run.status IN ('queued', 'running') AND run.attempt < ?
                   AND (run.lease_until IS NULL OR run.lease_until <= ?)
                   ORDER BY dispatch.next_dispatch_at, run.created_at, run.id LIMIT 1 {row_lock}
               ) RETURNING run_id""",
            (now + reservation_seconds, now, MAX_ATTEMPTS, now),
        ).fetchone()


def claim(*, now=None, lease_seconds=300, run_id=None):
    """Claim queued work, or recover a job abandoned by a worker with an expired lease."""
    now = time.time() if now is None else now
    with database() as connection:
        _expire_exhausted(connection, now)
        row_lock = "FOR UPDATE SKIP LOCKED" if isinstance(connection, PostgresConnection) else ""
        identity_filter = "AND id = ?" if run_id is not None else ""
        return connection.execute(
            f"""UPDATE review_runs SET status = 'running', attempt = attempt + 1, lease_until = ?
               WHERE id = (
                   SELECT id FROM review_runs WHERE status IN ('queued', 'running') AND attempt < ?
                   AND (lease_until IS NULL OR lease_until <= ?) {identity_filter} ORDER BY created_at, id LIMIT 1 {row_lock}
               ) RETURNING *""",
            (now + lease_seconds, MAX_ATTEMPTS, now, *((run_id,) if run_id is not None else ())),
        ).fetchone()


def finish(run, status: str, detail: str | None, *, now=None):
    # The attempt number fences out a worker whose lease expired and was claimed again.
    now = time.time() if now is None else now
    available_at = now + 2 ** run["attempt"] if status == "queued" else None
    with database() as connection:
        stored = connection.execute(
            """UPDATE review_runs SET status = ?, detail = ?, lease_until = ?
               WHERE id = ? AND status = 'running' AND attempt = ? AND lease_until > ?""",
            (status, detail, available_at, run["id"], run["attempt"], now),
        ).rowcount == 1
        if stored and available_at is not None:
            connection.execute("UPDATE review_dispatches SET next_dispatch_at = ? WHERE run_id = ?", (available_at, run["id"]))
        return stored
