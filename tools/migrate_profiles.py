"""
One-shot: import profiles/user_*.json into Postgres (DATABASE_URL).

Usage:
  DATABASE_URL=postgres://… python3 tools/migrate_profiles.py           # migrate
  DATABASE_URL=postgres://… python3 tools/migrate_profiles.py --verify  # diff both stores

JSON files are left in place as backup; once DATABASE_URL is set the app
reads/writes Postgres only.
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "brewing-affairs"))

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

if not os.getenv("DATABASE_URL"):
    sys.exit("DATABASE_URL not set — nothing to migrate into.")

from backend import db  # noqa: E402  (Postgres backend, since DATABASE_URL is set)

PROFILES_DIR = Path(__file__).resolve().parent.parent / "brewing-affairs" / "profiles"
FIELDS = ("email", "name", "password_hash", "created", "answers", "notes",
          "section_order", "page_plan", "section_depth", "custom_order")


def normalized(u: dict) -> dict:
    return {k: u.get(k) or ([] if k in ("section_order", "page_plan") else
                            {} if k == "section_depth" else
                            False if k == "custom_order" else
                            None if k == "answers" else "")
            for k in FIELDS}


files = sorted(PROFILES_DIR.glob("user_*.json"))
if "--verify" in sys.argv:
    bad = 0
    for f in files:
        j = normalized(json.loads(f.read_text()))
        p = db.load_user(j["email"])
        p = normalized(p) if p else None
        if p != j:
            bad += 1
            print(f"MISMATCH {j['email']}")
            for k in FIELDS:
                if p is None or p[k] != j[k]:
                    print(f"    {k}: json={j[k]!r}  pg={(p or {}).get(k)!r}")
    print(f"{len(files)} profiles checked, {bad} mismatches")
    sys.exit(1 if bad else 0)

for f in files:
    user = json.loads(f.read_text())
    db.save_user(user)
    print(f"migrated {user['email']}")
print(f"done — {len(files)} profiles now in Postgres ({db.BACKEND})")
