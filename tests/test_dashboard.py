from datetime import date, datetime, timezone
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.main import app
from app.db.base import Base
from app.db.models import Profile, Article, Completion
from app.db.session import get_session
from app.services.profile import age_at, zodiac
from app.services.ranking import category_weights
from app.integrations.news_provider import parse_feed, FEEDS


@pytest.fixture
def client():
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    with factory() as session:
        session.add(Profile(id=1, name="", interests=[]))
        session.commit()

    def override():
        with factory() as session:
            yield session

    app.dependency_overrides[get_session] = override
    with TestClient(app) as test_client:
        yield test_client, factory
    app.dependency_overrides.clear()
    engine.dispose()


def profile_payload(**changes):
    return {
        "name": "Тест",
        "birth_date": "2000-05-15",
        "interests": ["technology"],
        **changes,
    }


def seed_articles(factory):
    with factory() as session:
        session.add_all(
            [
                Article(
                    title="Technology fixture",
                    url="https://example.test/technology",
                    source="Test fixture",
                    categories=["technology"],
                    published_at=datetime(2026, 12, 8, tzinfo=timezone.utc),
                ),
                Article(
                    title="Science fixture",
                    url="https://example.test/science",
                    source="Test fixture",
                    categories=["science"],
                    published_at=datetime(2026, 12, 9, tzinfo=timezone.utc),
                ),
            ]
        )
        session.commit()


def test_age_and_zodiac_boundaries():
    assert age_at(date(2000, 5, 15), date(2026, 5, 14)) == 25
    assert age_at(date(2000, 5, 15), date(2026, 5, 15)) == 26
    assert age_at(date(2000, 2, 29), date(2025, 2, 28)) == 24
    assert age_at(date(2000, 2, 29), date(2025, 3, 1)) == 25
    assert zodiac(date(2000, 1, 19)) == "Козерог"
    assert zodiac(date(2000, 1, 20)) == "Водолей"
    assert zodiac(date(2000, 12, 22)) == "Козерог"


def test_profile_validation_and_persistence(client):
    c, _ = client
    assert (
        c.put("/api/profile", json=profile_payload(birth_date="2999-01-01")).status_code
        == 422
    )
    assert (
        c.put("/api/profile", json=profile_payload(birth_date="1899-01-01")).status_code
        == 422
    )
    assert c.put("/api/profile", json=profile_payload(name="   ")).status_code == 422
    assert (
        c.put("/api/profile", json=profile_payload(interests=["unknown"])).status_code
        == 422
    )
    assert c.put("/api/profile", json=profile_payload()).status_code == 200
    assert c.get("/api/profile").json()["interests"] == ["technology"]
    assert c.get("/api/profile").json()["zodiac"] == "Телец"


def test_habits_dates_idempotency_history_and_delete(client):
    c, factory = client
    habit = c.post("/api/habits", json={"title": "Read"}).json()
    path = f"/api/habits/{habit['id']}/completion"
    for _ in range(2):
        assert (
            c.put(path, json={"day": "2026-12-09", "completed": True}).status_code
            == 200
        )
    assert c.get("/api/habits?day=2026-12-09").json()["habits"][0]["completed"] is True
    next_day = c.get("/api/habits?day=2026-12-10").json()
    assert next_day["habits"][0]["completed"] is False
    assert next_day["history"] == {"2026-12-09": 1}
    with factory() as session:
        assert len(session.scalars(select(Completion)).all()) == 1
    assert (
        c.put(path, json={"day": "2026-12-09", "completed": False}).status_code == 200
    )
    assert c.get("/api/habits?day=2026-12-09").json()["history"] == {}
    assert c.delete(f"/api/habits/{habit['id']}").status_code == 200
    assert c.get("/api/habits?day=2026-12-09").json()["habits"] == []
    assert c.put(path, json={"day": "2026-12-09", "completed": True}).status_code == 404


