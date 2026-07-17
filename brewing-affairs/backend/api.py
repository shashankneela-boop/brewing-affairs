"""
FastAPI layer for brewing.affairs — the production API.

Same routes as the legacy Flask backend (server.py keeps the business logic;
this module reuses it), with one behavioral upgrade: generation runs as a
background job. POST /generate_journal returns a job id in milliseconds;
the worker (worker.py) rolls the presses; the frontend polls GET /jobs/{id}.
"""
import os
from typing import Optional

from fastapi import FastAPI, Header, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend import db
from backend import server as core

app = FastAPI(title="brewing.affairs press")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in os.getenv("FRONTEND_ORIGIN", "*").split(",")],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _err(status: int, message: str):
    return JSONResponse({"error": message}, status_code=status)


def _auth_user(authorization: Optional[str]):
    if not authorization or not authorization.startswith("Bearer "):
        return None
    try:
        email = core._tokens.loads(authorization[7:])
    except Exception:
        return None
    return db.load_user(email)


def _session_payload(user: dict, with_token: bool = True) -> dict:
    """The signed-in response shape the portal's enterPortal() expects."""
    out = {
        "email":         user["email"],
        "name":          user.get("name", ""),
        "answers":       user.get("answers"),
        "notes":         user.get("notes", ""),
        "section_order": user.get("section_order") or [],
        "page_plan":     user.get("page_plan") or [],
        "section_depth": user.get("section_depth") or {},
        "custom_order":  user.get("custom_order", False),
        "issues":        core._issues_for(db.email_slug(user["email"])),
    }
    if with_token:
        out["token"] = core._tokens.dumps(user["email"])
    return out


@app.get("/")
def index():
    return {"status": "Running", "store": db.BACKEND}


@app.post("/signup")
async def signup(request: Request):
    data     = await request.json()
    email    = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    name     = (data.get("name") or "").strip()
    import re as _re
    if not _re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return _err(400, "That doesn't look like an email address.")
    if len(password) < 6:
        return _err(400, "Password needs at least 6 characters.")
    if not name:
        return _err(400, "Tell us your name — it goes on your masthead.")
    if db.load_user(email):
        return _err(409, "That reader already has a subscription — sign in instead.")
    from datetime import datetime
    from werkzeug.security import generate_password_hash
    user = {
        "email": email, "name": name,
        "password_hash": generate_password_hash(password, method="pbkdf2:sha256"),
        "created": datetime.now().isoformat(),
        "answers": None, "notes": "", "section_order": [],
        "page_plan": [], "section_depth": {}, "custom_order": False,
    }
    db.save_user(user)
    return {"token": core._tokens.dumps(email), "email": email, "name": name,
            "answers": None}


@app.post("/login")
async def login(request: Request):
    data     = await request.json()
    email    = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    from werkzeug.security import check_password_hash
    user = db.load_user(email)
    if user and not user.get("password_hash"):
        return _err(401, "That subscription signs in with Google — use the Google button.")
    if not user or not check_password_hash(user["password_hash"], password):
        return _err(401, "Wrong email or password — the front desk can't find that subscription.")
    return _session_payload(user)


@app.get("/me")
def me(authorization: Optional[str] = Header(default=None)):
    user = _auth_user(authorization)
    if not user:
        return _err(401, "not signed in")
    return _session_payload(user, with_token=False)


@app.post("/auth/google")
async def auth_google(request: Request):
    """Sign in with Google: verify the GIS ID token, find-or-create the
    reader, return the same session payload as /login."""
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    if not client_id:
        return _err(503, "Google sign-in isn't switched on for this press yet.")
    data = await request.json()
    credential = data.get("credential") or ""
    try:
        from google.auth.transport import requests as g_requests
        from google.oauth2 import id_token as g_id_token
        claims = g_id_token.verify_oauth2_token(
            credential, g_requests.Request(), client_id)
    except Exception:
        return _err(401, "Google couldn't vouch for that sign-in — try again.")
    if not claims.get("email") or not claims.get("email_verified"):
        return _err(401, "That Google account has no verified email.")

    email = claims["email"].strip().lower()
    user = db.load_user(email)
    if not user:
        from datetime import datetime
        user = {
            "email": email,
            "name": (claims.get("name") or email.split("@")[0]).strip(),
            "password_hash": None,          # Google-only subscriber
            "created": datetime.now().isoformat(),
            "answers": None, "notes": "", "section_order": [],
            "page_plan": [], "section_depth": {}, "custom_order": False,
        }
        db.save_user(user)
    return _session_payload(user)


@app.post("/create_profile")
async def create_profile(request: Request):
    data = await request.json()
    return {"profile": core.make_profile_text(data.get("answers", {}),
                                              data.get("notes", ""))}


@app.post("/update_profile")
async def update_profile(request: Request):
    data = await request.json()
    return {"profile": core.revise_profile_text(data.get("profile", ""),
                                                data.get("message", ""))}


@app.post("/generate_journal")
async def generate_journal(request: Request,
                           authorization: Optional[str] = Header(default=None)):
    user = _auth_user(authorization)
    if not user:
        return _err(401, "Sign in first — every issue belongs to a subscriber.")
    data = await request.json()
    core.save_subscription(user, data)
    if not user.get("answers"):
        return _err(400, "No subscription on file yet — fill the intake first.")
    job_id = db.create_job(user["email"])
    return {"job_id": job_id, "status": "queued"}


@app.get("/jobs/{job_id}")
def job_status(job_id: int, authorization: Optional[str] = Header(default=None)):
    user = _auth_user(authorization)
    if not user:
        return _err(401, "not signed in")
    job = db.get_job(job_id)
    if not job or job["email"] != user["email"]:
        return _err(404, "no such press run")
    return {"job_id": job["id"], "status": job["status"],
            "error": job["error"], "result": job["result"]}


@app.post("/run_daily")
def run_daily(x_daily_token: Optional[str] = Header(default=None)):
    token = os.getenv("DAILY_TOKEN")
    if not token or x_daily_token != token:
        return _err(403, "forbidden")
    # enqueue one press job per subscriber; the worker drains them
    queued = [db.create_job(u["email"]) for u in db.all_users() if u.get("answers")]
    return {"queued": len(queued), "job_ids": queued}
