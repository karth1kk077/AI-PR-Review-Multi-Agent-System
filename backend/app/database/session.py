import os
import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path

from backend.migrations.schema import SCHEMA


class DatabaseUnavailable(Exception):
    pass


class PostgresConnection:
    def __init__(self, connection):
        self.connection = connection

    def execute(self, query: str, parameters=()):
        cursor = self.connection.cursor()
        cursor.execute(query.replace("?", "%s"), parameters)
        return cursor


@contextmanager
def database():
    dsn = os.getenv("REVIEW_DATABASE_URL")
    if dsn:
        try:
            import psycopg2
            from psycopg2.extras import RealDictCursor
        except ImportError:
            raise DatabaseUnavailable("PostgreSQL adapter is unavailable") from None
        try:
            with closing(psycopg2.connect(dsn, connect_timeout=3, cursor_factory=RealDictCursor)) as connection, connection:
                yield PostgresConnection(connection)
        except psycopg2.Error:
            raise DatabaseUnavailable("PostgreSQL transaction failed") from None
        return
    path = Path(os.environ.get("REVIEW_DB_PATH", ".local/reviews.sqlite3"))
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with closing(sqlite3.connect(path, timeout=1)) as connection, connection:
            connection.row_factory = sqlite3.Row
            connection.execute("PRAGMA foreign_keys = ON")
            # Reserve the SQLite write lock before reading delivery or lease state.
            connection.execute("BEGIN IMMEDIATE")
            for statement in SCHEMA:
                connection.execute(statement)
            yield connection
    except (OSError, sqlite3.Error):
        raise DatabaseUnavailable("SQLite transaction failed") from None
