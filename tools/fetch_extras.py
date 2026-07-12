"""
Extras for brewing.affairs: weather, exchange rates, sports scores.
All free / keyless APIs (CricketData optional) — every block degrades to
nothing when a call fails, so the paper always prints.

  weather     Open-Meteo (geocoding + forecast, no key)
  fx / fx_history  Frankfurter (ECB rates, no key)
  scores      TheSportsDB free tier (football) + CricketData.org (CRICKETDATA_KEY)

Called from fetch_news.main() → "extras" key in .tmp/news_data.json.
Per-date cache in .tmp/extras_cache_{date}.json keyed by the request
signature, so the daily run's N subscribers reuse identical fetches.
"""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timedelta
from pathlib import Path

import requests

TMP_DIR = Path(".tmp")
TIMEOUT = 8

# ── weather (Open-Meteo) ──────────────────────────────────────────────────────

WMO_DESC = {
    0: "Clear", 1: "Mostly clear", 2: "Partly cloudy", 3: "Overcast",
    45: "Fog", 48: "Fog", 51: "Drizzle", 53: "Drizzle", 55: "Drizzle",
    61: "Light rain", 63: "Rain", 65: "Heavy rain", 66: "Freezing rain",
    67: "Freezing rain", 71: "Light snow", 73: "Snow", 75: "Heavy snow",
    77: "Snow grains", 80: "Showers", 81: "Showers", 82: "Heavy showers",
    85: "Snow showers", 86: "Snow showers", 95: "Thunderstorm",
    96: "Thunderstorm", 99: "Thunderstorm",
}


def fetch_weather(cities: list[str]) -> list[dict]:
    out = []
    for city in cities[:4]:
        try:
            geo = requests.get(
                "https://geocoding-api.open-meteo.com/v1/search",
                params={"name": city, "count": 1}, timeout=TIMEOUT,
            ).json().get("results") or []
            if not geo:
                continue
            fc = requests.get(
                "https://api.open-meteo.com/v1/forecast",
                params={
                    "latitude": geo[0]["latitude"], "longitude": geo[0]["longitude"],
                    "current": "temperature_2m,weather_code",
                    "daily": "temperature_2m_max,temperature_2m_min",
                    "forecast_days": 1, "timezone": "auto",
                }, timeout=TIMEOUT,
            ).json()
            cur, daily = fc.get("current", {}), fc.get("daily", {})
            out.append({
                "city":   city.replace("_", " ").title(),
                "temp_c": float(cur.get("temperature_2m", 0)),
                "desc":   WMO_DESC.get(cur.get("weather_code"), "—"),
                "hi":     float((daily.get("temperature_2m_max") or [0])[0]),
                "lo":     float((daily.get("temperature_2m_min") or [0])[0]),
            })
        except Exception as e:
            print(f"  [weather {city}] skipped: {e}")
    return out


# ── exchange rates (Frankfurter / ECB) ────────────────────────────────────────

COUNTRY_CURRENCY = {
    "canada": "CAD", "united_states": "USD", "india": "INR", "uk": "GBP",
    "germany": "EUR", "france": "EUR", "italy": "EUR", "spain": "EUR",
    "netherlands": "EUR", "ireland": "EUR", "australia": "AUD", "japan": "JPY",
    "china": "CNY", "singapore": "SGD", "south_korea": "KRW", "mexico": "MXN",
    "brazil": "BRL", "south_africa": "ZAR", "sweden": "SEK", "turkey": "TRY",
    "new_zealand": "NZD", "philippines": "PHP", "indonesia": "IDR",
    "israel": "ILS", "poland": "PLN", "switzerland": "CHF",
}


def _currency_pairs(countries: list[str]) -> list[tuple[str, str]]:
    """Base = first country's currency (the reader's home); quote = the rest."""
    curr = [COUNTRY_CURRENCY[c] for c in countries if c in COUNTRY_CURRENCY]
    seen, ordered = set(), []
    for c in curr:
        if c not in seen:
            seen.add(c)
            ordered.append(c)
    if not ordered:
        return []
    base = ordered[0]
    quotes = ordered[1:] or (["USD"] if base != "USD" else ["EUR"])
    return [(base, q) for q in quotes if q != base][:4]


