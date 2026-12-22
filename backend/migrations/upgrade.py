import os

from backend.app.config import pgvector_enabled
from backend.app.database.session import DatabaseUnavailable, PostgresConnection, database
from backend.migrations.schema import SCHEMA


def migrate_vector_schema(connection):
    if connection.execute("SELECT 1 FROM review_schema_migrations WHERE version = 5").fetchone():
        return
    connection.execute("CREATE EXTENSION IF NOT EXISTS vector WITH SCHEMA public")
    connection.execute("""CREATE TABLE IF NOT EXISTS review_vector_chunks (
        installation_id BIGINT NOT NULL,
        repository_id BIGINT NOT NULL,
        revision TEXT NOT NULL,
        model TEXT NOT NULL,
        path TEXT NOT NULL,
        start_line INTEGER NOT NULL,
        end_line INTEGER NOT NULL,
        symbol TEXT NOT NULL,
        embedding public.vector(256) NOT NULL,
        PRIMARY KEY (installation_id, repository_id, revision, model, path, start_line, end_line, symbol)
    )""")
    connection.execute("INSERT INTO review_schema_migrations (version) VALUES (5)")


def migrate():
    if pgvector_enabled() and not os.getenv("REVIEW_DATABASE_URL"):
        raise DatabaseUnavailable("pgvector requires PostgreSQL")
    with database() as connection:
        if isinstance(connection, PostgresConnection):
            connection.execute("SELECT pg_advisory_xact_lock(802374193)")
            connection.execute("CREATE TABLE IF NOT EXISTS review_schema_migrations (version INTEGER PRIMARY KEY)")
            for version, statements in enumerate((SCHEMA[:3], SCHEMA[3:4], SCHEMA[4:5], SCHEMA[5:6]), start=1):
                if connection.execute("SELECT 1 FROM review_schema_migrations WHERE version = ?", (version,)).fetchone():
                    continue
                for statement in statements:
                    connection.execute(
                        statement.replace(" INTEGER", " BIGINT").replace(" REAL", " DOUBLE PRECISION")
                        .replace("created_at TEXT", "created_at TIMESTAMPTZ").replace("updated_at TEXT", "updated_at TIMESTAMPTZ")
                    )
                connection.execute("INSERT INTO review_schema_migrations (version) VALUES (?)", (version,))
            if pgvector_enabled():
                migrate_vector_schema(connection)
        # Older databases may already have work accepted before the dispatcher existed.
        connection.execute(
            """INSERT INTO review_dispatches (run_id)
               SELECT id FROM review_runs WHERE status IN ('queued', 'running') ON CONFLICT (run_id) DO NOTHING"""
        )
