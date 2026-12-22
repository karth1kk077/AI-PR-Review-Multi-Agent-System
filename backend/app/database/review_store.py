import argparse
import time

from backend.app.database.session import DatabaseUnavailable, database
from backend.migrations.upgrade import migrate


def publication(run_id: str):
    with database() as connection:
        return connection.execute("SELECT * FROM review_publications WHERE run_id = ?", (run_id,)).fetchone()


def reserve_publication(run, preview: str) -> bool:
    with database() as connection:
        return connection.execute(
            """INSERT INTO review_publications (run_id, preview)
               SELECT id, ? FROM review_runs WHERE id = ? AND status = 'running' AND attempt = ? AND lease_until > ?
               ON CONFLICT (run_id) DO NOTHING""",
            (preview, run["id"], run["attempt"], time.time()),
        ).rowcount == 1


def record_publication(run_id: str, review_id: int):
    with database() as connection:
        connection.execute(
            "UPDATE review_publications SET github_review_id = ? WHERE run_id = ? AND github_review_id IS NULL",
            (review_id, run_id),
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Apply review database migrations")
    parser.add_argument("command", choices=["migrate"])
    parser.parse_args()
    try:
        migrate()
    except DatabaseUnavailable as error:
        parser.exit(1, f"{error}\n")
