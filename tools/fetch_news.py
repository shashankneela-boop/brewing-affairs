"""
Fetches news for brewing.affairs across 9 categories + opinion section + market data.
Categories: Canada, Toronto, United States, India, Hyderabad,
            Markets, AI & Tech, Global Business, Sports & Entertainment
Opinion: Left / Center / Right perspectives (AI-summarized via Claude Sonnet)
Market Data: Live indices (S&P 500, TSX, Sensex, BTC, ETH) + monthly top gainers
Inputs: NEWSAPI_KEY, ANTHROPIC_API_KEY in .env
Outputs: .tmp/news_data.json
Usage: python tools/fetch_news.py
"""
from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path

import feedparser
import pandas as pd
import requests
import yfinance as yf
from anthropic import Anthropic
from dotenv import load_dotenv
from io import StringIO

load_dotenv()

TMP_DIR = Path(".tmp")
NEWSAPI_HEADLINES = "https://newsapi.org/v2/top-headlines"
NEWSAPI_EVERYTHING = "https://newsapi.org/v2/everything"
RSS_HEADERS = {"User-Agent": "BrewingAffairs/1.0 (+personal-newspaper)"}

# Articles matching any of these keywords are excluded from all sections
VIOLENCE_FILTER = {
    "shooting", "gunman", "shot dead", "mass shooting", "gun violence",
    "murder suspect", "stabbing", "homicide", "slain", "fatally shot",
    "deadly shooting", "shooting spree", "active shooter",
}

# ── PERSONALIZATION MAPS ─────────────────────────────────────────────────────

TOPIC_KEYWORD_MAP = {
    "ai_tech":         "AI OR technology OR tech OR innovation OR startup",
    "markets":         "business OR markets OR finance OR investment OR economy",
    "global_business": "business OR trade OR commerce OR geopolitics",
}

INDUSTRY_KEYWORD_MAP = {
    "Design":                "design OR UX OR product design OR creative OR branding",
    "Technology":            "technology OR software OR startup OR digital",
    "Finance":               "finance OR investment OR banking OR markets",
    "Pharma/Healthcare":     "pharmaceutical OR healthcare OR medicine OR biotech",
    "Consulting":            "consulting OR strategy OR management OR advisory",
    "Legal":                 "legal OR law OR regulation OR compliance",
    "Government":            "government OR policy OR public sector OR governance",
    "Creative & Media":      "media OR creative OR content OR journalism OR film",
    "Business & Management": "business OR management OR operations OR leadership",
    "Teaching":              "education OR teaching OR learning OR academic",
}

MEDIA_FUN = {"Movies", "Series", "Horror", "Adventure"}

# ── EXTRA COUNTRIES (beyond the curated canada/us/india sections) ────────────
# slug → ISO code. NewsAPI top-headlines is tried first when the ISO is
# supported; Google News per-country RSS (free, keyless) is the fallback.
COUNTRY_CODES = {
    "uk": "GB", "australia": "AU", "uae": "AE", "singapore": "SG",
    "germany": "DE", "france": "FR", "brazil": "BR", "japan": "JP",
    "south_korea": "KR", "south_africa": "ZA", "mexico": "MX",
    "netherlands": "NL", "sweden": "SE", "new_zealand": "NZ",
    "nigeria": "NG", "pakistan": "PK", "saudi_arabia": "SA",
    "ireland": "IE", "italy": "IT", "spain": "ES", "israel": "IL",
    "argentina": "AR", "sri_lanka": "LK", "bangladesh": "BD",
    "china": "CN", "indonesia": "ID", "russia": "RU", "turkey": "TR",
    "philippines": "PH", "ukraine": "UA", "poland": "PL", "romania": "RO",
    "vietnam": "VN", "nepal": "NP", "egypt": "EG", "morocco": "MA",
    "colombia": "CO", "venezuela": "VE", "portugal": "PT", "greece": "GR",
    "kenya": "KE", "ghana": "GH", "ethiopia": "ET", "afghanistan": "AF",
    "myanmar": "MM",
}

# ISO codes NewsAPI's top-headlines country param actually supports
NEWSAPI_COUNTRIES = {
    "AE", "AR", "AU", "BR", "CN", "CO", "DE", "EG", "ES", "FR", "GB", "GR",
    "ID", "IE", "IL", "IN", "IT", "JP", "KR", "MA", "MX", "NG", "NL", "NZ",
    "PH", "PL", "PT", "RO", "RU", "SA", "SE", "SG", "TR", "UA", "VE", "ZA",
}


def _strip_gnews_suffix(articles: list[dict]) -> list[dict]:
    """Google News titles end in ' - Publisher' — move it into source."""
    for a in articles:
        title = a.get("title", "")
        if " - " in title:
            head, _, pub = title.rpartition(" - ")
            if head and len(pub) < 60:
                a["title"] = head.strip()
                if pub.strip():
                    a["source"] = pub.strip()
    return articles


def google_news_country_rss(iso: str, category: str, n: int = 12) -> list[dict]:
    """Country edition when Google has one in English; otherwise the edition
    silently falls back to US news — callers should prefer this only for
    countries with real English editions, else use the search feed."""
    url = f"https://news.google.com/rss?hl=en-{iso}&gl={iso}&ceid={iso}:en"
    return _strip_gnews_suffix(fetch_rss(url, category, n=n))


# Countries with a real English-language Google News edition (Google's ceid
# list) — others silently serve the US edition, so they go through search.
GNEWS_EN_EDITIONS = {
    "AU", "CA", "ET", "GH", "GB", "IE", "IL", "IN", "ID", "KE", "MY",
    "NG", "NZ", "PK", "PH", "SG", "US", "ZA",
}


def google_news_search_rss(query: str, category: str, n: int = 3) -> list[dict]:
    from urllib.parse import quote
    url = f"https://news.google.com/rss/search?q={quote(query)}&hl=en"
    return _strip_gnews_suffix(fetch_rss(url, category, n=n))


def _build_topic_query(customer: dict) -> str:
    """Combine customer topics + industry into a NewsAPI keyword query string."""
    parts = []
    for t in customer.get("topics", []):
        if t in TOPIC_KEYWORD_MAP:
            parts.append(f"({TOPIC_KEYWORD_MAP[t]})")
    ind = customer.get("industry", "")
    if ind in INDUSTRY_KEYWORD_MAP:
        parts.append(f"({INDUSTRY_KEYWORD_MAP[ind]})")
    return " OR ".join(parts) if parts else ""