def test_news_interest_reaction_replacement_and_reset(client):
    c, factory = client
    seed_articles(factory)
    c.put("/api/profile", json=profile_payload())
    data = c.get("/api/news").json()
    assert data["articles"][0]["title"] == "Technology fixture"
    technology = data["articles"][0]["id"]
    for _ in range(2):
        data = c.put(f"/api/news/{technology}/feedback", json={"value": 1}).json()
    assert data["weights"]["technology"]["total"] == 4
    assert data["feedback_count"] == 1
    data = c.put(f"/api/news/{technology}/feedback", json={"value": -1}).json()
    assert data["weights"]["technology"]["total"] == 2
    c.put("/api/profile", json=profile_payload(interests=["science"]))
    assert c.get("/api/news").json()["articles"][0]["title"] == "Science fixture"
    data = c.delete("/api/news/adaptation").json()
    assert data["feedback_count"] == 0
    assert data["weights"]["science"]["total"] == 3
    assert data["weights"]["technology"]["total"] == 0
    assert c.put("/api/news/999/feedback", json={"value": 1}).status_code == 404


def test_feedback_limits_and_duplicate_categories():
    feedback = [
        (SimpleNamespace(value=1), ["technology", "technology"]) for _ in range(10)
    ]
    weights = category_weights(["technology"], feedback)
    assert weights["technology"] == {
        "interest": 3,
        "feedback": 3,
        "raw_feedback": 10,
        "total": 6,
    }
    assert (
        category_weights([], [(SimpleNamespace(value=-1), ["science"])] * 10)[
            "science"
        ]["total"]
        == -3
    )


def test_entertainment_requires_action_and_preserves_day(client):
    c, _ = client
    path = "/api/entertainment"
    first = c.get(path + "?day=2026-12-09").json()
    assert first["card"] is None and first["dice"] is None
    assert first["horoscope"] is None
    c.put("/api/profile", json=profile_payload())
    assert c.get(path + "?day=2026-12-09").json()["horoscope"]
    card = c.post(path + "/card?day=2026-12-09").json()["card"]
    assert c.post(path + "/card?day=2026-12-09").json()["card"] == card
    assert c.get(path + "?day=2026-12-10").json()["card"] is None
    for n in range(1, 4):
        result = c.post(path + "/dice?day=2026-12-09").json()
        assert 1 <= result["dice"] <= 6
        assert result["rolls"] == n
    saved = c.get(path + "?day=2026-12-09").json()
    assert saved["dice"] == result["dice"]
    assert saved["affirmation"] == first["affirmation"]


def test_source_failure_keeps_cached_articles(client, monkeypatch):
    c, factory = client
    seed_articles(factory)
    monkeypatch.setattr(
        "app.services.news.fetch_feed", lambda category: (category, [], "Unavailable")
    )
    result = c.post("/api/news/refresh")
    assert result.status_code == 200
    assert len(result.json()["articles"]) == 2
    assert all(s["error"] for s in result.json()["sources"])
    assert len(result.json()["sources"]) == len(FEEDS)


def test_successful_refresh_deduplicates_and_merges_categories(client, monkeypatch):
    c, _ = client

    def fetch(category):
        return (
            category,
            [
                {
                    "title": "Fixture, not real news",
                    "url": "https://example.test/story",
                    "source": "Test fixture",
                    "categories": [category],
                    "published_at": None,
                    "fetched_at": datetime.now(timezone.utc),
                }
            ],
            None,
        )

    monkeypatch.setattr("app.services.news.fetch_feed", fetch)
    c.post("/api/news/refresh")
    data = c.post("/api/news/refresh").json()
    assert len(data["articles"]) == 1
    assert set(data["articles"][0]["categories"]) == set(FEEDS)
    assert all(s["last_success"] and not s["error"] for s in data["sources"])


def test_rss_parser_rejects_bad_links_and_entities():
    feed = b"""<rss><channel><item><title>Fixture</title><link>https://example.test/a?tracking=1</link><pubDate>Wed, 09 Dec 2026 10:00:00 GMT</pubDate></item><item><title>Unsafe</title><link>javascript:alert(1)</link></item></channel></rss>"""
    items = parse_feed(feed, "technology")
    assert len(items) == 1
    assert items[0]["url"] == "https://example.test/a"
    assert items[0]["published_at"].tzinfo is not None
    with pytest.raises(ValueError):
        parse_feed(b"<!DOCTYPE rss><rss/>", "technology")
    with pytest.raises(ValueError):
        parse_feed(b"<rss><channel/></rss>", "technology")
