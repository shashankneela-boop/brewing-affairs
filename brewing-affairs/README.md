# brewing.affairs

A personalized daily newspaper, printed as a broadsheet PDF and emailed to each
reader every morning. No feed, no noise — each subscriber sets their profile once
(countries, cities, topics, people they follow, reading style, puzzles) and the
press does the rest, daily, until they change it.

## How it works

```
Reader → portal (vanilla JS, Vercel)
       → FastAPI (backend/api.py) → press job queue (backend/db.py)
       → worker.py picks up the job:
           tools/fetch_news.py    — real news: RSS + NewsAPI + Google News (48 countries),
                                    Claude-written digests at the reader's chosen depth
           tools/fetch_extras.py  — weather, FX rates, sports scores (free APIs)
           tools/generate_pdf.py  — the print engine: broadsheet layout, charts,
                                    almanac, rotating games desk, journal back page
       → PDF emailed to the reader + 3-day archive
```

The pipeline is deliberately deterministic (see `../CLAUDE.md` — the WAT
architecture): Claude handles the writing and orchestration decisions; plain
Python scripts handle execution.

## Run locally

```sh
pip install -r requirements.txt
# set keys in ../.env  (see ../.env.example — NEWSAPI_KEY + ANTHROPIC_API_KEY required)
python3 app.py
```

Portal at `http://localhost:3000`, API at `:8000`, press worker included.
A full press run makes ~30-50 Claude calls and takes 8-9 minutes.

- User store: Postgres when `DATABASE_URL` is set (Neon in production), local
  JSON files otherwise — no database needed for dev.
- Sign-in: email + password, plus optional one-click "Sign in with Google"
  (set `GOOGLE_CLIENT_ID` — see `../DEPLOYMENT.md`).
- Daily press in production: GitHub Actions (`.github/workflows/daily.yml`)
  POSTs `/run_daily` at 6am Toronto; the worker drains one job per subscriber.
- Production setup: see `../DEPLOYMENT.md`.

## Where this is going

The emailed PDF is the beta. The end goal is **physical distribution**: this software layer
prepares each customer's paper for real printing and delivery. The community layer — friends,
published thoughts, classifieds on the Circle page — grows into neighborhood communities and
region-targeted ads (with, say, 500 customers, ~25 cluster in one area like North York — the
geographic density that makes print distribution and local ads work), rebuilding the classic
newspaper revenue model inside a personal paper.

## Notes

- Themes at generation: White, Red, Sage Green. Broadsheet 350×500 mm, print-ready.
- Early scaffolding adapted from the open-source GPT-Newspaper project
  (see LICENSE-gpt-newspaper).
