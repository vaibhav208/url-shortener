import logging
import os
import secrets

import psycopg
import redis
from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl

from title import fetch_title

# Settings come from the environment, so the same image works everywhere.
DATABASE_URL = os.environ["DATABASE_URL"]
REDIS_URL = os.environ["REDIS_URL"]
CLICK_QUEUE = "clicks"

log = logging.getLogger("uvicorn.error")
queue = redis.Redis.from_url(REDIS_URL, socket_timeout=1, socket_connect_timeout=1)
app = FastAPI(title="URL Shortener API")


class ShortenRequest(BaseModel):
    url: HttpUrl


def connect():
    """Open a connection. Leaving its `with` block commits and closes it."""
    return psycopg.connect(DATABASE_URL, connect_timeout=3)


@app.get("/healthz")
def healthz():
    """Is the process alive? Does not check dependencies."""
    return {"status": "ok"}


@app.get("/readyz")
def readyz():
    """Can we serve traffic? Needs the database."""
    try:
        with connect() as conn:
            conn.execute("SELECT 1 FROM links LIMIT 1")
    except psycopg.Error:
        raise HTTPException(status_code=503, detail="Database not ready")
    return {"status": "ready"}


@app.post("/api/shorten", status_code=201)
def shorten(request: ShortenRequest):
    url = str(request.url)
    title = fetch_title(url)
    code = secrets.token_urlsafe(5)
    with connect() as conn:
        conn.execute(
            "INSERT INTO links (code, url, title) VALUES (%s, %s, %s)",
            (code, url, title),
        )
    return {"code": code, "short_path": f"/r/{code}", "title": title}


@app.get("/api/links/{code}")
def stats(code: str):
    with connect() as conn:
        row = conn.execute(
            "SELECT url, title, clicks FROM links WHERE code = %s", (code,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Unknown short code")
    url, title, clicks = row
    return {"code": code, "url": url, "title": title, "clicks": clicks}


@app.get("/r/{code}")
def redirect(code: str):
    with connect() as conn:
        row = conn.execute("SELECT url FROM links WHERE code = %s", (code,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Unknown short code")
    try:
        queue.lpush(CLICK_QUEUE, code)
    except redis.RedisError:
        # Losing a count is better than breaking the redirect.
        log.warning("Could not queue click for %s", code)
    return RedirectResponse(row[0], status_code=302)
