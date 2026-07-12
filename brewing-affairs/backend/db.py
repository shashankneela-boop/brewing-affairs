"""
User store for brewing.affairs.

Backend chosen by environment:
  DATABASE_URL set   → PostgreSQL (Neon in production; pgvector enabled for
                       the future dedup/novelty feature)
  DATABASE_URL unset → the original one-JSON-file-per-subscriber store
                       (profiles/user_*.json) — local dev keeps working with
                       zero setup.

The user dict shape is identical in both backends (it IS the JSON file
shape), so server.py call sites don't care which one is live.
"""
import json
import os
import re
from pathlib import Path

PROFILES_DIR = Path(__file__).resolve().parent.parent / "profiles"
DATABASE_URL = os.getenv("DATABASE_URL")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    email          text PRIMARY KEY,
    name           text NOT NULL DEFAULT '',
    password_hash  text NOT NULL,
    created        text NOT NULL DEFAULT '',
    answers        jsonb,
    notes          text NOT NULL DEFAULT '',
    section_order  jsonb NOT NULL DEFAULT '[]',
    page_plan      jsonb NOT NULL DEFAULT '[]',
    section_depth  jsonb NOT NULL DEFAULT '{}',
    custom_order   boolean NOT NULL DEFAULT false
);
CREATE TABLE IF NOT EXISTS issues (
    email    text NOT NULL REFERENCES users(email) ON DELETE CASCADE,
    date     text NOT NULL,
    pdf_key  text NOT NULL,
    preview_key text,
    PRIMARY KEY (email, date)
);
CREATE TABLE IF NOT EXISTS jobs (
    id       serial PRIMARY KEY,
    email    text NOT NULL,
    status   text NOT NULL DEFAULT 'queued',  -- queued | running | done | failed
    error    text,
    created  timestamptz NOT NULL DEFAULT now(),
    updated  timestamptz NOT NULL DEFAULT now()
);
"""

_USER_COLS = ("email", "name", "password_hash", "created", "answers", "notes",
              "section_order", "page_plan", "section_depth", "custom_order")


def _slug(name: str) -> str:
    return "".join(c for c in name.lower().replace(" ", "_") if c.isalnum() or c == "_") or "reader"


def email_slug(email: str) -> str:
    return _slug(re.sub(r"[@.]", "_", email.lower()))


# ── PostgreSQL backend ────────────────────────────────────────────────────────

class _Postgres:
    def __init__(self, url: str):
        import psycopg
        self._psycopg = psycopg
        self._url = url
        with self._conn() as con:
            con.execute(_SCHEMA)
            try:  # ready for the embeddings feature; harmless if unavailable
                con.execute("CREATE EXTENSION IF NOT EXISTS vector")
            except Exception:
                pass

    def _conn(self):
        return self._psycopg.connect(self._url, autocommit=True)

    def load_user(self, email: str):
        with self._conn() as con:
            row = con.execute(
                f"SELECT {', '.join(_USER_COLS)} FROM users WHERE email = %s",
                (email.lower(),)).fetchone()
        if not row:
            return None
        user = dict(zip(_USER_COLS, row))
        return user

    def save_user(self, user: dict):
        vals = []
        for c in _USER_COLS:
            v = user.get(c)
            if c in ("answers", "section_order", "page_plan", "section_depth"):
                v = json.dumps(v if v is not None else
                               ([] if c in ("section_order", "page_plan") else
                                ({} if c == "section_depth" else None)))
            vals.append(v)
        sets = ", ".join(f"{c} = %s" for c in _USER_COLS[1:])
        with self._conn() as con:
            con.execute(
                f"INSERT INTO users ({', '.join(_USER_COLS)}) "
                f"VALUES ({', '.join(['%s'] * len(_USER_COLS))}) "
                f"ON CONFLICT (email) DO UPDATE SET {sets}",
                vals + vals[1:])

    def all_users(self):
        with self._conn() as con:
            rows = con.execute(
                f"SELECT {', '.join(_USER_COLS)} FROM users ORDER BY email").fetchall()
        return [dict(zip(_USER_COLS, r)) for r in rows]


# ── JSON-files backend (original store) ──────────────────────────────────────

class _JsonFiles:
    def _path(self, email: str) -> Path:
        return PROFILES_DIR / f"user_{email_slug(email)}.json"

    def load_user(self, email: str):
        p = self._path(email)
        return json.loads(p.read_text()) if p.exists() else None

    def save_user(self, user: dict):
        PROFILES_DIR.mkdir(exist_ok=True)
        self._path(user["email"]).write_text(json.dumps(user, indent=2))

    def all_users(self):
        return [json.loads(f.read_text())
                for f in sorted(PROFILES_DIR.glob("user_*.json"))]


_store = _Postgres(DATABASE_URL) if DATABASE_URL else _JsonFiles()

load_user = _store.load_user
save_user = _store.save_user
all_users = _store.all_users
BACKEND   = "postgres" if DATABASE_URL else "json-files"