def _customer_topic_label(customer: dict) -> str:
    """Short display label for intersection section titles, e.g. 'DESIGN & MARKETS'."""
    labels = []
    ind = customer.get("industry", "")
    if ind:
        labels.append(ind.upper())
    topic_display = {
        "ai_tech": "TECH", "markets": "MARKETS", "global_business": "BUSINESS",
    }
    for t in customer.get("topics", []):
        if t in topic_display and topic_display[t] not in labels:
            labels.append(topic_display[t])
    return " & ".join(labels[:3]) if labels else ""


# ── S&P 100 FALLBACK ─────────────────────────────────────────────────────────

# S&P 100 fallback if Wikipedia is unreachable
SP100_FALLBACK = [
    "AAPL", "MSFT", "AMZN", "NVDA", "GOOGL", "META", "TSLA", "BRK-B", "JPM", "V",
    "UNH", "XOM", "LLY", "AVGO", "MA", "HD", "JNJ", "COST", "PG", "ABBV",
    "NFLX", "BAC", "MRK", "AMD", "ORCL", "CVX", "KO", "ADBE", "CSCO", "PEP",
    "WMT", "TMO", "MCD", "ACN", "DIS", "ABT", "DHR", "WFC", "LIN", "TXN",
    "PM", "IBM", "CRM", "QCOM", "GE", "CAT", "NOW", "INTU", "RTX", "AMGN",
    "GS", "MS", "HON", "SBUX", "T", "BMY", "BLK", "UPS", "AXP", "LOW",
    "BA", "ELV", "SYK", "PLD", "GILD", "DE", "MMC", "ISRG", "MDT", "ADP",
    "CI", "SO", "DUK", "CME", "MO", "REGN", "SPGI", "ZTS", "SCHW", "TGT",
    "USB", "ITW", "SHW", "ADI", "EOG", "MU", "KLAC", "LRCX", "PANW", "CRWD",
    "PLTR", "SMCI", "ARM", "DDOG", "ZS", "SNOW", "COIN", "UBER", "SQ", "HOOD",
]


# ── NEWS API HELPERS ──────────────────────────────────────────────────────────

def fetch_headlines(sources: str, api_key: str, page_size: int = 10) -> list[dict]:
    try:
        resp = requests.get(NEWSAPI_HEADLINES, params={
            "sources": sources, "pageSize": page_size, "apiKey": api_key,
        }, timeout=15)
        data = resp.json()
        if data.get("status") != "ok":
            print(f"  WARNING: {data.get('message', '')}", file=sys.stderr)
            return []
        return data.get("articles", [])
    except Exception as e:
        print(f"  WARNING: {e}", file=sys.stderr)
        return []


def fetch_everything(q: str, domains: str, api_key: str, from_date: str,
                     page_size: int = 10) -> list[dict]:
    try:
        resp = requests.get(NEWSAPI_EVERYTHING, params={
            "q": q, "domains": domains, "language": "en",
            "sortBy": "publishedAt", "from": from_date,
            "pageSize": page_size, "apiKey": api_key,
        }, timeout=15)
        data = resp.json()
        if data.get("status") != "ok":
            print(f"  WARNING: {data.get('message', '')}", file=sys.stderr)
            return []
        return data.get("articles", [])
    except Exception as e:
        print(f"  WARNING: {e}", file=sys.stderr)
        return []


def fetch_country_news(country_code: str, api_key: str, n: int = 8) -> list[dict]:
    """Fetch top headlines for any country via NewsAPI country parameter."""
    try:
        resp = requests.get(NEWSAPI_HEADLINES, params={
            "country": country_code, "pageSize": n, "apiKey": api_key,
        }, timeout=15)
        data = resp.json()
        if data.get("status") != "ok":
            print(f"  WARNING (country={country_code}): {data.get('message', '')}", file=sys.stderr)
            return []
        return data.get("articles", [])
    except Exception as e:
        print(f"  WARNING (country news {country_code}): {e}", file=sys.stderr)
        return []


def fetch_gnews_country(iso: str, category: str, n: int = 8) -> list[dict]:
    """GNews top headlines for a country — richer article text than RSS blurbs.
    Skipped silently when GNEWS_KEY is not set (free tier: 100 req/day)."""
    key = os.getenv("GNEWS_KEY")
    if not key:
        return []
    try:
        resp = requests.get("https://gnews.io/api/v4/top-headlines", params={
            "country": iso.lower(), "lang": "en", "max": n, "apikey": key,
        }, timeout=15)
        data = resp.json()
        out = []
        for a in data.get("articles", []):
            out.append({
                "url":          a.get("url", ""),
                "title":        a.get("title", ""),
                "description":  (a.get("content") or a.get("description") or "")[:1200],
                "image_url":    a.get("image", ""),
                "source":       (a.get("source") or {}).get("name", ""),
                "published_at": a.get("publishedAt", ""),
                "category":     category,
            })
        return out
    except Exception as e:
        print(f"  WARNING (GNews {iso}): {e}", file=sys.stderr)
        return []


def fetch_guardian(section: str, category: str, n: int = 6) -> list[dict]:
    """Guardian Open Platform — free full-text journalism, the richest digest
    input we have. Skipped silently when GUARDIAN_KEY is not set."""
    key = os.getenv("GUARDIAN_KEY")
    if not key:
        return []
    try:
        resp = requests.get("https://content.guardianapis.com/search", params={
            "section": section, "page-size": n, "order-by": "newest",
            "show-fields": "trailText,bodyText,thumbnail", "api-key": key,
        }, timeout=15)
        data = resp.json().get("response", {})
        out = []
        for r in data.get("results", []):
            f = r.get("fields") or {}
            body = re.sub(r"<[^>]+>", "", f.get("bodyText") or f.get("trailText") or "")
            out.append({
                "url":          r.get("webUrl", ""),
                "title":        r.get("webTitle", ""),
                "description":  body[:1500],
                "image_url":    f.get("thumbnail", ""),
                "source":       "The Guardian",
                "published_at": r.get("webPublicationDate", ""),
                "category":     category,
            })
        return out
    except Exception as e:
        print(f"  WARNING (Guardian {section}): {e}", file=sys.stderr)
        return []


def _strip_json_fences(text: str) -> str:
    text = text.strip()
    text = re.sub(r'^```(?:json)?\s*', '', text)
    text = re.sub(r'\s*```$', '', text)
    return text.strip()


