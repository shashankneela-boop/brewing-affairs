# brewing.affairs — Deployment Runbook

The code side of the production re-platform is done (git + CI, env-based config,
Docker, Postgres-ready store, FastAPI + press-job queue, GH Actions daily cron).
What remains are the account steps only you can do. In order:

## 1. GitHub (10 min) — everything else hangs off this
1. Install the CLI: `brew install gh` then `gh auth login`
   (or create the repo manually at github.com/new, private).
2. From the project root:
   ```bash
   gh repo create brewing-affairs --private --source=. --push
   ```
3. Repo → Settings → Secrets and variables → Actions → add:
   - `API_URL` — the backend URL (after step 4), e.g. `http://<ec2-dns>:8000`
   - `DAILY_TOKEN` — same value as in your `.env`
   CI (Ruff + syntax) runs on every push from day one; the daily cron starts
   working the moment those two secrets exist.

## 2. Neon Postgres (10 min, free)
1. neon.tech → sign up → create project `brewing-affairs`.
2. Copy the connection string → add to `.env` as `DATABASE_URL=postgres://…`.
3. Migrate + verify the 3 existing readers:
   ```bash
   python3 tools/migrate_profiles.py
   python3 tools/migrate_profiles.py --verify   # must print 0 mismatches
   ```
4. Restart the app — `GET /` now reports `"store": "postgres"`.

## 3. Vercel frontend (15 min, free)
1. vercel.com → import the GitHub repo → root directory `brewing-affairs/frontend`,
   framework preset "Other" (static).
2. After the backend exists (step 4), edit `frontend/config.js` on a branch used
   for prod deploys — set `window.BA_API` to the backend URL — or override the
   file via Vercel's build step. Redeploy.
3. Set `FRONTEND_ORIGIN=https://<your-app>.vercel.app` in the backend `.env`.

## 4. AWS backend (~1 hour, $200 credits)
1. AWS account → activate credits.
2. EC2 t3.small (Ubuntu), open ports 22/8000 (80/443 when you add a domain).
3. On the box: install Docker (`curl -fsSL https://get.docker.com | sh`),
   `git clone` the repo, copy your `.env` up (`scp .env ubuntu@…:app/.env` —
   never commit it), then `docker compose up -d api`.
4. Set `PUBLIC_BASE_URL=http://<ec2-dns>:8000` … note: PDFs/previews are served
   from the API box's `outputs/` via the frontend routes; S3 + signed URLs is
   the follow-up hardening step.
5. CloudWatch: EC2 → Monitoring is on by default; add a billing alarm at $5.

## 5. Email — Resend (10 min, free 100/day)
1. resend.com → sign up → API key. Resend gives you SMTP credentials too, so
   the existing SMTP code works unchanged:
   ```
   SMTP_HOST=smtp.resend.com
   SMTP_PORT=587
   SMTP_USER=resend
   SMTP_PASS=<your-resend-api-key>
   SMTP_FROM=brewing.affairs <onboarding@resend.dev>
   ```
   (Custom from-address needs a domain later; onboarding@resend.dev works for beta.)
2. Test: `python3 brewing-affairs/daily_run.py` → your issue lands in your inbox.

## 6. "Sign in with Google" (10 min, free — code already shipped)
1. console.cloud.google.com → new project (or reuse one) → APIs & Services →
   OAuth consent screen: External, app name `brewing.affairs`, your email.
2. Credentials → Create credentials → OAuth Client ID → **Web application**:
   - Authorized JavaScript origins: `http://localhost:3000` + your Vercel URL
     (no redirect URIs needed — the button uses Google Identity Services).
3. Copy the Client ID (ends `.apps.googleusercontent.com`) into BOTH:
   - `.env` → `GOOGLE_CLIENT_ID=…` (backend verifies tokens against it)
   - `frontend/config.js` → `window.BA_GOOGLE_CLIENT_ID = '…'` (renders the button)
4. Restart → the "— or — Continue with Google" button appears on the Front Desk.
   Until then the button simply stays hidden; email+password keeps working.

## 7. Sentry (10 min, free)
1. sentry.io → new project (Python) → copy DSN → `SENTRY_DSN=` in `.env`.
2. Ask Claude to wire the SDK into `backend/api.py` + `worker.py` (2 lines each)
   and the JS snippet into `index.html` — left out until you have the DSN.

## Daily model once live
Reader signs up → sets profile once → GitHub Actions hits `/run_daily` at 6am
Toronto → worker generates each paper (~8-9 min each, sequential) → each reader
gets THEIR paper at THEIR email → 3-day archive pruned. Readers can also hit
"Generate My Issue" anytime; it queues behind whatever the press is printing.

## Deferred by design (revisit post-launch)
- S3 for PDFs + signed URLs (privacy hardening)
- Groq for bulk digests (cuts the Anthropic bill ~80%)
- Embeddings dedup/novelty (pgvector is already enabled)
- Opik LLM tracing, OpenTofu IaC, Next.js rewrite
