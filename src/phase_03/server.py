"""
Serves the project page, and writes a summary of the reviews a visitor found (needs a Groq key).

    python src/phase_03/server.py      then open http://localhost:3000
"""
import os
import sys
import threading
import time
from collections import defaultdict, deque

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)
load_dotenv(os.path.join(REPO_ROOT, ".env"))

from src.phase_03.summary import MODEL, load_reviews, summarise  # noqa: E402

RATE_LIMIT_PER_MIN = int(os.getenv("RATE_LIMIT_PER_MIN", "20"))
SITE = r"https://ai-discovery-engine[a-z0-9-]*\.vercel\.app|http://(localhost|127\.0\.0\.1)(:\d+)?"


class RateLimiter:
    """At most `limit` questions a minute from one address."""

    def __init__(self, limit, window=60.0):
        self.limit, self.window = limit, window
        self.hits, self.lock = defaultdict(deque), threading.Lock()

    def wait(self, who, now=None):
        """Seconds until this address may ask again, or 0 if it may ask now."""
        now = time.monotonic() if now is None else now
        with self.lock:
            hits = self.hits[who]
            while hits and now - hits[0] >= self.window:
                hits.popleft()
            if len(hits) >= self.limit:
                return self.window - (now - hits[0])
            hits.append(now)
            if len(self.hits) > 1000:
                self.hits = defaultdict(deque, {k: v for k, v in self.hits.items() if v and now - v[-1] < self.window})
            return 0


class Question(BaseModel):
    query: str = Field(min_length=1, max_length=300)
    ids: list[int] = Field(min_length=1, max_length=10)


def groq_client():
    """A client, but only if the key works. The page offers summaries only when there is one."""
    key = os.getenv("GROQ_API_KEY")
    if not key:
        return None
    from groq import Groq

    client = Groq(api_key=key, timeout=20, max_retries=1)
    try:
        if any(m.id == MODEL for m in client.models.list().data):
            return client
        print(f"Summaries are off: this key can't use {MODEL}")
    except Exception as e:  # a wrong key, or Groq is down
        print(f"Summaries are off: {type(e).__name__}: {e}")
    return None


reviews = load_reviews()
client = groq_client()
limiter = RateLimiter(RATE_LIMIT_PER_MIN)
app = FastAPI(title="Myntra wishlist reviews")
app.add_middleware(CORSMiddleware, allow_origin_regex=SITE, allow_methods=["GET", "POST"], allow_headers=["Content-Type"])


# `def`, not `async def`: the summary blocks, so FastAPI runs it in its thread pool.
@app.post("/api/summary")
def summary(question: Question, request: Request):
    who = request.headers.get("x-forwarded-for", "").split(",")[0].strip() or (request.client.host if request.client else "unknown")
    wait = limiter.wait(who)
    if wait:
        message = {"error": "Too many questions. Try again in a minute."}
        return JSONResponse(message, status_code=429, headers={"Retry-After": str(int(wait) + 1)})
    ids = [i for i in question.ids if i in reviews]
    return {"summary": summarise(client, question.query, ids, reviews) if client and ids else None}


@app.get("/api/health")
def health():
    return {"status": "ok", "reviews": len(reviews), "summaries": client is not None}


# The page itself. Mounted last so the routes above win.
app.mount("/", StaticFiles(directory=os.path.join(REPO_ROOT, "src/phase_03/web"), html=True), name="site")

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=int(os.environ.get("PORT", 3000)))