def fetch_fx(countries: list[str], with_history: bool = False) -> tuple[list, list]:
    rates, history = [], []
    for base, quote in _currency_pairs(countries):
        pair = f"{base}→{quote}"
        try:
            r = requests.get(
                f"https://api.frankfurter.dev/v1/latest",
                params={"base": base, "symbols": quote}, timeout=TIMEOUT,
            ).json()
            rate = r.get("rates", {}).get(quote)
            if rate:
                rates.append({"pair": pair, "rate": float(rate)})
        except Exception as e:
            print(f"  [fx {pair}] skipped: {e}")
            continue
        if with_history and len(history) < 2:
            try:
                start = datetime.now().date() - timedelta(days=30)
                r = requests.get(
                    f"https://api.frankfurter.dev/v1/{start}..",
                    params={"base": base, "symbols": quote}, timeout=TIMEOUT,
                ).json()
                # [[date, value], ...] — the shape generate_pdf's _line_chart plots
                series = [[d, v[quote]] for d, v in sorted((r.get("rates") or {}).items())
                          if quote in v]
                if len(series) >= 2:
                    history.append({"pair": pair, "series": series})
            except Exception as e:
                print(f"  [fx history {pair}] skipped: {e}")
    return rates, history


# ── sports scores ─────────────────────────────────────────────────────────────

def fetch_scores(fun: list[str]) -> dict:
    scores: dict[str, list] = {}
    fun_set = {f.lower() for f in fun}

    # football via TheSportsDB free tier (EPL last results)
    if fun_set & {"soccer", "football", "sports"}:
        try:
            r = requests.get(
                "https://www.thesportsdb.com/api/v1/json/3/eventspastleague.php",
                params={"id": 4328}, timeout=TIMEOUT,
            ).json()
            events = (r.get("events") or [])[:5]
            rows = [{
                "match":  f"{e['strHomeTeam']} {e.get('intHomeScore', '')} – "
                          f"{e.get('intAwayScore', '')} {e['strAwayTeam']}",
                "league": e.get("strLeague", ""),
                "status": e.get("dateEvent", ""),
            } for e in events if e.get("strHomeTeam")]
            if rows:
                scores["football"] = rows
        except Exception as e:
            print(f"  [scores football] skipped: {e}")

    # cricket via CricketData.org (optional key)
    key = os.getenv("CRICKETDATA_KEY")
    if "cricket" in fun_set and key:
        try:
            r = requests.get(
                "https://api.cricapi.com/v1/currentMatches",
                params={"apikey": key, "offset": 0}, timeout=TIMEOUT,
            ).json()
            rows = [{
                "match":  m.get("name", ""),
                "league": m.get("matchType", "").upper(),
                "status": m.get("status", ""),
            } for m in (r.get("data") or [])[:5] if m.get("name")]
            if rows:
                scores["cricket"] = rows
        except Exception as e:
            print(f"  [scores cricket] skipped: {e}")
    return scores


# ── entry point with per-date cache ───────────────────────────────────────────

def build_extras(customer: dict | None) -> dict:
    """Everything for the almanac panel, FX charts and the scoreboard."""
    customer = customer or {}
    cities    = customer.get("cities", [])
    countries = customer.get("countries", [])
    fun       = customer.get("fun", [])
    with_hist = customer.get("visuals") == "more"

    sig = hashlib.sha1(json.dumps(
        [sorted(cities), countries[:1] + sorted(countries[1:]), sorted(fun), with_hist]
    ).encode()).hexdigest()[:12]
    cache_file = TMP_DIR / f"extras_cache_{datetime.now():%Y-%m-%d}.json"
    cache = {}
    if cache_file.exists():
        try:
            cache = json.loads(cache_file.read_text())
        except Exception:
            cache = {}
    if sig in cache:
        print("Extras: per-date cache hit")
        return cache[sig]

    print("Fetching extras (weather / fx / scores)...")
    fx, fx_history = fetch_fx(countries, with_history=with_hist)
    extras = {
        "weather":    fetch_weather(cities),
        "fx":         fx,
        "fx_history": fx_history,
        "scores":     fetch_scores(fun),
    }
    print(f"  weather: {len(extras['weather'])} cities · fx: {len(fx)} pairs "
          f"· scores: {', '.join(extras['scores']) or 'none'}")

    cache[sig] = extras
    TMP_DIR.mkdir(exist_ok=True)
    cache_file.write_text(json.dumps(cache))
    return extras


if __name__ == "__main__":
    import sys
    cust = json.loads(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else None
    print(json.dumps(build_extras(cust), indent=2))
