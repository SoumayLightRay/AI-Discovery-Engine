"""Every number people read, on the page and in the docs, has to match the data."""
import csv
import json
import re
from pathlib import Path

import pytest

from src.phase_02.summarise import summarise

ROOT = Path(__file__).parent.parent
SITE = ROOT / "src/phase_03/web"


def read_json(path):
    return json.loads((ROOT / path).read_text(encoding="utf-8"))


def text_of(path):
    """The words of a page or a Markdown file, without tags, bold marks or line breaks."""
    text = re.sub(r"</?(b|strong|a|span)\b[^>]*>|\*\*", "", (ROOT / path).read_text(encoding="utf-8"))
    return " ".join(text.split())


REVIEWS, TAGS = read_json("data/reviews.json"), read_json("data/tags.json")
PEOPLE = read_json("data/survey.json")["people"]
with open(ROOT / "data/removed.csv", encoding="utf-8", newline="") as f:
    REMOVED = list(csv.DictReader(f))
BY_ID = {t["id"]: t for t in TAGS["tags"]}
NOW = summarise(REVIEWS, [BY_ID[r["id"]] for r in REVIEWS], REMOVED, PEOPLE)
R, S = NOW["reviews"], NOW["survey"]
G = S["group_counts"]


def test_the_page_shows_the_latest_count():
    saved = read_json("src/phase_03/web/data/summary.json")
    assert {k: saved[k] for k in NOW} == NOW, "Run python src/phase_02/summarise.py"
    assert [r["id"] for r in read_json("src/phase_03/web/data/reviews.json")] == [r["id"] for r in REVIEWS]


kept, other = f"{R['kept']:,}", R["removed"] - R["removed_youtube"]


@pytest.mark.parametrize("phrase", [
    f"{S['people']} people, and the last thing",
    f"{G['still_want_it']} still want it",
    f"{G['price']} found it too expensive, or want a sale",
    f"{G['comparing']} are comparing other options",
    f"{G['doubt']} doubt the fit, the quality or the look",
    f"{G['looked_outside_app']} went looking for answers outside the app",
    f"{G['bought_similar']} bought something similar instead",
    f"{G['could_not_picture_it']} have given up on something saved",
    f"{G['looked_outside_app']} of the {S['people']} people looked for answers outside the app",
    f"{kept} public reviews. {R['describe_a_problem']} of them describe a problem, and {R['problem_after_ordering']} of those",
    f"Only {R['mention_wishlist']} of the {kept} mention the wishlist",
    f"It counted {R['downloaded']:,} reviews. {R['removed_youtube']} of those were comments on YouTube videos",
    f"Another {other} were off topic",
    f"{G['bought_similar']} of {S['people']} bought something similar",
])
def test_the_page(phrase):
    assert phrase in text_of("src/phase_03/web/index.html")


@pytest.mark.parametrize("phrase", [
    f"Survey of {S['people']} people",
    f"{G['still_want_it']} still wanted the last thing they had saved",
    f"{G['price']} were held back by price, and {G['doubt']} by doubt",
    f"{G['looked_outside_app']} looked for answers outside the app",
    f"{kept} public reviews",
    f"{R['describe_a_problem']} describe a problem",
    f"Only {R['mention_wishlist']} mention the wishlist",
    f"{R['removed_youtube']} of its {R['downloaded']:,} reviews were comments on YouTube videos",
    f"Another {other} were off topic",
    f"lists all {R['removed']} with the reason",
    f"{G['bought_similar']} of {S['people']} bought something similar",
])
def test_the_readme(phrase):
    assert phrase in text_of("README.md")


def test_most_complaints_are_about_delivery_and_returns():
    assert [t["name"] for t in R["problems_by_topic"][:2]] == ["Delivery", "Returns, exchanges and refunds"]


def test_the_survey_page():
    questions = (ROOT / "docs/survey.md").read_text(encoding="utf-8").split("\n## ")[1:]
    tables = [dict(re.findall(r"^\| (.+?) \| (\d+) \|$", q, re.M)) for q in questions]

    def count(key):
        out = {}
        for p in PEOPLE:
            for answer in p[key] if isinstance(p[key], list) else [p[key]]:
                out[answer] = out.get(answer, 0) + 1
        return out

    assert sorted(map(int, tables[0].values())) == sorted(count("now").values())
    assert {k: int(v) for k, v in tables[1].items()} == count("reasons")
    assert {k: int(v) for k, v in tables[2].items()} == count("looked_outside_app")
    assert {k.lower(): int(v) for k, v in tables[3].items()} == count("bought_something_similar")
    assert {k.lower(): int(v) for k, v in tables[4].items()} == count("ever_gave_up_could_not_picture_it")


def test_eleven_of_twelve_people_pay_more_for_the_option_they_trust():
    answers = re.findall(r"^\| \[\d+\]\(\d\d\.md\) \| (\w+) \|", (ROOT / "docs/interviews/README.md").read_text(encoding="utf-8"), re.M)
    assert len(answers) == 12
    assert answers.count("No") == 1
    for page in ("README.md", "src/phase_03/web/index.html"):
        assert "11 of the 12 people I interviewed said they pay more, or would" in text_of(page)
