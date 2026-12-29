"""
Step 4. Counts everything the project page and the README quote, from the files in data/.

    python src/phase_02/summarise.py

Writes the two files the page reads: web/data/summary.json and web/data/reviews.json.
tests/test_numbers.py fails if the README quotes a number that isn't in the summary.
"""
import csv
import json
import os
import sys
from collections import Counter

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if REPO_ROOT not in sys.path:
    sys.path.insert(0, REPO_ROOT)

from src.phase_02.codebook import GENERAL, TOPICS  # noqa: E402

DATA = os.path.join(REPO_ROOT, "data")
SITE = os.path.join(REPO_ROOT, "src/phase_03/web/data")

AFTER_ORDERING = {4, 5, 6, 10}  # wrong item, returns, delivery, customer support
PRICE = {"Waiting for a sale or discount", "Price felt too high"}
DOUBT = {"Unsure about size or fit", "Unsure about quality/material", "Unsure it suited me or my style", "Wanted someone else's opinion"}


def read_json(name):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        return json.load(f)


def survey_groups(people):
    """The statements on the page, each with the people it is true for (positions in the list)."""
    tests = {
        "still_want_it": lambda p: p["now"].startswith("still wants it"),
        "price": lambda p: bool(PRICE & set(p["reasons"])),
        "comparing": lambda p: "Wanted to compare other options" in p["reasons"],
        "doubt": lambda p: bool(DOUBT & set(p["reasons"])),
        "looked_outside_app": lambda p: bool(p["looked_outside_app"]),
        "bought_similar": lambda p: p["bought_something_similar"] == "yes",
        "could_not_picture_it": lambda p: p["ever_gave_up_could_not_picture_it"] == "yes",
    }
    return {name: [i for i, p in enumerate(people) if test(p)] for name, test in tests.items()}


def summarise(reviews, tags, removed, people):
    problems = [t for t in tags if t["problem"]]
    by_topic = Counter(topic for t in problems for topic in t["topics"])
    reasons = Counter(r for p in people for r in p["reasons"])
    groups = survey_groups(people)
    return {
        "reviews": {
            "downloaded": len(reviews) + len(removed),
            "removed": len(removed),
            "removed_youtube": sum(r["source"] == "YouTube" for r in removed),
            "kept": len(reviews),
            "by_source": dict(Counter(r["source"] for r in reviews).most_common()),
            "describe_a_problem": len(problems),
            "problem_after_ordering": sum(bool(AFTER_ORDERING & set(t["topics"])) for t in problems),
            "mention_wishlist": sum("wishlist" in r["text"].lower() for r in reviews),
            "problems_by_topic": [
                {"id": i, "name": TOPICS[i][0], "count": n} for i, n in by_topic.most_common() if i != GENERAL
            ],
        },
        "survey": {
            "people": len(people),
            "reasons": [{"name": r, "count": n} for r, n in reasons.most_common()],
            "groups": groups,
            "group_counts": {k: len(v) for k, v in groups.items()},
        },
    }


def main():
    reviews, tagged, people = read_json("reviews.json"), read_json("tags.json"), read_json("survey.json")["people"]
    with open(os.path.join(DATA, "removed.csv"), encoding="utf-8", newline="") as f:
        removed = list(csv.DictReader(f))
    by_id = {t["id"]: t for t in tagged["tags"]}
    missing = [r["id"] for r in reviews if r["id"] not in by_id]
    if missing:
        sys.exit(f"{len(missing)} reviews have no tags yet. Run src/phase_02/tag_reviews.py first.")

    summary = summarise(reviews, [by_id[r["id"]] for r in reviews], removed, people)
    summary["tagged_by"] = {"model": tagged["model"], "on": tagged["tagged_on"]}
    # The App Store download recorded the day it was collected, not the day of the review, so those get no date.
    site = [
        {"id": r["id"], "s": r["source"], "d": "" if r["source"] == "App Store" else r["date"][:10], "x": r["text"],
         "t": by_id[r["id"]]["topics"], "p": int(by_id[r["id"]]["problem"])}
        for r in reviews
    ]
    os.makedirs(SITE, exist_ok=True)
    with open(os.path.join(SITE, "summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, ensure_ascii=False, indent=1)
        f.write("\n")
    with open(os.path.join(SITE, "reviews.json"), "w", encoding="utf-8") as f:
        json.dump(site, f, ensure_ascii=False, separators=(",", ":"))
        f.write("\n")
    r = summary["reviews"]
    print(f"{r['kept']} reviews, {r['describe_a_problem']} describe a problem, {len(people)} survey answers")


if __name__ == "__main__":
    main()
