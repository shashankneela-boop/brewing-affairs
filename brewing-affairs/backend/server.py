import json
import os
import re
import secrets
import shutil
import smtplib
import subprocess
from datetime import datetime
from email.message import EmailMessage
from pathlib import Path

import anthropic
from flask import Flask, jsonify, request
from itsdangerous import BadSignature, URLSafeSerializer
from werkzeug.security import check_password_hash, generate_password_hash

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent

# Where readers reach the portal (links in emails, PDF/preview URLs).
PUBLIC_BASE = os.getenv("PUBLIC_BASE_URL", "http://localhost:3000").rstrip("/")

backend_app = Flask(__name__)
_claude = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))

# ── CUSTOMER DICT MAPPING ────────────────────────────────────────────────────

COUNTRY_MAP = {
    "Canada": "canada", "USA": "united_states", "India": "india",
    "UK": "uk", "Australia": "australia", "UAE": "uae",
    "Singapore": "singapore", "Germany": "germany", "France": "france",
    "Brazil": "brazil", "Japan": "japan", "South Korea": "south_korea",
    "South Africa": "south_africa", "Mexico": "mexico", "Netherlands": "netherlands",
    "Sweden": "sweden", "New Zealand": "new_zealand", "Nigeria": "nigeria",
    "Pakistan": "pakistan", "Saudi Arabia": "saudi_arabia", "Ireland": "ireland",
    "Italy": "italy", "Spain": "spain", "Israel": "israel",
    "Argentina": "argentina", "Sri Lanka": "sri_lanka", "Bangladesh": "bangladesh",
    # G20 completions + top migration-origin countries
    "China": "china", "Indonesia": "indonesia", "Russia": "russia",
    "Turkey": "turkey", "Philippines": "philippines", "Ukraine": "ukraine",
    "Poland": "poland", "Romania": "romania", "Vietnam": "vietnam",
    "Nepal": "nepal", "Egypt": "egypt", "Morocco": "morocco",
    "Colombia": "colombia", "Venezuela": "venezuela", "Portugal": "portugal",
    "Greece": "greece", "Kenya": "kenya", "Ghana": "ghana",
    "Ethiopia": "ethiopia", "Afghanistan": "afghanistan", "Myanmar": "myanmar",
}
CITY_MAP = {
    "Toronto": "toronto", "Hyderabad": "hyderabad",
}
TOPIC_MAP = {
    "Economy & Markets": "markets", "AI & Tech": "ai_tech",
    "Geopolitics": "global_business", "Business": "global_business",
    "Science": "ai_tech", "Climate": "global_business",
    "Politics": "global_business", "Health": "global_business",
}
FUN_MAP = {
    "Cricket": "sports_entertainment", "Football/EPL": "sports_entertainment",
    "NBA": "sports_entertainment", "Tennis": "sports_entertainment",
    "F1": "sports_entertainment", "FIFA": "sports_entertainment",
}
# How You Like It Brewed — UI labels → pipeline slugs
DEPTH_MAP   = {"Full detailed stories": "detailed",
               "Headlines + quick briefs": "headlines", "Mix of both": "mix"}
LENGTH_MAP  = {"More words": "more", "Balanced": "balanced", "Fewer words": "fewer"}
VISUALS_MAP = {"More charts & figures": "more", "Balanced": "balanced",
               "Text-first": "text_first"}
PHOTOS_MAP  = {"More photos": "more", "Standard": "standard", "Minimal": "minimal"}
GAMES_MAP   = {"Sudoku · Easy": "sudoku_easy", "Sudoku · Hard": "sudoku_hard",
               "Word Scramble": "word_scramble", "Word Search": "word_search",
               "Cryptoquote": "cryptogram", "Number Target": "number_target",
               "News Quiz": "news_quiz", "Common Threads": "connections",
               "Riddles": "riddles"}


