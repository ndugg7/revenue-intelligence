"""Database engine, session management, and read-only SQL execution guard."""

from __future__ import annotations

import re
import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Generator

from sqlalchemy import create_engine, event, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import settings


class Base(DeclarativeBase):
    pass


def _create_engine(url: str):
    eng = create_engine(
        url,
        connect_args={"check_same_thread": False},
        future=True,
    )

    @event.listens_for(eng, "connect")
    def _set_sqlite_pragma(dbapi_connection, _connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.execute("PRAGMA journal_mode=WAL")
        cursor.close()

    return eng


engine = _create_engine(settings.sqlite_url)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine, future=True)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@contextmanager
def session_scope() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
        db.commit()
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


FORBIDDEN_SQL_PATTERN = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|PRAGMA|VACUUM|REINDEX|EXEC|EXECUTE)\b",
    re.IGNORECASE,
)


def execute_readonly_sql(
    sql: str,
    params: dict[str, Any] | None = None,
    max_rows: int = 100,
    db_path: str | None = None,
) -> list[dict[str, Any]]:
    """Execute a strictly read-only, parameterized SELECT query using SQLite query_only mode."""
    cleaned = sql.strip().rstrip(";")
    if not cleaned.lower().startswith(("select", "with")):
        raise ValueError("Only read-only SELECT or WITH queries are permitted.")
    if ";" in cleaned:
        raise ValueError("Multiple SQL statements are not permitted.")
    if FORBIDDEN_SQL_PATTERN.search(cleaned):
        raise ValueError("Mutating or administrative SQL keywords are prohibited in analytical queries.")

    target_path = db_path or settings.database_path
    p = Path(target_path)
    if not p.is_absolute():
        p = (Path(__file__).resolve().parent.parent / p).resolve()

    conn = sqlite3.connect(f"file:{p.as_posix()}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA query_only = ON")
        cur = conn.execute(cleaned, params or {})
        rows = cur.fetchmany(max_rows)
        return [dict(r) for r in rows]
    finally:
        conn.close()
