"""
Decides which collected records are really feedback about shopping on Myntra.

Why it exists: the first run (Sept 2026) kept everything it scraped. That let in
190 comments from three unrelated YouTube videos, Reddit bot messages, resale ads
and promo posts, and it counted a Reddit thread title once per reply. The rules
below are plain on purpose, so anyone can read why a record was dropped.
"""
import html
import re

STORE_SOURCES = {"Google Play", "App Store"}

_COMMENT = re.compile(r"^/u/(\S+) on (.*)$", re.S)
_TAIL = re.compile(r"\s*submitted by\s+/u/\S+.*$", re.S)
_BOT = re.compile(r"\bi am a bot\b|automoderator", re.I)
_PROMO = re.compile(r"^\[sell(ing)?\]|free myntra|myncash|quick survey|minutes? survey|research project|\boff one ?plus\b", re.I)
_DELETED = re.compile(r"^\[(deleted|removed)\]$", re.I)


def tidy(text):
    """Decode HTML entities and collapse spaces."""
    return " ".join(html.unescape(text or "").split())


def _common_prefix(a, b):
    n = 0
    for x, y in zip(a, b):
        if x != y:
            break
        n += 1
    return n


def split_reddit(text, posts):
    """Return (thread_title, body, is_comment) with usernames and link text removed.

    Comments arrive as "/u/name on THREAD TITLE comment text". The title is the part
    a comment shares with the opening of a known post.
    """
    m = _COMMENT.match(text)
    if not m:
        return "", _TAIL.sub("", text).strip(), False
    rest = m.group(2)
    n = max((_common_prefix(rest, p) for p in posts), default=0)
    if n < 15:
        return "", rest.strip(), True
    # step back to a word boundary so the comment's first word is not cut
    while 0 < n < len(rest) and not rest[n - 1].isspace() and not rest[n].isspace():
        n -= 1
    return rest[:n].strip(), rest[n:].strip(), True


def clean_corpus(raw):
    """Split raw records into (kept, removed).

    kept:    [{"id", "source", "date", "text"}] where id is the row in the raw file
    removed: [{"id", "source", "reason"}]
    """
    texts = [tidy(r.get("text", "")) for r in raw]
    posts = [t for r, t in zip(raw, texts) if r.get("source") == "Reddit" and not t.startswith("/u/")]
    kept, removed, seen = [], [], set()

    def drop(i, reason):
        removed.append({"id": i, "source": raw[i].get("source", "Unknown"), "reason": reason})

    for i, (r, text) in enumerate(zip(raw, texts)):
        source = r.get("source", "Unknown")
        if source in STORE_SOURCES:
            body = text
        elif source == "Reddit":
            if _BOT.search(text):
                drop(i, "bot message")
                continue
            title, body, _ = split_reddit(text, posts)
            if _DELETED.match(body) or len(body.split()) < 4:
                drop(i, "no text of its own")
                continue
            if _PROMO.search(title) or _PROMO.search(body):
                drop(i, "advert, promo or survey post")
                continue
            if "myntra" not in f"{title} {body}".lower():
                drop(i, "not about Myntra")
                continue
        else:
            # Comments under videos: keep only the ones that name Myntra.
            body = text
            if "myntra" not in text.lower():
                drop(i, "unrelated video comment")
                continue
        key = re.sub(r"\W+", " ", body.lower()).strip()[:120]
        if key in seen:
            drop(i, "duplicate")
            continue
        seen.add(key)
        kept.append({"id": i, "source": source, "date": r.get("date", ""), "text": body})
    return kept, removed