def build_customer_dict(data: dict) -> dict:
    answers = data.get("answers", {})
    return {
        "name":          answers.get("name") or "Reader",
        "when":          (answers.get("when") or "morning").lower(),
        "countries":     [COUNTRY_MAP[c] for c in answers.get("countries", []) if c in COUNTRY_MAP],
        "cities":        [CITY_MAP[c] for c in answers.get("cities", []) if c in CITY_MAP],
        "topics":        list({TOPIC_MAP[t] for t in answers.get("topics", []) if t in TOPIC_MAP}),
        "fun":           [f for f in answers.get("fun", [])],  # keep all fun interests (for recreation)
        "games":         [GAMES_MAP[g] for g in answers.get("games", []) if g in GAMES_MAP],
        "tone":          (answers.get("tone") or "mix of both").lower(),
        "keep_out":      answers.get("keepOut", []),
        "industry":      answers.get("industry", ""),
        "persona":       answers.get("persona", ""),
        "special_dates": answers.get("special_dates", []),
        "follows":       [f.strip() for f in answers.get("follows", []) if f.strip()][:5],
        "section_order": data.get("section_order", []),
        "page_plan":     data.get("page_plan", []),
        "section_depth": data.get("section_depth", {}),
        "depth":         DEPTH_MAP.get(answers.get("depth"), "mix"),
        "length":        LENGTH_MAP.get(answers.get("length"), "balanced"),
        "visuals":       VISUALS_MAP.get(answers.get("visuals"), "balanced"),
        "photos":        PHOTOS_MAP.get(answers.get("photos"), "standard"),
    }


# ── ROUTES ────────────────────────────────────────────────────────────────────

@backend_app.route('/', methods=['GET'])
def index():
    return jsonify({"status": "Running"}), 200


OUTPUTS_DIR  = Path(__file__).resolve().parent.parent / "outputs"
PROFILES_DIR = Path(__file__).resolve().parent.parent / "profiles"
KEEP_ISSUES  = 3  # rolling archive: keep this many days of issues per reader


def _slug(name: str) -> str:
    return "".join(c for c in name.lower().replace(" ", "_") if c.isalnum() or c == "_") or "reader"


# ── AUTH & USER STORE ────────────────────────────────────────────────────────
# The user store (backend/db.py) holds the login, the raw intake answers
# (the daily pipeline's source of truth), and the Composing Room order.
# GitHub Actions' daily.yml triggers the 6am press via POST /run_daily.

def _secret() -> str:
    PROFILES_DIR.mkdir(exist_ok=True)
    f = PROFILES_DIR / ".secret"
    if not f.exists():
        f.write_text(secrets.token_hex(32))
    return f.read_text().strip()


_tokens = URLSafeSerializer(os.getenv("SECRET_KEY") or _secret())


# Storage backend (Postgres when DATABASE_URL is set, JSON files otherwise)
try:
    from backend import db
except ImportError:  # when imported as a bare module (tests)
    import db

_email_slug = db.email_slug
_load_user  = db.load_user
_save_user  = db.save_user


def _auth_user():
    """Return the logged-in user dict, or None."""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    try:
        email = _tokens.loads(header[7:])
    except BadSignature:
        return None
    return _load_user(email)


# ── EMAIL (beta delivery — production replaces this with print) ─────────────

def email_configured() -> bool:
    return bool(os.getenv("SMTP_HOST") and os.getenv("SMTP_USER") and os.getenv("SMTP_PASS"))


def send_issue_email(user: dict, pdf_path: Path, date_str: str) -> bool:
    """Email the day's issue as a PDF attachment. Returns True on success."""
    if not email_configured():
        print("  [email] SMTP not configured — skipping send")
        return False
    msg = EmailMessage()
    msg["Subject"] = f"brewing.affairs — your edition for {date_str}"
    msg["From"]    = os.getenv("SMTP_FROM") or os.getenv("SMTP_USER")
    msg["To"]      = user["email"]
    msg.set_content(
        f"Good morning, {user.get('name', 'reader')}.\n\n"
        f"Your paper for {date_str} is attached — brewed from your subscription "
        f"overnight.\n\nNo feed. No noise. Just your world, on paper.\n\n"
        f"To change what's in it, sign in and update your subscription:\n"
        f"{PUBLIC_BASE}\n\n— the brewing.affairs press"
    )
    msg.add_attachment(pdf_path.read_bytes(), maintype="application",
                       subtype="pdf", filename=pdf_path.name)
    host = os.getenv("SMTP_HOST")
    port = int(os.getenv("SMTP_PORT", "587"))
    try:
        with smtplib.SMTP(host, port, timeout=30) as s:
            s.starttls()
            s.login(os.getenv("SMTP_USER"), os.getenv("SMTP_PASS"))
            s.send_message(msg)
        print(f"  [email] sent to {user['email']}")
        return True
    except Exception as e:
        print(f"  [email] FAILED for {user['email']}: {e}")
        return False