def build_recreation_content(fun_list: list, customer: dict, claude_client) -> dict:
    """Use Claude to generate structured movie/series and podcast recommendations."""
    rec = {}
    media = [f for f in fun_list if f in MEDIA_FUN]
    if media:
        tone    = customer.get("tone", "conversational")
        persona = customer.get("persona", "")
        prompt  = (
            f"Generate exactly 4 personalized movie or series recommendations for a reader who enjoys "
            f"{', '.join(media)}. Tone: {tone}. Persona: {persona or 'not specified'}.\n\n"
            "Return a JSON array only (no markdown fences, no explanation):\n"
            '[{"title":"","type":"Movie|Series","genre":"","why_watch":"1 sentence max","where":"Netflix|Prime|Disney+|etc","rating":"e.g. 8.2/10"}]'
        )
        try:
            resp = claude_client.messages.create(
                model="claude-sonnet-4-6", max_tokens=600,
                messages=[{"role": "user", "content": prompt}],
            )
            rec["movies_series"] = json.loads(_strip_json_fences(resp.content[0].text))
            print(f"  [recreation] movies_series → {len(rec['movies_series'])} recs")
        except Exception as e:
            print(f"  WARNING (recreation movies): {e}", file=sys.stderr)

    if "Podcasts" in fun_list:
        topics  = customer.get("topics", [])
        ind     = customer.get("industry", "")
        prompt  = (
            f"Generate exactly 3 podcast recommendations for someone interested in {', '.join(topics)} "
            f"working in {ind or 'a professional role'}.\n\n"
            "Return a JSON array only (no markdown fences, no explanation):\n"
            '[{"name":"","topic":"","why_listen":"1 sentence max","episode":"a recent episode title or episode number"}]'
        )
        try:
            resp = claude_client.messages.create(
                model="claude-sonnet-4-6", max_tokens=400,
                messages=[{"role": "user", "content": prompt}],
            )
            rec["podcasts"] = json.loads(_strip_json_fences(resp.content[0].text))
            print(f"  [recreation] podcasts → {len(rec['podcasts'])} recs")
        except Exception as e:
            print(f"  WARNING (recreation podcasts): {e}", file=sys.stderr)

    return rec


def build_games_content(games: list, results: dict, claude_client) -> dict:
    """Claude-made puzzle content for the back page (only what the reader plays).
    Deterministic games (sudoku, scrambles…) are built in generate_pdf."""
    gc = {}
    headlines = []
    for arts in results.values():
        headlines += [a.get("title", "") for a in arts[:3] if a.get("title")]
    headlines = headlines[:24]

    if "news_quiz" in games and headlines:
        prompt = (
            "From these headlines from today's newspaper, write exactly 5 multiple-choice "
            "quiz questions a reader could answer after reading the paper:\n"
            + "\n".join(f"- {h}" for h in headlines) +
            "\n\nReturn a JSON array only (no markdown fences, no explanation):\n"
            '[{"question":"","options":["","",""],"answer":"a|b|c"}]'
        )
        try:
            resp = claude_client.messages.create(
                model="claude-sonnet-4-6", max_tokens=800,
                messages=[{"role": "user", "content": prompt}],
            )
            gc["news_quiz"] = json.loads(_strip_json_fences(resp.content[0].text))
            print(f"  [games] news_quiz → {len(gc['news_quiz'])} questions")
        except Exception as e:
            print(f"  WARNING (games news_quiz): {e}", file=sys.stderr)

    if "connections" in games:
        prompt = (
            "Create a Connections-style word puzzle: 16 words forming 4 hidden groups of 4 "
            "(each group shares a theme; make one group tricky). "
            "Return JSON only (no markdown fences):\n"
            '{"words":["16 words in shuffled order"],"groups":[{"theme":"","words":["","","",""]}]}'
        )
        try:
            resp = claude_client.messages.create(
                model="claude-sonnet-4-6", max_tokens=600,
                messages=[{"role": "user", "content": prompt}],
            )
            gc["connections"] = json.loads(_strip_json_fences(resp.content[0].text))
            print("  [games] connections → 16 words")
        except Exception as e:
            print(f"  WARNING (games connections): {e}", file=sys.stderr)

    if "riddles" in games:
        prompt = (
            "Write exactly 3 clever, family-friendly riddles with short answers. "
            "Return a JSON array only (no markdown fences):\n"
            '[{"riddle":"","answer":""}]'
        )
        try:
            resp = claude_client.messages.create(
                model="claude-sonnet-4-6", max_tokens=400,
                messages=[{"role": "user", "content": prompt}],
            )
            gc["riddles"] = json.loads(_strip_json_fences(resp.content[0].text))
            print(f"  [games] riddles → {len(gc['riddles'])}")
        except Exception as e:
            print(f"  WARNING (games riddles): {e}", file=sys.stderr)

    return gc


def check_and_fetch_occasion(special_dates: list, city: str, claude_client) -> dict | None:
    """If today ±1 day matches a special date, generate occasion content via Claude."""
    today = datetime.now()
    for entry in special_dates:
        raw_date = (entry.get("date") or "").strip()
        label    = (entry.get("label") or "").strip()
        if not raw_date or not label:
            continue
        for fmt in ("%b %d", "%B %d", "%m/%d", "%d %b", "%d %B"):
            try:
                parsed = datetime.strptime(f"{raw_date} {today.year}", f"{fmt} %Y")
                if abs((parsed - today).days) <= 1:
                    print(f"  [occasion] {label} on {raw_date} — generating content for {city}...")
                    prompt = (
                        f"Today is someone's {label} and they live in {city}.\n"
                        "Generate celebration content.\n\n"
                        "Return JSON only (no markdown fences):\n"
                        '{"opener":"warm 1-sentence congratulations",'
                        '"gifts":[{"idea":"","price":"e.g. $30-$80"}],'
                        '"activities":[{"name":"","description":"1 sentence"}]}\n\n'
                        "Include exactly 5 gifts and exactly 3 activities in the city."
                    )
                    resp = claude_client.messages.create(
                        model="claude-sonnet-4-6", max_tokens=700,
                        messages=[{"role": "user", "content": prompt}],
                    )
                    data = json.loads(_strip_json_fences(resp.content[0].text))
                    data["type"] = label
                    data["city"] = city
                    return data
            except (ValueError, json.JSONDecodeError):
                continue
    return None


