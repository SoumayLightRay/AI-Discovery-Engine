"""
Step 1. Downloads public reviews of the Myntra app from Google Play, the App Store and Reddit.

    pip install -r requirements-pipeline.txt
    python src/phase_01/ingestion.py

Saves data/raw_reviews.json. Git ignores that file, because Reddit posts arrive with usernames.
Run src/phase_01/relevance.py next to clean it.
"""
import html
import json
import os
import re
import sys
from datetime import datetime, timezone

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
RAW = os.path.join(REPO_ROOT, "data/raw_reviews.json")
PLAY_APP = "com.myntra.android"
APPLE_APP = "907394059"
MIN_WORDS = 6

_EMOJI = re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF\uFE0F\u200D]+")


def clean_text(text):
    """Drop emoji, links and @handles, and tidy the spaces."""
    text = _EMOJI.sub(" ", html.unescape(text or ""))
    text = re.sub(r"http\S+", "", text)
    text = re.sub(r"@\w+", "", text)
    return " ".join(text.split())


def record(source, date, text):
    text = clean_text(text)
    return {"source": source, "date": date, "text": text} if len(text.split()) >= MIN_WORDS else None


def google_play(count=3000):
    from google_play_scraper import Sort, reviews

    found, _ = reviews(PLAY_APP, lang="en", country="in", sort=Sort.NEWEST, count=count)
    return [record("Google Play", r["at"].isoformat(), r.get("content")) for r in found]


def app_store(pages=5):
    import requests

    out = []
    for page in range(1, pages + 1):
        url = f"https://itunes.apple.com/in/rss/customerreviews/page={page}/id={APPLE_APP}/sortBy=mostRecent/json"
        reply = requests.get(url, timeout=20)
        entries = reply.json().get("feed", {}).get("entry", []) if reply.ok else []
        if not entries:
            break
        for e in entries:
            if "author" in e:
                title, body = (e.get(k, {}).get("label", "") for k in ("title", "content"))
                date = e.get("updated", {}).get("label") or datetime.now(timezone.utc).isoformat()
                out.append(record("App Store", date, f"{title}. {body}".strip(". ")))
    return out


def reddit(searches=("myntra", "myntra wishlist", "myntra return"), count=100):
    from apify_client import ApifyClient

    client = ApifyClient(os.environ["APIFY_API_TOKEN"])
    run = client.actor("trudax/reddit-scraper-lite").call(run_input={"searches": list(searches), "maxItems": count, "sort": "new"})
    items = client.dataset(run["defaultDatasetId"]).iterate_items()
    return [record("Reddit", i.get("createdAt", ""), f"{i.get('title') or ''} {i.get('body') or i.get('text') or ''}") for i in items]


def main():
    from dotenv import load_dotenv

    load_dotenv(os.path.join(REPO_ROOT, ".env"))
    rows, seen = [], set()
    for collect in (google_play, app_store, reddit):
        try:
            found = [r for r in collect() if r]
        except Exception as e:  # one source being down should not lose the others
            print(f"{collect.__name__}: skipped ({type(e).__name__}: {e})")
            continue
        print(f"{collect.__name__}: {len(found)}")
        for r in found:
            key = r["text"].lower()[:120]
            if key not in seen:
                seen.add(key)
                rows.append(r)
    if not rows:
        sys.exit("Nothing was downloaded, so nothing was saved.")
    with open(RAW, "w", encoding="utf-8") as f:
        json.dump(rows, f, ensure_ascii=False, indent=1)
    print(f"Saved {len(rows)} reviews")


if __name__ == "__main__":
    main()
