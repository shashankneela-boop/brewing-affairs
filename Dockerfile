# brewing.affairs — one image, two roles (compose runs it as `api` and `worker`)
FROM python:3.11-slim

WORKDIR /app

# reportlab/pymupdf/matplotlib need no system deps on slim; lxml wheel is prebuilt
COPY brewing-affairs/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY tools/ tools/
COPY brewing-affairs/ brewing-affairs/

WORKDIR /app/brewing-affairs
EXPOSE 8000

# default role: API (compose overrides command for the worker)
CMD ["python", "app.py"]