def _extract_image_url(entry) -> str:
    """Pull the best image URL out of an RSS feed entry."""
    for mc in entry.get("media_content", []):
        if mc.get("url") and "image" in mc.get("type", "image"):
            return mc["url"]
    for mt in entry.get("media_thumbnail", []):
        if mt.get("url"):
            return mt["url"]
    for enc in entry.get("enclosures", []):
        if "image" in enc.get("type", ""):
            return enc.get("href") or enc.get("url", "")
    for link in entry.get("links", []):
        if "image" in link.get("type", ""):
            return link.get("href", "")
    return ""


def fetch_rss(url: str, category: str, n: int = 8) -> list[dict]:
    """Fetch and parse an RSS feed. Returns cleaned article dicts."""
    try:
        feed = feedparser.parse(url, request_headers=RSS_HEADERS)
        articles = []
        for entry in feed.entries[:n]:
            title    = (entry.get("title") or "").strip()
            raw_desc = entry.get("summary") or entry.get("description") or ""
            desc     = re.sub(r"<[^>]+>", "", raw_desc).strip()[:400]
            if not title or "[Removed]" in title:
                continue
            link = entry.get("link") or entry.get("id") or ""
            if not link:
                import hashlib
                link = f"rss:{hashlib.md5(title.encode()).hexdigest()[:12]}"
            articles.append({
                "title":        title,
                "description":  desc,
                "source":       feed.feed.get("title", ""),
                "url":          link,
                "published_at": entry.get("published", ""),
                "category":     category,
                "image_url":    _extract_image_url(entry),
            })
        return articles
    except Exception as e:
        print(f"  WARNING (RSS {url[:60]}): {e}", file=sys.stderr)
        return []


def clean(article: dict, category: str) -> dict:
    """Normalize a NewsAPI article dict."""
    src = article.get("source", {})
    return {
        "title":        (article.get("title") or "").strip(),
        "description":  (article.get("description") or article.get("content") or "")[:400].strip(),
        "source":       src.get("name", "") if isinstance(src, dict) else str(src),
        "url":          article.get("url", ""),
        "published_at": article.get("publishedAt", ""),
        "category":     category,
    }


# ── AI SUMMARY ────────────────────────────────────────────────────────────────

def summarize_for_opinion(article: dict, client: Anthropic) -> str:
    """2-sentence factual summary for the opinion page using Claude Sonnet."""
    try:
        msg = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=400,
            messages=[{
                "role": "user",
                "content": (
                    "Summarize this news story in 100-120 words of clear, factual "
                    "newspaper prose. No editorializing. Preserve the story's angle. "
                    "Plain prose only — no markdown, no headings, no asterisks.\n\n"
                    f"Title: {article['title']}\n"
                    f"Description: {article['description'][:300]}"
                )
            }]
        )
        return msg.content[0].text.strip()
    except Exception as e:
        print(f"  WARNING (opinion summary): {e}", file=sys.stderr)
        return article["description"][:200]


# Word targets per reading style: (lead lo-hi, secondary lo-hi).
# "headlines" readers want a headline and a super-brief gist — nothing more.
DIGEST_WORDS = {
    "detailed":  ((280, 320), (150, 180)),
    "mix":       ((230, 270), (110, 140)),
    "headlines": ((60, 90), (25, 40)),
}


def _digest_targets(depth: str, length: str) -> tuple:
    (l_lo, l_hi), (s_lo, s_hi) = DIGEST_WORDS.get(depth, DIGEST_WORDS["mix"])
    scale = {"more": 1.25, "balanced": 1.0, "fewer": 0.75}.get(length, 1.0)
    return (round(l_lo * scale), round(l_hi * scale),
            round(s_lo * scale), round(s_hi * scale))


def expand_digests(results: dict, client: Anthropic,
                   depth: str = "mix", length: str = "balanced",
                   section_depth: dict = None):
    """Expand RSS blurbs into newspaper-length digests (description_long).
    One batched Claude call per section; enabled via EXPAND_DIGESTS=1.
    Word targets follow the reader's depth/length preferences; a per-section
    Brief/Detailed override from the Composing Room blueprint wins."""
    section_depth = section_depth or {}
    for cat, articles in results.items():
        if not articles:
            continue
        cat_depth = section_depth.get(cat, depth)
        if cat_depth == "brief":
            cat_depth = "headlines"
        l_lo, l_hi, s_lo, s_hi = _digest_targets(cat_depth, length)
        listing = "\n\n".join(
            f"[{i}] TITLE: {a['title']}\nSUMMARY: {a.get('description', '')[:400]}"
            for i, a in enumerate(articles)
        )
        prompt = (
            "You are a newswire desk editor. For each numbered story below, write a "
            f"newspaper digest. Story [0] gets {l_lo}-{l_hi} words; every other story gets "
            f"{s_lo}-{s_hi} words. Base each digest strictly on the given title and summary, "
            "plus only widely-established background context. Never invent quotes, "
            "figures, dates, or events not implied by the material. Plain factual "
            "newspaper prose, no headlines, no editorializing.\n\n"
            f"{listing}\n\n"
            "Return a JSON array only (no markdown fences): "
            '[{"i": 0, "digest": "..."}, ...] — one entry per story, same order.'
        )
        try:
            msg = client.messages.create(
                model="claude-sonnet-4-6", max_tokens=8000,
                messages=[{"role": "user", "content": prompt}],
            )
            data = json.loads(_strip_json_fences(msg.content[0].text))
            for entry in data:
                idx = entry.get("i")
                digest = (entry.get("digest") or "").strip()
                if isinstance(idx, int) and 0 <= idx < len(articles) and digest:
                    articles[idx]["description_long"] = digest
            print(f"  [digests] {cat}: {len(data)} expanded")
        except Exception as e:
            print(f"  WARNING (digests {cat}): {e}", file=sys.stderr)
        time.sleep(0.3)


# ── MARKET DATA ───────────────────────────────────────────────────────────────

