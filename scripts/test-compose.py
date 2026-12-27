"""Run through Nginx against Compose."""
import http.client
import json
import time
import os


def request(method, path, expected, body=None):
    client = http.client.HTTPConnection("127.0.0.1", int(os.getenv("PORT", "8080")), timeout=15)
    try:
        client.request(method, path, body, {"Content-Type": "application/json"})
        response = client.getresponse()
        data = response.read()
        if response.status != expected:
            raise RuntimeError(f"{path}: {response.status} {data[:200]}")
        return response.headers, data
    finally:
        client.close()


url = "https://example.com/"
_, page = request("GET", "/", 200)
assert b"URL Shortener" in page
_, result = request("POST", "/api/shorten", 201, json.dumps({"url": url}))
link = json.loads(result)
headers, _ = request("GET", link["short_path"], 302)
assert headers["Location"] == url
for _ in range(20):
    _, data = request("GET", "/api/links/" + link["code"], 200)
    if json.loads(data)["clicks"] == 1:
        print("PASS", data.decode())
        break
    time.sleep(0.5)
else:
    raise RuntimeError("Worker did not record one click")
