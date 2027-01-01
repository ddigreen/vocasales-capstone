"""PostgreSQL access: connections with dictionary rows and ordered SQL migrations."""

from __future__ import annotations

from pathlib import Path

import psycopg
from psycopg.rows import dict_row

MIGRATIONS = Path(__file__).resolve().parents[1] / "db" / "migrations"
_MIGRATION_LOCK = 724_001  # advisory lock: two processes never migrate at the same time


def connect(database_url: str, **kwargs) -> psycopg.Connection:
    return psycopg.connect(database_url, row_factory=dict_row, **kwargs)


def migrate(database_url: str) -> list[str]:
    """Apply every migration that is not recorded yet. Returns the names applied now."""
    applied_now: list[str] = []
    with connect(database_url) as conn:
        conn.execute("SELECT pg_advisory_xact_lock(%s)", (_MIGRATION_LOCK,))
        conn.execute("CREATE TABLE IF NOT EXISTS schema_migrations "
                     "(name text PRIMARY KEY, applied_at timestamptz NOT NULL DEFAULT now())")
        done = {r["name"] for r in conn.execute("SELECT name FROM schema_migrations")}
        for path in sorted(MIGRATIONS.glob("*.sql")):
            if path.name not in done:
                conn.execute(path.read_text(encoding="utf-8"))
                conn.execute("INSERT INTO schema_migrations (name) VALUES (%s)", (path.name,))
                applied_now.append(path.name)
    return applied_now