def fetch_market_data() -> dict:
    """Live index prices + S&P 500 top gainers + S&P 600 small-cap dramatic movers."""
    print("Fetching market data (yfinance)...")
    today = datetime.now()

    # If we're on the 1st, look at previous month's performance
    if today.day == 1:
        prev = today.replace(day=1) - timedelta(days=1)
        month_start = prev.replace(day=1)
    else:
        month_start = today.replace(day=1)

    qtr_month = ((today.month - 1) // 3) * 3 + 1
    qtr_start = datetime(today.year, qtr_month, 1)
    fetch_end  = (today + timedelta(days=1)).strftime("%Y-%m-%d")

    # ── Live indices ──
    indices_cfg = [
        ("S&P 500",       "^GSPC"),
        ("TSX Composite", "^GSPTSE"),
        ("Sensex",        "^BSESN"),
        ("Bitcoin",       "BTC-USD"),
        ("Ethereum",      "ETH-USD"),
    ]
    indices = []
    history: dict[str, list] = {}  # 30-day closes per index, for the print charts
    for name, sym in indices_cfg:
        try:
            hist = yf.Ticker(sym).history(period="1mo")
            if len(hist) >= 2:
                prev_close = float(hist["Close"].iloc[-2])
                curr       = float(hist["Close"].iloc[-1])
                indices.append({
                    "name":       name,
                    "symbol":     sym,
                    "price":      round(curr, 2),
                    "change_pct": round((curr - prev_close) / prev_close * 100, 2),
                })
                history[name] = [
                    [d.strftime("%Y-%m-%d"), round(float(c), 2)]
                    for d, c in hist["Close"].items()
                ]
                print(f"  [{sym}] {curr:,.2f}")
        except Exception as e:
            print(f"  WARNING [{sym}]: {e}", file=sys.stderr)

    # ── Monthly top gainers (S&P 500) + small-cap movers (S&P 600) ──
    gainers          = []
    small_cap_movers = []
    try:
        wiki_hdrs = {"User-Agent": "Mozilla/5.0 (compatible; BrewingAffairs/1.0)"}

        # S&P 500 — large-cap universe for top gainers table
        try:
            r500 = requests.get(
                "https://en.wikipedia.org/wiki/List_of_S%26P_500_companies",
                headers=wiki_hdrs, timeout=15,
            )
            tickers_500 = (
                pd.read_html(StringIO(r500.text))[0]["Symbol"]
                .str.replace(".", "-", regex=False).tolist()
            )
            print(f"  [S&P 500] {len(tickers_500)} tickers")
        except Exception:
            tickers_500 = SP100_FALLBACK
            print(f"  [S&P 500 fallback: {len(tickers_500)} tickers]", file=sys.stderr)

        # S&P 600 — true small-cap universe for small-cap watch table
        tickers_600: list[str] = []
        try:
            r600 = requests.get(
                "https://en.wikipedia.org/wiki/List_of_S%26P_600_companies",
                headers=wiki_hdrs, timeout=15,
            )
            tickers_600 = (
                pd.read_html(StringIO(r600.text))[0]["Symbol"]
                .str.replace(".", "-", regex=False).tolist()
            )
            print(f"  [S&P 600] {len(tickers_600)} small-cap tickers")
        except Exception as e:
            print(f"  [S&P 600 unavailable: {e}]", file=sys.stderr)

        all_tickers  = list(set(tickers_500 + tickers_600))
        smallcap_set = set(tickers_600)
        print(f"  [combined universe] {len(all_tickers)} unique tickers — downloading ~30s...")

        raw = yf.download(
            all_tickers,
            start=qtr_start.strftime("%Y-%m-%d"),
            end=fetch_end,
            progress=False,
            auto_adjust=True,
        )

        # Handle both single-level and multi-level column formats
        if isinstance(raw.columns, pd.MultiIndex):
            close = raw["Close"] if "Close" in raw.columns.get_level_values(0) else raw.iloc[:, raw.columns.get_level_values(1) == "Close"]
        elif "Close" in raw.columns:
            close = raw["Close"]
        else:
            close = raw

        if not close.empty and len(close) >= 2:
            month_rows = close[close.index >= pd.Timestamp(month_start)]
            if len(month_rows) >= 1:
                month_open = month_rows.iloc[0]
                qtr_open   = close.iloc[0]
                current    = close.iloc[-1]

                month_pct = ((current - month_open) / month_open * 100).dropna()
                qtr_pct   = ((current - qtr_open)   / qtr_open   * 100).dropna()

                for ticker, mpct in month_pct.nlargest(15).items():
                    mpct_f = float(mpct)
                    if mpct_f > 5:  # only meaningful gainers
                        gainers.append({
                            "ticker":    str(ticker),
                            "month_pct": round(mpct_f, 1),
                            "qtr_pct":   round(float(qtr_pct.get(ticker, 0)), 1),
                        })
        print(f"  [top gainers] {len(gainers)} stocks with >5% monthly gain")

        # ── Small-cap dramatic movers (S&P 600 stocks, started under $30) ──
        # These are the "story stocks" worth a brief explanation
        dramatic = month_pct[month_pct > 20].sort_values(ascending=False)
        print(f"  [scanning {len(dramatic)} S&P 600 candidates with >20% monthly gain...]")
        for ticker in dramatic.index:
            if str(ticker) not in smallcap_set:
                continue  # S&P 600 membership confirms genuine small-cap
            try:
                start_price = float(month_open[ticker])
                curr_price  = float(current[ticker])
            except (KeyError, TypeError, ValueError):
                continue
            if start_price <= 0 or start_price >= 30:
                continue  # only stocks that started cheap (the dramatic moves)
            mpct_f = float(month_pct[ticker])
            # Fetch top news headline as the "why"
            explanation = ""
            try:
                news_items = yf.Ticker(str(ticker)).news
                if news_items:
                    explanation = (news_items[0].get("title") or "")[:150]
            except Exception:
                pass
            small_cap_movers.append({
                "ticker":        str(ticker),
                "start_price":   round(start_price, 2),
                "current_price": round(curr_price, 2),
                "month_pct":     round(mpct_f, 1),
                "explanation":   explanation,
            })
            print(f"  [small-cap] {ticker}: ${start_price:.2f} → ${curr_price:.2f} (+{mpct_f:.0f}%)")
            if len(small_cap_movers) >= 8:
                break

    except Exception as e:
        print(f"  WARNING (top gainers): {e}", file=sys.stderr)

    return {
        "indices":          indices,
        "top_gainers":      gainers[:12],
        "small_cap_movers": small_cap_movers,
        "history":          history,   # 30-day closes per index → print charts
        "as_of":            today.strftime("%Y-%m-%d"),
        "month":            today.strftime("%B %Y"),
    }


# ── MAIN ──────────────────────────────────────────────────────────────────────

def main(customer=None):
    if customer is None and len(sys.argv) > 1:
        _p = Path(sys.argv[1])
        if _p.exists():
            customer = json.loads(_p.read_text())

    TMP_DIR.mkdir(exist_ok=True)
    api_key = os.getenv("NEWSAPI_KEY")
    if not api_key:
        print("ERROR: NEWSAPI_KEY not set in .env", file=sys.stderr)
        sys.exit(1)

    anthropic_key = os.getenv("ANTHROPIC_API_KEY")
    claude = Anthropic(api_key=anthropic_key) if anthropic_key else None

    topic_q     = _build_topic_query(customer) if customer else ""
    topic_label = _customer_topic_label(customer) if customer else ""
    if topic_q:
        print(f"Personalization active: {topic_label}")

    from_date = (datetime.now(timezone.utc) - timedelta(days=2)).strftime("%Y-%m-%d")
    seen: set[str] = set()
    results: dict[str, list[dict]] = {
        "canada": [], "toronto": [], "united_states": [],
        "india": [], "hyderabad": [],
        "markets": [], "ai_tech": [], "global_business": [],
        "sports_entertainment": [],
    }

    def add(articles: list[dict], category: str) -> int:
        added = 0
        for a in articles:
            url   = a.get("url", "")
            title = a.get("title", "")
            if not (url and url not in seen and title and "[Removed]" not in title):
                continue
            # Skip violent crime content per user preference
            text = (title + " " + (a.get("description") or "")).lower()
            if any(kw in text for kw in VIOLENCE_FILTER):
                continue
            seen.add(url)
            if "publishedAt" in a:
                results[category].append(clean(a, category))
            else:
                results[category].append({**a, "category": category})
            added += 1
        return added

    # ── CANADA ────────────────────────────────────────────────────────────────
    print("Fetching Canada news...")
    for url in [
        "https://www.cbc.ca/cmlink/rss-topstories",
        "https://nationalpost.com/feed",
        "https://financialpost.com/feed",
    ]:
        n = add(fetch_rss(url, "canada", n=8), "canada")
        print(f"  [RSS {url[8:55]}] → {n}")
        time.sleep(0.3)
    if topic_q:
        canada_q = f"({topic_q}) AND (Canada OR Canadian)"
        n = add(fetch_everything(canada_q, "nationalpost.com,financialpost.com,cbc.ca,theglobeandmail.com", api_key, from_date), "canada")
        if n: print(f"  [NewsAPI intersection canada] → {n}")
        time.sleep(0.8)
    else:
        for sources in ["cbc-news,the-globe-and-mail", "financial-post"]:
            n = add(fetch_headlines(sources, api_key), "canada")
            if n: print(f"  [NewsAPI {sources}] → {n}")
            time.sleep(0.5)

    # ── TORONTO ───────────────────────────────────────────────────────────────
    print("Fetching Toronto news...")
    for url in [
        "https://globalnews.ca/toronto/feed/",
        "https://www.thestar.com/news/gta.rss",
    ]:
        n = add(fetch_rss(url, "toronto", n=9), "toronto")
        print(f"  [RSS {url[8:55]}] → {n}")
        time.sleep(0.3)
    toronto_domains = "thestar.com,cp24.com,torontosun.com,globalnews.ca"
    if topic_q:
        toronto_q = f"({topic_q}) AND (Toronto OR Ontario OR GTA)"
        n = add(fetch_everything(toronto_q, toronto_domains, api_key, from_date), "toronto")
        print(f"  [NewsAPI intersection toronto] → {n}")
        time.sleep(0.8)
    else:
        for q in [
            "Toronto OR GTA OR Ontario local news",
            "Toronto TTC OR Toronto housing OR Toronto city hall",
        ]:
            n = add(fetch_everything(q, toronto_domains, api_key, from_date), "toronto")
            print(f"  [NewsAPI {q[:50]}] → {n}")
            time.sleep(0.8)

    # ── UNITED STATES ─────────────────────────────────────────────────────────
    print("Fetching United States news...")
    for url in [
        "https://feeds.apnews.com/rss/apf-topnews",
        "https://feeds.npr.org/1001/rss.xml",
        "https://feeds.bbci.co.uk/news/world/us_and_canada/rss.xml",
        "https://feeds.reuters.com/reuters/topNews",
    ]:
        n = add(fetch_rss(url, "united_states", n=6), "united_states")
        print(f"  [RSS {url[8:55]}] → {n}")
        time.sleep(0.3)
    # NewsAPI supplement if quota available
    for sources in ["associated-press,cnn", "the-washington-post,the-new-york-times"]:
        n = add(fetch_headlines(sources, api_key), "united_states")
        if n: print(f"  [NewsAPI {sources}] → {n}")
        time.sleep(0.5)

    # ── INDIA ─────────────────────────────────────────────────────────────────
    print("Fetching India news...")
    for url in [
        "https://timesofindia.indiatimes.com/rssfeedstopstories.cms",
        "https://feeds.feedburner.com/ndtvnews-top-stories",
        "https://www.thehindu.com/news/national/?service=rss",
    ]:
        n = add(fetch_rss(url, "india", n=8), "india")
        print(f"  [RSS {url[8:55]}] → {n}")
        time.sleep(0.3)
    india_domains = "thehindu.com,ndtv.com,reuters.com,bbc.com,economictimes.indiatimes.com"
    if topic_q:
        india_q = f"({topic_q}) AND (India OR Indian)"
        n = add(fetch_everything(india_q, india_domains, api_key, from_date), "india")
        print(f"  [NewsAPI intersection india] → {n}")
        time.sleep(0.8)
    else:
        for q in [
            "India economy OR Indian government OR Modi OR Indian politics",
            "India business OR Indian startup OR Indian market OR Sensex",
        ]:
            n = add(fetch_everything(q, india_domains, api_key, from_date), "india")
            print(f"  [NewsAPI {q[:50]}] → {n}")
            time.sleep(0.8)

    # ── HYDERABAD ─────────────────────────────────────────────────────────────
    print("Fetching Hyderabad news...")
    for url in [
        "https://www.thehindu.com/news/cities/Hyderabad/?service=rss",
        "https://telanganatoday.com/telangana/feed",
        "https://www.thehansindia.com/rss.xml",
    ]:
        n = add(fetch_rss(url, "hyderabad", n=8), "hyderabad")
        print(f"  [RSS {url[8:55]}] → {n}")
        time.sleep(0.3)
    hyd_domains = "thehindu.com,ndtv.com,reuters.com,bbc.com,economictimes.indiatimes.com"
    if topic_q:
        hyd_q = f"({topic_q}) AND (Hyderabad OR Telangana OR Bengaluru OR Bangalore)"
        n = add(fetch_everything(hyd_q, hyd_domains, api_key, from_date), "hyderabad")
        print(f"  [NewsAPI intersection hyderabad] → {n}")
        time.sleep(0.8)
    else:
        for q in ["Hyderabad", "Telangana OR Hyderabad tech OR Hyderabad startup"]:
            n = add(fetch_everything(q, hyd_domains, api_key, from_date), "hyderabad")
            print(f"  [NewsAPI {q[:50]}] → {n}")
            time.sleep(0.8)
    if not results["hyderabad"]:
        print("  [fallback: filtering India articles for Hyderabad/Telangana]")
        for art in results["india"]:
            if any(kw in (art["title"] + art["description"]).lower()
                   for kw in ["hyderabad", "telangana"]):
                results["hyderabad"].append({**art, "category": "hyderabad"})

    # ── MARKETS & INVESTMENTS ─────────────────────────────────────────────────
    print("Fetching Markets news...")
    for url in [
        "https://feeds.bbci.co.uk/news/business/rss.xml",
        "https://feeds.apnews.com/rss/apf-business",
        "https://financialpost.com/feed",
        "https://www.cnbc.com/id/10000664/device/rss/rss.html",
        "https://feeds.reuters.com/reuters/businessNews",
    ]:
        n = add(fetch_rss(url, "markets", n=6), "markets")
        print(f"  [RSS {url[8:55]}] → {n}")
        time.sleep(0.3)
    # NewsAPI supplement if quota available
    markets_domains = "reuters.com,bloomberg.com,financialpost.com,bbc.com,coindesk.com"
    for q in [
        "TSX OR S&P 500 OR stock market OR interest rate OR Federal Reserve",
        "Bitcoin OR Ethereum OR crypto OR cryptocurrency OR blockchain",
    ]:
        n = add(fetch_everything(q, markets_domains, api_key, from_date), "markets")
        if n: print(f"  [NewsAPI {q[:50]}] → {n}")
        time.sleep(0.5)

    # ── AI & TECHNOLOGY + STARTUPS / VC ───────────────────────────────────────
    print("Fetching AI & Tech + Startup/VC news...")
    n = add(fetch_guardian("technology", "ai_tech"), "ai_tech")
    if n: print(f"  [Guardian technology] → {n}")
    for url in [
        "https://techcrunch.com/feed/",
        "https://www.theverge.com/rss/index.xml",
        "https://www.wired.com/feed/rss",
        "https://feeds.feedburner.com/venturebeat/SZYF",
        "https://feeds.arstechnica.com/arstechnica/index",
    ]:
        n = add(fetch_rss(url, "ai_tech", n=5), "ai_tech")
        print(f"  [RSS {url[8:55]}] → {n}")
        time.sleep(0.3)
    # NewsAPI supplement if quota available
    ai_domains = "techcrunch.com,wired.com,theverge.com,bbc.com,reuters.com,bloomberg.com,venturebeat.com"
    for q in [
        "OpenAI OR Anthropic OR Google DeepMind OR artificial intelligence",
        "venture capital OR Series A OR Series B OR startup funding OR unicorn",
    ]:
        n = add(fetch_everything(q, ai_domains, api_key, from_date), "ai_tech")
        if n: print(f"  [NewsAPI {q[:50]}] → {n}")
        time.sleep(0.5)

    # ── GLOBAL BUSINESS ───────────────────────────────────────────────────────
    print("Fetching Global Business news...")
    n = add(fetch_guardian("world", "global_business"), "global_business")
    if n: print(f"  [Guardian world] → {n}")
    for url in [
        "https://api.axios.com/feed/",
        "https://feeds.bbci.co.uk/news/world/rss.xml",
        "https://feeds.apnews.com/rss/apf-intlnews",
        "https://www.theguardian.com/world/rss",
    ]:
        n = add(fetch_rss(url, "global_business", n=6), "global_business")
        print(f"  [RSS {url[8:55]}] → {n}")
        time.sleep(0.3)
    # NewsAPI supplement if quota available
    for sources in ["associated-press,bbc-news", "financial-post"]:
        n = add(fetch_headlines(sources, api_key), "global_business")
        if n: print(f"  [NewsAPI {sources}] → {n}")
        time.sleep(0.5)

    # ── SPORTS & ENTERTAINMENT — Cricket / EPL / NBA ──────────────────────────
    print("Fetching Sports & Entertainment news (Cricket · EPL · NBA)...")
    for url in [
        "http://feeds.bbci.co.uk/sport/cricket/rss.xml",
        "http://feeds.bbci.co.uk/sport/football/rss.xml",
        "https://www.theguardian.com/sport/cricket/rss",
        "https://www.theguardian.com/football/rss",
        "https://www.theguardian.com/sport/nba/rss",
    ]:
        n = add(fetch_rss(url, "sports_entertainment", n=5), "sports_entertainment")
        print(f"  [RSS {url[20:60]}] → {n}")
        time.sleep(0.3)
    # NewsAPI fallback if RSS is sparse
    if len(results["sports_entertainment"]) < 5:
        n = add(fetch_headlines("bbc-sport,espn", api_key, page_size=5),
                "sports_entertainment")
        print(f"  [NewsAPI bbc-sport,espn fallback] → {n}")
        time.sleep(0.8)

    # ── EXTRA COUNTRIES the customer selected (beyond canada/us/india) ────────
    extra_countries = [
        c for c in (customer.get("countries", []) if customer else [])
        if c in COUNTRY_CODES
    ]
    for slug in extra_countries:
        iso = COUNTRY_CODES[slug]
        results.setdefault(slug, [])
        print(f"Fetching {slug.replace('_', ' ').title()} news...")
        if iso in NEWSAPI_COUNTRIES:
            n = add(fetch_country_news(iso.lower(), api_key, n=12), slug)
            print(f"  [NewsAPI country={iso}] → {n}")
            time.sleep(0.5)
        if len(results[slug]) < 4:  # richer text than RSS, when a key is set
            n = add(fetch_gnews_country(iso, slug), slug)
            if n: print(f"  [GNews country={iso}] → {n}")
        if len(results[slug]) < 4:  # NewsAPI unsupported, thin, or quota-dead
            if iso in GNEWS_EN_EDITIONS:
                n = add(google_news_country_rss(iso, slug), slug)
                print(f"  [Google News edition {iso}] → {n}")
            else:  # no English edition — search coverage ABOUT the country
                name = slug.replace("_", " ").title()
                n = add(google_news_search_rss(f'"{name}"', slug, n=12), slug)
                print(f"  [Google News search {name}] → {n}")
            time.sleep(0.3)

    # ── PEOPLE & COMPANIES THE CUSTOMER FOLLOWS ───────────────────────────────
    follows = (customer.get("follows", []) if customer else [])[:5]
    if follows:
        results.setdefault("following", [])
        print("Fetching followed people & companies...")
        for term in follows:
            n = add(google_news_search_rss(term, "following", n=3), "following")
            print(f"  [{term}] → {n}")
            time.sleep(0.3)

    # Cap each category at 14 articles (broadsheet layout needs the copy)
    for cat in results:
        results[cat] = results[cat][:14]

    # Expand RSS blurbs into newspaper-length digests (EXPAND_DIGESTS=1)
    if claude and os.getenv("EXPAND_DIGESTS"):
        depth  = (customer or {}).get("depth", "mix")
        length = (customer or {}).get("length", "balanced")
        print(f"\nExpanding article digests (Claude, {depth}/{length})...")
        expand_digests(results, claude, depth=depth, length=length,
                       section_depth=(customer or {}).get("section_depth"))

    # ── OPINION — Left / Center / Right ───────────────────────────────────────
    print("Fetching Opinion perspectives (Left / Center / Right)...")
    opinion: dict[str, dict | None] = {"left": None, "center": None, "right": None}
    opinion_rss = {
        "left":   [
            "https://www.theguardian.com/commentisfree/rss",
            "https://feeds.washingtonpost.com/rss/opinions",
        ],
        "center": [
            "https://feeds.bbci.co.uk/news/rss.xml",
            "https://feeds.apnews.com/rss/apf-topnews",
            "https://www.cbc.ca/cmlink/rss-topstories",
        ],
        "right":  [
            "https://nationalpost.com/category/opinion/feed",
            "https://nationalpost.com/feed",
            "https://financialpost.com/feed",
            "https://www.theglobeandmail.com/arc/outboundfeeds/rss/category/opinion/",
            "https://feeds.bbci.co.uk/news/business/rss.xml",
        ],
    }
    opinion_newsapi = {
        "left":   "the-guardian,the-washington-post",
        "center": "associated-press,cbc-news,bbc-news",
        "right":  "national-post,financial-post",
    }
    for lean, rss_urls in opinion_rss.items():
        for url in rss_urls:
            if opinion[lean]:
                break
            for art in fetch_rss(url, "opinion", n=5):
                title = art.get("title", "")
                text = (title + " " + art.get("description", "")).lower()
                if title and "[Removed]" not in title and not any(kw in text for kw in VIOLENCE_FILTER):
                    art["lean"] = lean
                    art["ai_summary"] = (
                        summarize_for_opinion(art, claude) if claude
                        else art["description"][:200]
                    )
                    opinion[lean] = art
                    break
            time.sleep(0.3)
        # NewsAPI fallback if RSS didn't find anything
        if not opinion[lean]:
            raw = fetch_headlines(opinion_newsapi[lean], api_key, page_size=5)
            for a in raw:
                title = a.get("title", "")
                if title and "[Removed]" not in title:
                    article = clean(a, "opinion")
                    article["lean"] = lean
                    article["ai_summary"] = (
                        summarize_for_opinion(article, claude) if claude
                        else article["description"][:200]
                    )
                    opinion[lean] = article
                    break
            time.sleep(0.5)
        found = "found" if opinion[lean] else "not found"
        print(f"  [{lean}] → {found}")

    # ── MARKET DATA ───────────────────────────────────────────────────────────
    market_data = fetch_market_data()

    # ── EXTRAS (weather / fx / scores — free APIs, degrade to nothing) ────────
    try:
        from fetch_extras import build_extras
        extras = build_extras(customer)
    except Exception as e:
        print(f"Extras skipped: {e}")
        extras = {}

    # ── SUMMARY ───────────────────────────────────────────────────────────────
    total = sum(len(v) for v in results.values())
    print(f"\nTotal articles: {total}")
    for cat, arts in results.items():
        print(f"  {cat}: {len(arts)}")
    print(f"  opinion: {sum(1 for v in opinion.values() if v)}/3 perspectives")
    print(f"  indices: {len(market_data.get('indices', []))}")
    print(f"  top gainers: {len(market_data.get('top_gainers', []))}")
    print(f"  small-cap movers: {len(market_data.get('small_cap_movers', []))}")

    output = {
        "fetched_at":  datetime.now(timezone.utc).isoformat(),
        "articles":    results,
        "opinion":     opinion,
        "market_data": market_data,
        "extras":      extras,
    }

    # ── PERSONALIZED ADDITIONS ────────────────────────────────────────────────
    if customer and topic_label:
        output["section_titles"] = {
            "canada":    f"CANADA  ·  {topic_label}",
            "toronto":   f"TORONTO  ·  {topic_label}",
            "india":     f"INDIA  ·  {topic_label}",
            "hyderabad": f"HYDERABAD  ·  {topic_label}",
        }

    if customer and claude:
        fun_list = customer.get("fun", [])
        if any(f in MEDIA_FUN or f == "Podcasts" for f in fun_list):
            print("\nBuilding recreation content (Claude)...")
            output["recreation"] = build_recreation_content(fun_list, customer, claude)

        ai_games = [g for g in customer.get("games", [])
                    if g in ("news_quiz", "connections", "riddles")]
        if ai_games:
            print("\nBuilding games content (Claude)...")
            output["games_content"] = build_games_content(ai_games, results, claude)

        special_dates = customer.get("special_dates", [])
        if special_dates:
            cities   = customer.get("cities", [])
            city_str = cities[0].replace("_", " ").title() if cities else "your city"
            print("\nChecking special occasions...")
            occasion = check_and_fetch_occasion(special_dates, city_str, claude)
            if occasion:
                output["occasion"] = occasion
                print(f"  [occasion] '{occasion['type']}' section added for {city_str}")

    path = TMP_DIR / "news_data.json"
    path.write_text(json.dumps(output, indent=2))
    print(f"\nSaved → {path}")


if __name__ == "__main__":
    main()
