"""
The press worker: drains the jobs queue — each job is one reader's issue
(fetch news → print PDF → email → prune archive). Run one of these next to
the API; add more workers for parallel presses.

Usage:
  python3 worker.py          # loop forever (production)
  python3 worker.py --once   # drain the queue and exit (cron/manual)
"""
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")
load_dotenv()

from backend import db                      # noqa: E402
from backend import server as core         # noqa: E402

POLL_SECONDS = 3


def run_job(job: dict) -> None:
    user = db.load_user(job["email"])
    if not user or not user.get("answers"):
        db.finish_job(job["id"], "failed", error="no subscription on file")
        return
    print(f"\n=== press run #{job['id']}: {user['email']} ===")
    try:
        result = core._generate_issue_for(user)
        pdf_dest = result.pop("pdf_dest", None)
        emailed = (core.send_issue_email(user, Path(pdf_dest), result["date"])
                   if pdf_dest and core.email_configured() else False)
        result["email_daily"] = core.email_configured()
        result["emailed"] = emailed
        db.finish_job(job["id"], "done", result=result)
        print(f"  done · emailed={emailed}")
    except Exception as e:
        print(f"  FAILED: {e}")
        db.finish_job(job["id"], "failed", error=str(e)[:500])


def main():
    once = "--once" in sys.argv
    print(f"press worker up · store={db.BACKEND} · {'drain once' if once else 'looping'}")
    while True:
        job = db.claim_next_job()
        if job:
            run_job(job)
        elif once:
            print("queue empty — done")
            return
        else:
            time.sleep(POLL_SECONDS)


if __name__ == "__main__":
    main()
