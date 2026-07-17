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
    password_hash  text,               -- NULL = Google-only subscriber
    created        text NOT NULL DEFAULT '',
    answers        jsonb,
    notes          text NOT NULL DEFAULT '',
    section_order  jsonb NOT NULL DEFAULT '[]',
    page_plan      jsonb NOT NULL DEFAULT '[]',
    section_depth  jsonb NOT NULL DEFAULT '{}',
    custom_order   boolean NOT NULL DEFAULT false,
    location       text NOT NULL DEFAULT '',    -- display label (bylines, targeting)
    bio            text NOT NULL DEFAULT '',
    address        jsonb NOT NULL DEFAULT '{}'  -- delivery address for the physical paper:
                                                -- {street, city, region, postal, country, lat, lon}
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
    result   jsonb,
    created  timestamptz NOT NULL DEFAULT now(),
    updated  timestamptz NOT NULL DEFAULT now()
);
-- The Community Wire: friends + published pieces (print in friends' papers,
-- paper-first: visible on profiles only from print_date)
CREATE TABLE IF NOT EXISTS friends (
    requester text NOT NULL,
    addressee text NOT NULL,
    status    text NOT NULL DEFAULT 'pending',   -- pending | accepted
    created   timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (requester, addressee)
);
CREATE TABLE IF NOT EXISTS posts (
    id         serial PRIMARY KEY,
    email      text NOT NULL,
    kind       text NOT NULL DEFAULT 'thought',  -- thought | classified
    title      text NOT NULL DEFAULT '',
    body       text NOT NULL,
    price      text,
    audience   text NOT NULL DEFAULT 'friends',  -- 'community'/region targeting later
    created    date NOT NULL,
    print_date date NOT NULL                     -- created + 1 day; runs in that day's papers
);
CREATE TABLE IF NOT EXISTS post_likes (
    post_id  int NOT NULL,
    email    text NOT NULL,
    PRIMARY KEY (post_id, email)
);
CREATE TABLE IF NOT EXISTS post_comments (
    id       serial PRIMARY KEY,
    post_id  int NOT NULL,
    email    text NOT NULL,
    body     text NOT NULL,
    created  timestamptz NOT NULL DEFAULT now()
);
"""

_USER_COLS = ("email", "name", "password_hash", "created", "answers", "notes",
              "section_order", "page_plan", "section_depth", "custom_order",
              "location", "bio", "address")


def _slug(name: str) -> str:
    return "".join(c for c in name.lower().replace(" ", "_") if c.isalnum() or c == "_") or "reader"


def email_slug(email: str) -> str:
    return _slug(re.sub(r"[@.]", "_", email.lower()))


# ── PostgreSQL backend ────────────────────────────────────────────────────────

class _Postgres:
    def __init__(self, url: str):
        import psycopg
        from psycopg.types.json import Jsonb
        self._psycopg = psycopg
        self._Jsonb = Jsonb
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
            if c in ("answers", "section_order", "page_plan", "section_depth", "address"):
                if v is None:
                    v = ([] if c in ("section_order", "page_plan") else
                         {} if c in ("section_depth", "address") else None)
                v = self._Jsonb(v) if v is not None else None
            elif c in ("name", "created", "notes", "location", "bio") and v is None:
                v = ""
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

    # jobs — the press queue (portal generates + daily fan-out)

    def create_job(self, email: str) -> int:
        with self._conn() as con:
            row = con.execute(
                "INSERT INTO jobs (email) VALUES (%s) RETURNING id",
                (email.lower(),)).fetchone()
        return row[0]

    def get_job(self, job_id: int):
        with self._conn() as con:
            row = con.execute(
                "SELECT id, email, status, error, result FROM jobs WHERE id = %s",
                (job_id,)).fetchone()
        if not row:
            return None
        return dict(zip(("id", "email", "status", "error", "result"), row))

    def claim_next_job(self):
        """Atomically move the oldest queued job to running (multi-worker safe)."""
        with self._psycopg.connect(self._url) as con:
            row = con.execute(
                "SELECT id, email FROM jobs WHERE status = 'queued' "
                "ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED").fetchone()
            if not row:
                return None
            con.execute("UPDATE jobs SET status = 'running', updated = now() "
                        "WHERE id = %s", (row[0],))
            con.commit()
        return {"id": row[0], "email": row[1]}

    def finish_job(self, job_id: int, status: str, error=None, result=None):
        with self._conn() as con:
            con.execute(
                "UPDATE jobs SET status = %s, error = %s, result = %s, "
                "updated = now() WHERE id = %s",
                (status, error, self._Jsonb(result) if result is not None else None, job_id))

    # community — friends, posts, likes, comments

    def send_friend_request(self, requester: str, addressee: str):
        requester, addressee = requester.lower(), addressee.lower()
        with self._conn() as con:
            fwd = con.execute("SELECT status FROM friends WHERE requester=%s AND addressee=%s",
                              (requester, addressee)).fetchone()
            rev = con.execute("SELECT status FROM friends WHERE requester=%s AND addressee=%s",
                              (addressee, requester)).fetchone()
            if fwd or (rev and rev[0] == "accepted"):
                return "You two are already connected (or a request is pending)."
            if rev:
                return "They already asked you — respond to their request instead."
            con.execute("INSERT INTO friends (requester, addressee) VALUES (%s, %s)",
                        (requester, addressee))
        return None

    def respond_friend_request(self, addressee: str, requester: str, accept: bool):
        with self._conn() as con:
            if accept:
                con.execute("UPDATE friends SET status='accepted' "
                            "WHERE requester=%s AND addressee=%s AND status='pending'",
                            (requester.lower(), addressee.lower()))
            else:
                con.execute("DELETE FROM friends WHERE requester=%s AND addressee=%s "
                            "AND status='pending'", (requester.lower(), addressee.lower()))

    def friends_of(self, email: str) -> list:
        email = email.lower()
        with self._conn() as con:
            rows = con.execute(
                "SELECT requester, addressee FROM friends WHERE status='accepted' "
                "AND (requester=%s OR addressee=%s)", (email, email)).fetchall()
        return [(r[1] if r[0] == email else r[0]) for r in rows]

    def pending_requests(self, email: str) -> list:
        with self._conn() as con:
            rows = con.execute(
                "SELECT requester FROM friends WHERE addressee=%s AND status='pending' "
                "ORDER BY created", (email.lower(),)).fetchall()
        return [r[0] for r in rows]

    _POST_COLS = ("id", "email", "kind", "title", "body", "price", "created", "print_date")

    def _post_rows(self, rows):
        out = []
        for r in rows:
            p = dict(zip(self._POST_COLS, r))
            p["created"], p["print_date"] = str(p["created"]), str(p["print_date"])
            out.append(p)
        return out

    def create_post(self, email: str, kind: str, title: str, body: str,
                    price=None, created=None, print_date=None) -> int:
        with self._conn() as con:
            row = con.execute(
                "INSERT INTO posts (email, kind, title, body, price, created, print_date) "
                "VALUES (%s, %s, %s, %s, %s, %s, %s) RETURNING id",
                (email.lower(), kind, title, body, price, created, print_date)).fetchone()
        return row[0]

    def posts_by(self, email: str, today: str, printed_only: bool = True) -> list:
        q = (f"SELECT {', '.join(self._POST_COLS)} FROM posts WHERE email=%s "
             + ("AND print_date <= %s " if printed_only else "")
             + "ORDER BY id DESC")
        args = (email.lower(), today) if printed_only else (email.lower(),)
        with self._conn() as con:
            return self._post_rows(con.execute(q, args).fetchall())

    def delete_post(self, email: str, post_id: int, today: str) -> bool:
        """Own, not-yet-printed posts only (the paper is final once it runs)."""
        with self._conn() as con:
            cur = con.execute("DELETE FROM posts WHERE id=%s AND email=%s AND print_date > %s",
                              (post_id, email.lower(), today))
            return cur.rowcount > 0

    def posts_for_paper(self, email: str, paper_date: str) -> list:
        circle = [email.lower()] + self.friends_of(email)
        with self._conn() as con:
            rows = con.execute(
                f"SELECT {', '.join(self._POST_COLS)} FROM posts "
                "WHERE email = ANY(%s) AND print_date = %s ORDER BY kind, id",
                (circle, paper_date)).fetchall()
        return self._post_rows(rows)

    def toggle_like(self, post_id: int, email: str) -> bool:
        with self._conn() as con:
            cur = con.execute("DELETE FROM post_likes WHERE post_id=%s AND email=%s",
                              (post_id, email.lower()))
            if cur.rowcount:
                return False
            con.execute("INSERT INTO post_likes (post_id, email) VALUES (%s, %s)",
                        (post_id, email.lower()))
            return True

    def add_comment(self, post_id: int, email: str, body: str) -> int:
        with self._conn() as con:
            row = con.execute(
                "INSERT INTO post_comments (post_id, email, body) VALUES (%s, %s, %s) "
                "RETURNING id", (post_id, email.lower(), body)).fetchone()
        return row[0]

    def get_post(self, post_id: int):
        with self._conn() as con:
            row = con.execute(
                f"SELECT {', '.join(self._POST_COLS)} FROM posts WHERE id=%s",
                (post_id,)).fetchone()
        return self._post_rows([row])[0] if row else None

    def post_social(self, post_ids: list) -> dict:
        if not post_ids:
            return {}
        out = {pid: {"likes": [], "comments": []} for pid in post_ids}
        with self._conn() as con:
            for pid, em in con.execute(
                    "SELECT post_id, email FROM post_likes WHERE post_id = ANY(%s)",
                    (post_ids,)).fetchall():
                out[pid]["likes"].append(em)
            for pid, em, body, created in con.execute(
                    "SELECT post_id, email, body, created FROM post_comments "
                    "WHERE post_id = ANY(%s) ORDER BY id", (post_ids,)).fetchall():
                out[pid]["comments"].append({"email": em, "body": body,
                                             "created": str(created)})
        return out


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

    # jobs — same contract as Postgres, backed by profiles/jobs.json + flock
    # (fine for the single-worker local setup; production uses Postgres)

    _JOBS = PROFILES_DIR / "jobs.json"

    def _with_jobs(self, fn):
        import fcntl
        PROFILES_DIR.mkdir(exist_ok=True)
        self._JOBS.touch(exist_ok=True)
        with open(self._JOBS, "r+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                jobs = json.loads(f.read() or "[]")
                out = fn(jobs)
                f.seek(0)
                f.truncate()
                f.write(json.dumps(jobs))
                return out
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    def create_job(self, email: str) -> int:
        def fn(jobs):
            jid = (max((j["id"] for j in jobs), default=0)) + 1
            jobs.append({"id": jid, "email": email.lower(), "status": "queued",
                         "error": None, "result": None})
            return jid
        return self._with_jobs(fn)

    def get_job(self, job_id: int):
        def fn(jobs):
            return next((dict(j) for j in jobs if j["id"] == job_id), None)
        return self._with_jobs(fn)

    def claim_next_job(self):
        def fn(jobs):
            for j in jobs:
                if j["status"] == "queued":
                    j["status"] = "running"
                    return {"id": j["id"], "email": j["email"]}
            return None
        return self._with_jobs(fn)

    def finish_job(self, job_id: int, status: str, error=None, result=None):
        def fn(jobs):
            for j in jobs:
                if j["id"] == job_id:
                    j.update(status=status, error=error, result=result)
        self._with_jobs(fn)

    # community — same contract as Postgres, one flock'd community.json

    _COMMUNITY = PROFILES_DIR / "community.json"

    def _with_community(self, fn):
        import fcntl
        PROFILES_DIR.mkdir(exist_ok=True)
        self._COMMUNITY.touch(exist_ok=True)
        with open(self._COMMUNITY, "r+") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            try:
                c = json.loads(f.read() or "{}")
                c.setdefault("friends", [])
                c.setdefault("posts", [])
                c.setdefault("likes", [])
                c.setdefault("comments", [])
                out = fn(c)
                f.seek(0)
                f.truncate()
                f.write(json.dumps(c))
                return out
            finally:
                fcntl.flock(f, fcntl.LOCK_UN)

    def send_friend_request(self, requester: str, addressee: str):
        requester, addressee = requester.lower(), addressee.lower()

        def fn(c):
            for fr in c["friends"]:
                pair = {fr["requester"], fr["addressee"]}
                if pair == {requester, addressee}:
                    if fr["status"] == "accepted" or fr["requester"] == requester:
                        return "You two are already connected (or a request is pending)."
                    return "They already asked you — respond to their request instead."
            c["friends"].append({"requester": requester, "addressee": addressee,
                                 "status": "pending"})
            return None
        return self._with_community(fn)

    def respond_friend_request(self, addressee: str, requester: str, accept: bool):
        def fn(c):
            for fr in list(c["friends"]):
                if (fr["requester"] == requester.lower() and
                        fr["addressee"] == addressee.lower() and fr["status"] == "pending"):
                    if accept:
                        fr["status"] = "accepted"
                    else:
                        c["friends"].remove(fr)
        self._with_community(fn)

    def friends_of(self, email: str) -> list:
        email = email.lower()

        def fn(c):
            return [(fr["addressee"] if fr["requester"] == email else fr["requester"])
                    for fr in c["friends"] if fr["status"] == "accepted"
                    and email in (fr["requester"], fr["addressee"])]
        return self._with_community(fn)

    def pending_requests(self, email: str) -> list:
        def fn(c):
            return [fr["requester"] for fr in c["friends"]
                    if fr["addressee"] == email.lower() and fr["status"] == "pending"]
        return self._with_community(fn)

    def create_post(self, email: str, kind: str, title: str, body: str,
                    price=None, created=None, print_date=None) -> int:
        def fn(c):
            pid = max((p["id"] for p in c["posts"]), default=0) + 1
            c["posts"].append({"id": pid, "email": email.lower(), "kind": kind,
                               "title": title, "body": body, "price": price,
                               "created": created, "print_date": print_date})
            return pid
        return self._with_community(fn)

    def posts_by(self, email: str, today: str, printed_only: bool = True) -> list:
        def fn(c):
            return [dict(p) for p in sorted(c["posts"], key=lambda p: -p["id"])
                    if p["email"] == email.lower()
                    and (not printed_only or p["print_date"] <= today)]
        return self._with_community(fn)

    def delete_post(self, email: str, post_id: int, today: str) -> bool:
        def fn(c):
            for p in list(c["posts"]):
                if p["id"] == post_id and p["email"] == email.lower() \
                        and p["print_date"] > today:
                    c["posts"].remove(p)
                    return True
            return False
        return self._with_community(fn)

    def posts_for_paper(self, email: str, paper_date: str) -> list:
        circle = set([email.lower()] + self.friends_of(email))

        def fn(c):
            return [dict(p) for p in sorted(c["posts"], key=lambda p: (p["kind"], p["id"]))
                    if p["email"] in circle and p["print_date"] == paper_date]
        return self._with_community(fn)

    def toggle_like(self, post_id: int, email: str) -> bool:
        def fn(c):
            key = {"post_id": post_id, "email": email.lower()}
            if key in c["likes"]:
                c["likes"].remove(key)
                return False
            c["likes"].append(key)
            return True
        return self._with_community(fn)

    def add_comment(self, post_id: int, email: str, body: str) -> int:
        from datetime import datetime as _dt

        def fn(c):
            cid = max((x["id"] for x in c["comments"]), default=0) + 1
            c["comments"].append({"id": cid, "post_id": post_id, "email": email.lower(),
                                  "body": body, "created": _dt.now().isoformat()})
            return cid
        return self._with_community(fn)

    def get_post(self, post_id: int):
        def fn(c):
            return next((dict(p) for p in c["posts"] if p["id"] == post_id), None)
        return self._with_community(fn)

    def post_social(self, post_ids: list) -> dict:
        def fn(c):
            out = {pid: {"likes": [], "comments": []} for pid in post_ids}
            for lk in c["likes"]:
                if lk["post_id"] in out:
                    out[lk["post_id"]]["likes"].append(lk["email"])
            for cm in c["comments"]:
                if cm["post_id"] in out:
                    out[cm["post_id"]]["comments"].append(
                        {"email": cm["email"], "body": cm["body"], "created": cm["created"]})
            return out
        return self._with_community(fn)


_store = _Postgres(DATABASE_URL) if DATABASE_URL else _JsonFiles()

load_user      = _store.load_user
save_user      = _store.save_user
all_users      = _store.all_users
create_job     = _store.create_job
get_job        = _store.get_job
claim_next_job = _store.claim_next_job
finish_job     = _store.finish_job

send_friend_request    = _store.send_friend_request
respond_friend_request = _store.respond_friend_request
friends_of             = _store.friends_of
pending_requests       = _store.pending_requests
create_post            = _store.create_post
posts_by               = _store.posts_by
delete_post            = _store.delete_post
posts_for_paper        = _store.posts_for_paper
toggle_like            = _store.toggle_like
add_comment            = _store.add_comment
get_post               = _store.get_post
post_social            = _store.post_social

BACKEND        = "postgres" if DATABASE_URL else "json-files"
