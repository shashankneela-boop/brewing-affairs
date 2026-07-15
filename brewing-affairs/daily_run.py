"""
Daily press run: generate today's issue for every subscriber and email it.

Beta delivery is email; production replaces the email step with the print
queue — the generation + 3-day archive workflow stays identical.

Usage:
  python3 daily_run.py            # generate + email everyone
  python3 daily_run.py --no-email # generate only (dry run / no SMTP yet)

In production, GitHub Actions (.github/workflows/daily.yml, 6am Toronto)
POSTs /run_daily with the X-Daily-Token header instead — the worker drains
one press job per subscriber. This script stays for manual/local batch runs.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

from backend.server import run_daily_all  # noqa: E402

if __name__ == "__main__":
    send = "--no-email" not in sys.argv
    results = run_daily_all(send_email=send)
    print("\n=== daily run summary ===")
    for r in results:
        status = "OK" if r["ok"] else f"FAILED ({r.get('error', '')[:60]})"
        mail = "emailed" if r.get("emailed") else "not emailed"
        print(f"  {r['email']}: {status} · {mail}")
    if not results:
        print("  no subscribers with saved profiles yet")
