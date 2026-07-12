import os
from multiprocessing import Process
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, send_from_directory

# root .env is the single source of truth for all keys (SMTP_*, DAILY_TOKEN…);
# the local one is kept for backwards compat
load_dotenv(Path(__file__).resolve().parent.parent / ".env")
load_dotenv()


frontend_app = Flask(__name__, static_folder='frontend')

@frontend_app.route('/')
def index():
    return send_from_directory('frontend', 'index.html')

@frontend_app.route('/<path:path>')
def static_proxy(path):
    return send_from_directory('frontend', path)

@frontend_app.route('/outputs/<path:path>')
def serve_outputs(path):
    return send_from_directory('outputs', path)


def run_frontend():
    frontend_app.run(host='0.0.0.0', port=3000)

def run_backend():
    import uvicorn
    uvicorn.run("backend.api:app", host="0.0.0.0", port=8000,
                workers=int(os.getenv("API_WORKERS", "1")))

def run_worker():
    import worker
    worker.main()

if __name__ == '__main__':
    procs = [Process(target=run_backend),
             Process(target=run_frontend),
             Process(target=run_worker)]
    for p in procs:
        p.start()
    for p in procs:
        p.join()
