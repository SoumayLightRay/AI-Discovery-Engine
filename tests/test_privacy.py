"""Nobody who answered, called or posted should be identifiable."""
import json
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.\w{2,}")
PHONE = re.compile(r"(?<!\d)(?:\+?91[\s-]?)?[6-9]\d{4}[\s-]?\d{5}(?!\d)")
USERNAME = re.compile(r"(?<!\w)/?u/[\w-]{3,}")


def test_reviews_have_no_usernames_or_contact_details():
    for path in ("data/reviews.json", "src/phase_03/web/data/reviews.json"):
        for r in json.loads((ROOT / path).read_text(encoding="utf-8")):
            text = r.get("text") or r["x"]
            assert not (EMAIL.search(text) or PHONE.search(text) or USERNAME.search(text)), f"{path}, review {r['id']}"


def test_survey_has_only_ticked_answers():
    for person in json.loads((ROOT / "data/survey.json").read_text(encoding="utf-8"))["people"]:
        assert set(person) == {"now", "reasons", "looked_outside_app", "bought_something_similar", "ever_gave_up_could_not_picture_it"}


def test_interviews_use_numbers_instead_of_names():
    notes = sorted((ROOT / "docs/interviews").glob("[0-9]*.md"))
    assert len(notes) == 12
    for i, path in enumerate(notes, 1):
        assert re.search(rf"^> \*\*Respondent:\*\* Person {i}\b", path.read_text(encoding="utf-8"), re.M), path.name


def test_docs_have_no_contact_details():
    for path in [ROOT / "README.md", *(ROOT / "docs").rglob("*.md"), *(ROOT / "docs").rglob("*.html")]:
        text = path.read_text(encoding="utf-8")
        assert not (EMAIL.search(text) or PHONE.search(text)), path.name


def test_the_raw_download_is_never_committed():
    assert "data/raw_reviews.json" in (ROOT / ".gitignore").read_text()