def _issues_for(slug: str) -> list:
    """Newest-first list of a reader's stored issues."""
    issues = []
    for pdf in sorted(OUTPUTS_DIR.glob(f"issue_{slug}_*.pdf"), reverse=True):
        date = pdf.stem.replace(f"issue_{slug}_", "")
        png  = pdf.with_name(pdf.stem + "_p1.png")
        issues.append({
            "date":    date,
            "path":    f"{PUBLIC_BASE}/outputs/{pdf.name}",
            "preview": f"{PUBLIC_BASE}/outputs/{png.name}" if png.exists() else None,
        })
    return issues


def _prune_issues(slug: str):
    """Keep only the newest KEEP_ISSUES issues (pdf + preview) for a reader."""
    pdfs = sorted(OUTPUTS_DIR.glob(f"issue_{slug}_*.pdf"), reverse=True)
    for pdf in pdfs[KEEP_ISSUES:]:
        png = pdf.with_name(pdf.stem + "_p1.png")
        pdf.unlink(missing_ok=True)
        png.unlink(missing_ok=True)


def _generate_issue_for(user: dict) -> dict:
    """Run the full pipeline for one subscriber from their saved answers.
    Used by both the portal's generate button and the daily runner."""
    slug     = _email_slug(user["email"])
    customer = build_customer_dict({
        "answers":       user.get("answers", {}),
        "section_order": user.get("section_order", []),
        "page_plan":     user.get("page_plan", []),
        "section_depth": user.get("section_depth", {}),
    })

    # The Community Wire: pieces published yesterday by this reader's circle
    # print today — FROM YOUR CIRCLE page, right before Games/Journal.
    date_str = datetime.now().strftime("%Y-%m-%d")
    community = []
    for p in db.posts_for_paper(user["email"], date_str):
        author = db.load_user(p["email"]) or {}
        community.append({
            "kind":     p["kind"],
            "title":    p.get("title") or "",
            "body":     p["body"],
            "price":    p.get("price"),
            "author":   author.get("name") or p["email"].split("@")[0],
            "location": author.get("location") or "",
        })
    customer["community"] = community

    customer_file = PROJECT_ROOT / ".tmp" / "customer.json"
    customer_file.parent.mkdir(exist_ok=True)
    customer_file.write_text(json.dumps(customer))

    # Fetch news (EXPAND_DIGESTS: Claude expands RSS blurbs into
    # newspaper-length copy — required to fill the broadsheet), then build.
    subprocess.run(
        ["python3", "tools/fetch_news.py", str(customer_file)],
        cwd=str(PROJECT_ROOT), check=True,
        env={**os.environ, "EXPAND_DIGESTS": "1"},
    )
    subprocess.run(
        ["python3", "tools/generate_pdf.py", str(customer_file)],
        cwd=str(PROJECT_ROOT), check=True,
    )

    # Dated copy into the archive; prune beyond KEEP_ISSUES.
    pdf_src  = PROJECT_ROOT / ".tmp" / "brewing_affairs.pdf"
    date_str = datetime.now().strftime("%Y-%m-%d")
    pdf_name = f"issue_{slug}_{date_str}.pdf"
    OUTPUTS_DIR.mkdir(exist_ok=True)
    pdf_dest = OUTPUTS_DIR / pdf_name
    shutil.copy(str(pdf_src), str(pdf_dest))

    # Page-1 preview image — browsers can't be trusted to render PDFs inline.
    preview_url = None
    try:
        import fitz
        doc = fitz.open(str(pdf_dest))
        pix = doc[0].get_pixmap(dpi=100)
        preview_name = pdf_name.replace(".pdf", "_p1.png")
        pix.save(str(pdf_dest.parent / preview_name))
        doc.close()
        preview_url = f"{PUBLIC_BASE}/outputs/{preview_name}"
    except Exception as e:
        print(f"WARNING: preview render failed: {e}")

    _prune_issues(slug)

    return {
        "path":     f"{PUBLIC_BASE}/outputs/{pdf_name}",
        "preview":  preview_url,
        "date":     date_str,
        "pdf_dest": str(pdf_dest),
        "issues":   _issues_for(slug),
    }


