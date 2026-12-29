"""Only reviews about shopping on Myntra may count."""
import csv
import json
from collections import Counter
from pathlib import Path

from src.phase_01.relevance import clean_corpus, split_reddit, tidy

ROOT = Path(__file__).parent.parent
THREAD = "Myntra sale prices went up right before the sale started"


def why(*records):
    """The reason each record was removed, or None if it was kept."""
    raw = [{"source": s, "text": t} for s, t in records]
    reasons = {r["id"]: r["reason"] for r in clean_corpus(raw)[1]}
    return [reasons.get(i) for i in range(len(raw))]


def test_store_reviews_are_kept_as_they_are():
    assert why(("Google Play", "worst delivery"), ("App Store", "Nice")) == [None, None]


def test_comments_on_unrelated_videos_are_removed():
    assert why(("YouTube", "Who is watching this in 2026?")) == ["unrelated video comment"]


def test_bots_adverts_and_off_topic_posts_are_removed():
    assert why(
        ("Reddit", "I am a bot, and this action was performed automatically."),
        ("Reddit", "[Selling] Two Myntra dresses, never worn, size M"),
        ("Reddit", "Which perfume should I buy for my brother this year?"),
    ) == ["bot message", "advert, promo or survey post", "not about Myntra"]


def test_a_reply_does_not_repeat_the_title_of_its_thread():
    reply = f"/u/someone on {THREAD} Same here, I saw the price jump by 200 rupees"
    assert split_reddit(reply, [THREAD]) == (THREAD, "Same here, I saw the price jump by 200 rupees", True)


def test_the_same_text_counts_once():
    assert why(("Google Play", "Very bad app!"), ("Google Play", "very bad app")) == [None, "duplicate"]


def test_tidy():
    assert tidy(" Good &amp;  cheap\n") == "Good & cheap"


def test_every_downloaded_record_was_either_kept_or_explained():
    kept = json.loads((ROOT / "data/reviews.json").read_text(encoding="utf-8"))
    with open(ROOT / "data/removed.csv", encoding="utf-8", newline="") as f:
        removed = list(csv.DictReader(f))
    ids = [r["id"] for r in kept] + [int(r["row_in_first_download"]) for r in removed]
    assert sorted(ids) == list(range(1367))
    assert set(Counter(r["source"] for r in kept)) == {"Google Play", "App Store", "Reddit"}
    assert all(r["reason"] for r in removed)
