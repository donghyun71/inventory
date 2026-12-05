"""SQLite 저장소: 추적 키워드, 순위 기록, 관심 키워드."""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager

from . import config

SCHEMA = """
CREATE TABLE IF NOT EXISTS tracked (keyword TEXT PRIMARY KEY, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
CREATE TABLE IF NOT EXISTS ranks (
    date TEXT NOT NULL, keyword TEXT NOT NULL, rank INTEGER, link TEXT, title TEXT,
    PRIMARY KEY (date, keyword)
);
CREATE TABLE IF NOT EXISTS watch (keyword TEXT PRIMARY KEY, created_at TEXT DEFAULT CURRENT_TIMESTAMP);
"""


@contextmanager
def connect(path=None):
    db_path = path or config.DB_PATH
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def _list(table: str) -> list[str]:
    with connect() as c:
        return [r["keyword"] for r in c.execute(f"SELECT keyword FROM {table} ORDER BY created_at")]


def _add(table: str, keyword: str) -> None:
    keyword = keyword.strip()
    if keyword:
        with connect() as c:
            c.execute(f"INSERT OR IGNORE INTO {table}(keyword) VALUES (?)", (keyword,))


def _remove(table: str, keyword: str) -> None:
    with connect() as c:
        c.execute(f"DELETE FROM {table} WHERE keyword = ?", (keyword,))


def tracked_keywords() -> list[str]:
    return _list("tracked")


def add_tracked(keyword: str) -> None:
    _add("tracked", keyword)


def remove_tracked(keyword: str) -> None:
    _remove("tracked", keyword)


def watch_keywords() -> list[str]:
    return _list("watch")


def add_watch(keyword: str) -> None:
    _add("watch", keyword)


def remove_watch(keyword: str) -> None:
    _remove("watch", keyword)


def save_rank(date: str, keyword: str, rank: int | None, link: str = "", title: str = "") -> None:
    with connect() as c:
        c.execute("INSERT OR REPLACE INTO ranks VALUES (?,?,?,?,?)", (date, keyword, rank, link, title))


def rank_history(keyword: str | None = None) -> list[dict]:
    with connect() as c:
        if keyword:
            rows = c.execute("SELECT * FROM ranks WHERE keyword=? ORDER BY date", (keyword,))
        else:
            rows = c.execute("SELECT * FROM ranks ORDER BY date, keyword")
        return [dict(r) for r in rows]


def previous_rank(keyword: str, before_date: str) -> int | None:
    with connect() as c:
        row = c.execute("SELECT rank FROM ranks WHERE keyword=? AND date<? ORDER BY date DESC LIMIT 1",
                        (keyword, before_date)).fetchone()
        return row["rank"] if row else None
