"""The small server: summaries only ever point at the reviews they were given."""
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from src.phase_03 import server
from src.phase_03.summary import summarise

IDS = sorted(server.reviews)[:3]


def model_that_says(text):
    def create(**request):
        create.request = request
        if isinstance(text, Exception):
            raise text
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])

    return SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))


@pytest.fixture
def site(monkeypatch):
    monkeypatch.setattr(server, "client", None)
    monkeypatch.setattr(server, "limiter", server.RateLimiter(3))
    return TestClient(server.app)


def test_the_page_and_health(site):
    assert "Why do saved clothes stay unbought?" in site.get("/").text
    assert site.get("/api/health").json() == {"status": "ok", "reviews": len(server.reviews), "summaries": False}


def test_without_a_key_there_is_no_summary(site):
    assert site.post("/api/summary", json={"query": "delivery", "ids": IDS}).json() == {"summary": None}


def test_summary(site, monkeypatch):
    answer = f"Delivery is late (#{IDS[0]})."
    monkeypatch.setattr(server, "client", model_that_says(answer))
    assert site.post("/api/summary", json={"query": "delivery", "ids": [*IDS, 999999]}).json() == {"summary": answer}


@pytest.mark.parametrize("bad", ["Delivery is late.", "Delivery is late (#999999).", "", RuntimeError("busy")])
def test_a_summary_must_point_at_the_reviews_it_was_given(bad):
    assert summarise(model_that_says(bad), "delivery", IDS, server.reviews) is None


@pytest.mark.parametrize(("query", "ids"), [("", [1]), ("x" * 301, [1]), ("ok", []), ("ok", [1] * 11)])
def test_bad_requests_are_refused(site, query, ids):
    assert site.post("/api/summary", json={"query": query, "ids": ids}).status_code == 422


@pytest.mark.parametrize(("models", "works"), [([server.MODEL], True), (["another-model"], False), (RuntimeError("wrong key"), False)])
def test_summaries_are_only_offered_when_the_key_works(monkeypatch, models, works):
    class Groq:
        def __init__(self, **options):
            self.models = self

        def list(self):
            if isinstance(models, Exception):
                raise models
            return SimpleNamespace(data=[SimpleNamespace(id=m) for m in models])

    monkeypatch.setattr("groq.Groq", Groq)
    monkeypatch.setenv("GROQ_API_KEY", "test")
    assert (server.groq_client() is not None) is works


def test_too_many_questions(site):
    codes = [site.post("/api/summary", json={"query": "size", "ids": IDS}).status_code for _ in range(4)]
    assert codes == [200, 200, 200, 429]


def test_the_wait_is_over_after_a_minute():
    limiter = server.RateLimiter(1)
    assert limiter.wait("a", now=0) == 0
    assert limiter.wait("a", now=10) == 50
    assert limiter.wait("b", now=10) == 0
    assert limiter.wait("a", now=60) == 0


def test_only_the_project_site_may_call_it(site):
    def allowed(origin):
        return "access-control-allow-origin" in site.get("/api/health", headers={"Origin": origin}).headers

    assert allowed("https://ai-discovery-engine-rose.vercel.app")
    assert not allowed("https://example.com")
