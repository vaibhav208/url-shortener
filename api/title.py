"""Fetch the title of a web page.

httpx reads HTTP_PROXY and HTTPS_PROXY from the environment, so the Squid
proxy can be added later without changing this code.
"""

import time
from html.parser import HTMLParser

import httpx

MAX_BYTES = 200_000
MAX_SECONDS = 5


class TitleParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside = False
        self.done = False
        self.parts: list[str] = []

    def handle_starttag(self, tag, attrs):
        if tag == "title" and not self.done:
            self.inside = True

    def handle_endtag(self, tag):
        if tag == "title" and self.inside:
            self.inside = False
            self.done = True

    def handle_data(self, data):
        if self.inside:
            self.parts.append(data)


def fetch_title(url: str) -> str | None:
    """Return the page title, or None if it cannot be read."""
    started = time.monotonic()
    body = b""
    try:
        with httpx.stream("GET", url, follow_redirects=True, timeout=3) as response:
            if "text/html" not in response.headers.get("content-type", ""):
                return None
            for chunk in response.iter_bytes():
                body += chunk
                if len(body) >= MAX_BYTES or time.monotonic() - started > MAX_SECONDS:
                    break
            encoding = response.encoding or "utf-8"

        parser = TitleParser()
        parser.feed(body[:MAX_BYTES].decode(encoding, errors="replace"))
    except Exception:
        # A missing title must never stop a link from being shortened.
        return None

    title = " ".join("".join(parser.parts).split()).replace("\x00", "")
    return title[:200] or None