@backend_app.route('/signup', methods=['POST'])
def signup():
    data     = request.json or {}
    email    = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    name     = (data.get("name") or "").strip()
    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return jsonify({"error": "That doesn't look like an email address."}), 400
    if len(password) < 6:
        return jsonify({"error": "Password needs at least 6 characters."}), 400
    if not name:
        return jsonify({"error": "Tell us your name — it goes on your masthead."}), 400
    if _load_user(email):
        return jsonify({"error": "That reader already has a subscription — sign in instead."}), 409
    user = {
        "email":         email,
        "name":          name,
        # pbkdf2: system python's LibreSSL has no scrypt
        "password_hash": generate_password_hash(password, method="pbkdf2:sha256"),
        "created":       datetime.now().isoformat(),
        "answers":       None,
        "notes":         "",
        "section_order": [],
        "page_plan":     [],
        "section_depth": {},
        "custom_order":  False,
    }
    _save_user(user)
    return jsonify({"token": _tokens.dumps(email), "email": email, "name": name,
                    "answers": None}), 200


@backend_app.route('/login', methods=['POST'])
def login():
    data     = request.json or {}
    email    = (data.get("email") or "").strip().lower()
    password = data.get("password") or ""
    user = _load_user(email)
    if user and not user.get("password_hash"):
        return jsonify({"error": "That subscription signs in with Google — use the Google button."}), 401
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Wrong email or password — the front desk can't find that subscription."}), 401
    return jsonify({
        "token":         _tokens.dumps(email),
        "email":         email,
        "name":          user.get("name", ""),
        "answers":       user.get("answers"),
        "notes":         user.get("notes", ""),
        "section_order": user.get("section_order", []),
        "page_plan":     user.get("page_plan", []),
        "section_depth": user.get("section_depth", {}),
        "custom_order":  user.get("custom_order", False),
        "issues":        _issues_for(_email_slug(email)),
    }), 200


@backend_app.route('/me', methods=['GET'])
def me():
    user = _auth_user()
    if not user:
        return jsonify({"error": "not signed in"}), 401
    return jsonify({
        "email":         user["email"],
        "name":          user.get("name", ""),
        "answers":       user.get("answers"),
        "notes":         user.get("notes", ""),
        "section_order": user.get("section_order", []),
        "page_plan":     user.get("page_plan", []),
        "section_depth": user.get("section_depth", {}),
        "custom_order":  user.get("custom_order", False),
        "issues":        _issues_for(_email_slug(user["email"])),
    }), 200


def save_subscription(user: dict, data: dict):
    """The posted answers become the saved subscription: from tomorrow the
    daily press uses exactly these until the reader changes them again.
    section_order stays the flattened page_plan for back-compat."""
    if data.get("answers"):
        user["answers"] = data["answers"]
        user["name"]    = data["answers"].get("name") or user.get("name", "")
    user["notes"]         = data.get("notes", user.get("notes", ""))
    page_plan = data.get("page_plan") or []
    flat      = [k for page in page_plan for k in page]
    user["page_plan"]     = page_plan
    user["section_depth"] = data.get("section_depth", {})
    user["section_order"] = flat or data.get("section_order", [])
    user["custom_order"]  = bool(page_plan or data.get("section_order"))
    _save_user(user)


