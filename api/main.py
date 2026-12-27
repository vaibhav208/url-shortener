import secrets

from fastapi import FastAPI, HTTPException
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, HttpUrl

app = FastAPI(title="URL Shortener API")

# Temporary storage: lost on restart. PostgreSQL replaces it in step 1.3.
links: dict[str, str] = {}


class ShortenRequest(BaseModel):
    url: HttpUrl


@app.get("/healthz")
def healthz():
    return {"status": "ok"}


@app.post("/api/shorten", status_code=201)
def shorten(request: ShortenRequest):
    code = secrets.token_urlsafe(5)
    links[code] = str(request.url)
    return {"code": code, "short_path": f"/r/{code}"}


@app.get("/r/{code}")
def redirect(code: str):
    url = links.get(code)
    if url is None:
        raise HTTPException(status_code=404, detail="Unknown short code")
    return RedirectResponse(url, status_code=302)
