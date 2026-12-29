"""Truy cập SQLite: kết nối, lược đồ, giao dịch và nhật ký audit (Lab 2 tách module)."""
import sqlite3
from contextlib import contextmanager

from flask import current_app, g

from .validators import log_safe

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    pw TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('student','teacher','admin')),
    active INTEGER NOT NULL DEFAULT 1
);
CREATE TABLE IF NOT EXISTS assignments(
    id INTEGER PRIMARY KEY,
    title TEXT NOT NULL,
    max_score INTEGER NOT NULL,
    tpl TEXT NOT NULL DEFAULT 'Xin chào, $name',
    teacher_id INTEGER REFERENCES users(id)
);
CREATE TABLE IF NOT EXISTS submissions(
    id INTEGER PRIMARY KEY,
    aid INTEGER NOT NULL REFERENCES assignments(id),
    uid INTEGER NOT NULL REFERENCES users(id),
    attempt_no INTEGER NOT NULL DEFAULT 1 CHECK(attempt_no BETWEEN 1 AND 3),
    filename TEXT NOT NULL,
    stored_name TEXT NOT NULL DEFAULT '',
    comment TEXT NOT NULL DEFAULT '',
    score REAL,
    feedback TEXT NOT NULL DEFAULT '',
    version INTEGER NOT NULL DEFAULT 0,
    created TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE(aid, uid, attempt_no)
);
CREATE TABLE IF NOT EXISTS audit(
    id INTEGER PRIMARY KEY,
    ts TEXT NOT NULL DEFAULT (datetime('now')),
    actor INTEGER,
    event TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS reset_tokens(
    id INTEGER PRIMARY KEY,
    uid INTEGER NOT NULL REFERENCES users(id),
    token_hash TEXT NOT NULL UNIQUE,
    expires INTEGER NOT NULL,
    used INTEGER NOT NULL DEFAULT 0
);
"""


def connect(path):
    conn = sqlite3.connect(path, timeout=10, isolation_level=None)  # tự quản lý giao dịch
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db():
    if "db" not in g:
        g.db = connect(current_app.config["SS_DB"])
    return g.db


def close_db(_exc=None):
    conn = g.pop("db", None)
    if conn is not None:
        conn.close()


def init_db(path):
    conn = connect(path)
    try:
        conn.executescript(SCHEMA)
    finally:
        conn.close()


@contextmanager
def tx(conn):
    """Giao dịch ghi có khóa ngay (BEGIN IMMEDIATE): hoặc tất cả hoặc không (Lab 6, Lab 7)."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        if conn.in_transaction:
            conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")


def audit(conn, actor, event, detail=""):
    """Ghi một sự kiện; phải gọi trong tx() hoặc tự bọc (Lab 9: audit). actor: mã người dùng hoặc dict có 'id'."""
    if isinstance(actor, dict):
        actor = actor.get("id")
    conn.execute(
        "INSERT INTO audit(actor, event, detail) VALUES(?,?,?)",
        (actor, event, log_safe(detail, 300)),
    )