@backend_app.route('/generate_journal', methods=['POST'])
def generate_journal():
    user = _auth_user()
    if not user:
        return jsonify({"error": "Sign in first — every issue belongs to a subscriber."}), 401

    data = request.json or {}
    save_subscription(user, data)

    if not user.get("answers"):
        return jsonify({"error": "No subscription on file yet — fill the intake first."}), 400

    result = _generate_issue_for(user)
    result.pop("pdf_dest", None)
    result["email_daily"] = email_configured()
    return jsonify(result), 200


def run_daily_all(send_email: bool = True) -> list:
    """Generate today's issue for every subscriber with a saved profile,
    email it (beta delivery), prune the archive. Used by the daily_run.py
    CLI for manual batches; production's cron enqueues jobs via /run_daily
    instead, and later swaps the email step for the print queue."""
    results = []
    for user in db.all_users():
        if not user.get("answers"):
            continue
        print(f"\n=== daily issue: {user['email']} ===")
        try:
            r = _generate_issue_for(user)
            emailed = send_issue_email(user, Path(r["pdf_dest"]), r["date"]) if send_email else False
            results.append({"email": user["email"], "ok": True,
                            "date": r["date"], "emailed": emailed})
        except Exception as e:
            print(f"  FAILED: {e}")
            results.append({"email": user["email"], "ok": False, "error": str(e)})
    return results


@backend_app.route('/run_daily', methods=['POST'])
def run_daily():
    token = os.getenv("DAILY_TOKEN")
    if not token or request.headers.get("X-Daily-Token") != token:
        return jsonify({"error": "forbidden"}), 403
    return jsonify({"results": run_daily_all()}), 200


@backend_app.route('/create_profile', methods=['POST'])
def create_profile():
    data = request.json
    return jsonify({"profile": make_profile_text(data.get("answers", {}),
                                                 data.get("notes", ""))}), 200


def make_profile_text(answers: dict, notes: str) -> str:
    prompt = f"""You are creating a personalized newspaper profile for a brewing.affairs reader.

Their preferences:
- Name: {answers.get('name') or 'not specified'}
- Age: {answers.get('age') or 'not specified'}
- Gender: {answers.get('gender') or 'not specified'}
- Persona: {answers.get('persona') or 'not specified'}
- Countries: {', '.join(answers.get('countries', [])) or 'not specified'}
- Cities: {', '.join(answers.get('cities', [])) or 'not specified'}
- Topics: {', '.join(answers.get('topics', [])) or 'not specified'}
- Industry: {answers.get('industry') or 'not specified'}
- Recreation: {', '.join(answers.get('fun', [])) or 'not specified'}
- Tone: {answers.get('tone') or 'not specified'}
- Reads: {answers.get('when') or 'not specified'}
- Exclude: {', '.join(answers.get('keepOut', [])) or 'nothing specific'}
- Phone habit: {answers.get('phone') or 'not specified'}
- Follows closely: {', '.join(answers.get('follows', [])) or 'not specified'}
- How they like it brewed: {answers.get('depth') or 'mix'}, {answers.get('length') or 'balanced'} words, {answers.get('visuals') or 'balanced'} on charts, {answers.get('photos') or 'standard'} photos
- Additional notes: {notes or 'none'}

Write a warm, first-person profile summary (150-200 words) that describes this reader's daily brew.
Make it feel personal and specific — like it was written for them, not about them.
Start with "Your daily brew" or a similar personal opening.
Plain text only — no markdown, no headings, no asterisks."""

    response = _claude.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text


@backend_app.route('/update_profile', methods=['POST'])
def update_profile():
    data = request.json
    return jsonify({"profile": revise_profile_text(data.get("profile", ""),
                                                   data.get("message", ""))}), 200


def revise_profile_text(profile: str, message: str) -> str:
    prompt = f"""Here is a brewing.affairs reader profile:

{profile}

The reader wants to update it: "{message}"

Rewrite the profile incorporating their change. Keep the same warm, personal tone and 150-200 word length.
Return only the updated profile text, nothing else."""

    response = _claude.messages.create(
        model="claude-sonnet-4-6",
        max_tokens=400,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text
