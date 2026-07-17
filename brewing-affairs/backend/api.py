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


# ── THE COMMUNITY WIRE — friends, publishing, profile pages ──────────────────
# Paper-first rule: a published piece prints in the circle's papers on
# print_date (the day after publishing) and only then appears on profiles.

WORD_CAPS = {"thought": 120, "classified": 60}


def _today() -> str:
    from datetime import date
    return date.today().isoformat()


def _tomorrow() -> str:
    from datetime import date, timedelta
    return (date.today() + timedelta(days=1)).isoformat()


def _relationship(me: str, other: str) -> str:
    if me == other:
        return "self"
    if other in db.friends_of(me):
        return "friends"
    if me in db.pending_requests(other):
        return "pending_out"
    if other in db.pending_requests(me):
        return "pending_in"
    return "none"


def _public_card(user: dict) -> dict:
    return {"email": user["email"], "name": user.get("name", ""),
            "location": user.get("location") or "",
            "bio": user.get("bio") or "",
            "member_since": (user.get("created") or "")[:10]}


@app.get("/profile/{email}")
def profile(email: str, authorization: Optional[str] = Header(default=None)):
    me = _auth_user(authorization)
    if not me:
        return _err(401, "not signed in")
    target = db.load_user(email.lower())
    if not target:
        return _err(404, "No subscriber at that address.")
    rel = _relationship(me["email"], target["email"])
    out = {"profile": _public_card(target), "relationship": rel,
           "timeline": [], "friends": [], "requests": []}
    if rel in ("self", "friends"):
        today = _today()
        posts = db.posts_by(target["email"], today, printed_only=(rel != "self"))
        social = db.post_social([p["id"] for p in posts])
        for p in posts:
            p["printed"] = p["print_date"] <= today
            p.update(social.get(p["id"], {"likes": [], "comments": []}))
        out["timeline"] = posts
        out["friends"] = [
            _public_card(db.load_user(f) or {"email": f})
            for f in db.friends_of(target["email"])]
    if rel == "self":
        out["requests"] = [
            _public_card(db.load_user(r) or {"email": r})
            for r in db.pending_requests(me["email"])]
        # delivery address is private — the owner's eyes only, never in cards
        out["address"] = target.get("address") or {}
    return out


@app.post("/profile")
async def update_own_profile(request: Request,
                             authorization: Optional[str] = Header(default=None)):
    me = _auth_user(authorization)
    if not me:
        return _err(401, "not signed in")
    data = await request.json()
    me["location"] = (data.get("location") or "")[:80].strip()
    me["bio"]      = (data.get("bio") or "")[:280].strip()
    # delivery address (physical paper, production): stored, never shown to others
    addr = data.get("address") or {}
    me["address"] = {
        "street":  (addr.get("street") or "")[:120].strip(),
        "city":    (addr.get("city") or "")[:60].strip(),
        "region":  (addr.get("region") or "")[:60].strip(),
        "postal":  (addr.get("postal") or "")[:15].strip(),
        "country": (addr.get("country") or "")[:60].strip(),
        "lat":     addr.get("lat"),
        "lon":     addr.get("lon"),
    }
    db.save_user(me)
    return _public_card(me)


@app.post("/friends/request")
async def friend_request(request: Request,
                         authorization: Optional[str] = Header(default=None)):
    me = _auth_user(authorization)
    if not me:
        return _err(401, "not signed in")
    data  = await request.json()
    other = (data.get("email") or "").strip().lower()
    if other == me["email"]:
        return _err(400, "That's you — the friendliest reader we know.")
    if not db.load_user(other):
        return _err(404, "No subscriber at that address — invite them to sign up first.")
    error = db.send_friend_request(me["email"], other)
    if error:
        return _err(409, error)
    return {"ok": True}


@app.post("/friends/respond")
async def friend_respond(request: Request,
                         authorization: Optional[str] = Header(default=None)):
    me = _auth_user(authorization)
    if not me:
        return _err(401, "not signed in")
    data = await request.json()
    db.respond_friend_request(me["email"], (data.get("email") or "").lower(),
                              bool(data.get("accept")))
    return {"ok": True}


@app.post("/posts")
async def publish_post(request: Request,
                       authorization: Optional[str] = Header(default=None)):
    me = _auth_user(authorization)
    if not me:
        return _err(401, "not signed in")
    data  = await request.json()
    kind  = data.get("kind") if data.get("kind") in WORD_CAPS else "thought"
    title = (data.get("title") or "").strip()[:90]
    body  = (data.get("body") or "").strip()
    price = (data.get("price") or "").strip()[:30] or None
    if not body:
        return _err(400, "The press can't print an empty page — write something.")
    cap = WORD_CAPS[kind]
    if len(body.split()) > cap:
        return _err(400, f"Keep it under {cap} words — brevity is the soul of the wire.")
    post_id = db.create_post(me["email"], kind, title, body, price,
                             created=_today(), print_date=_tomorrow())
    return {"id": post_id, "print_date": _tomorrow(),
            "note": "At the presses — it prints in your circle's papers tomorrow morning."}


@app.delete("/posts/{post_id}")
def retract_post(post_id: int, authorization: Optional[str] = Header(default=None)):
    me = _auth_user(authorization)
    if not me:
        return _err(401, "not signed in")
    if not db.delete_post(me["email"], post_id, _today()):
        return _err(409, "Too late — that piece has already gone to print.")
    return {"ok": True}


def _can_engage(me_email: str, post) -> bool:
    """Likes/comments: the author and their accepted friends, printed posts only."""
    if not post or post["print_date"] > _today():
        return False
    return me_email == post["email"] or me_email in db.friends_of(post["email"])


@app.post("/posts/{post_id}/like")
def like_post(post_id: int, authorization: Optional[str] = Header(default=None)):
    me = _auth_user(authorization)
    if not me:
        return _err(401, "not signed in")
    post = db.get_post(post_id)
    if not _can_engage(me["email"], post):
        return _err(403, "Only the author's circle can respond, once it has printed.")
    return {"liked": db.toggle_like(post_id, me["email"])}


@app.post("/posts/{post_id}/comments")
async def comment_post(post_id: int, request: Request,
                       authorization: Optional[str] = Header(default=None)):
    me = _auth_user(authorization)
    if not me:
        return _err(401, "not signed in")
    post = db.get_post(post_id)
    if not _can_engage(me["email"], post):
        return _err(403, "Only the author's circle can respond, once it has printed.")
    data = await request.json()
    body = (data.get("body") or "").strip()[:500]
    if not body:
        return _err(400, "An empty comment says nothing at all.")
    cid = db.add_comment(post_id, me["email"], body)
    return {"id": cid, "email": me["email"], "body": body}


@app.post("/run_daily")
def run_daily(x_daily_token: Optional[str] = Header(default=None)):
    token = os.getenv("DAILY_TOKEN")
    if not token or x_daily_token != token:
        return _err(403, "forbidden")
    # enqueue one press job per subscriber; the worker drains them
    queued = [db.create_job(u["email"]) for u in db.all_users() if u.get("answers")]
    return {"queued": len(queued), "job_ids": queued}
