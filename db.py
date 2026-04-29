"""
Direct PostgreSQL client using the Supabase session-mode pooler.
Bypasses RLS entirely — same approach as the admin service.
"""
import asyncio
import logging
import os

import psycopg2
import psycopg2.extras

log = logging.getLogger(__name__)

_DB = {
    "host":     os.environ.get("SUPERBASE_POOL_HOST", "").strip(),
    "port":     int(os.environ.get("SUPERBASE_POOL_PORT", "5432").strip()),
    "dbname":   os.environ.get("SUPERBASE_POOL_DATABASE", "postgres").strip(),
    "user":     os.environ.get("SUPERBASE_POOL_USER", "").strip(),
    "password": os.environ.get("SUPERBASE_DB_PASSWORD", "").strip(),
    "sslmode":  "require",
}
_AVAILABLE = bool(_DB["host"] and _DB["user"])


def _connect():
    return psycopg2.connect(**_DB)


async def query(sql: str, params: list | None = None) -> list[dict]:
    """Execute a read SQL statement and return rows as dicts. Raises on DB error."""
    if not _AVAILABLE:
        raise RuntimeError("Database not configured")

    def _run():
        with _connect() as conn:
            with conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(sql, params or None)
                return [dict(r) for r in cur.fetchall()]

    return await asyncio.get_event_loop().run_in_executor(None, _run)


async def execute(sql: str, params: list | None = None) -> None:
    """Execute a single write statement."""
    if not _AVAILABLE:
        return

    def _run():
        with _connect() as conn:
            with conn.cursor() as cur:
                cur.execute(sql, params or None)
                conn.commit()

    try:
        await asyncio.get_event_loop().run_in_executor(None, _run)
    except Exception as exc:
        log.warning("db.execute failed: %s", exc)


async def execute_many(statements: list[tuple]) -> None:
    """Execute multiple write statements in a single transaction."""
    if not _AVAILABLE:
        return

    def _run():
        with _connect() as conn:
            with conn.cursor() as cur:
                for sql, params in statements:
                    cur.execute(sql, params or None)
                conn.commit()

    try:
        await asyncio.get_event_loop().run_in_executor(None, _run)
    except Exception as exc:
        log.warning("db.execute_many failed: %s", exc)
        raise
