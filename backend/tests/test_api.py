from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.main import app, get_cloud_provider
from app.db import Base, get_session
from app.ingest import ingest_kp, ingest_ovation, ingest_solar_wind
from app.sources.swpc import SwpcClient, parse_kp_forecast, parse_ovation, parse_solar_wind

# Invercargill at local midnight in winter: dark, so the score is driven by aurora and cloud.
WINTER_NIGHT = datetime(2026, 6, 20, 12, 0)


class FakeSwpc(SwpcClient):
    def __init__(self, load):
        self.load = load

    def solar_wind(self):
        return parse_solar_wind(self.load("rtsw-wind-1m.json"), self.load("rtsw-mag-1m.json"))

    def kp_forecast(self):
        return parse_kp_forecast(self.load("kp-forecast.json"))

    def ovation(self, max_latitude=-30.0):
        return parse_ovation(self.load("ovation.json"), max_latitude)


class FakeClouds:
    def __init__(self, cover=10.0, fail=False):
        self.cover, self.fail = cover, fail

    def cloud_cover(self, coords):
        if self.fail:
            raise RuntimeError("open-meteo down")
        hour = WINTER_NIGHT
        return [{hour + timedelta(hours=h): self.cover for h in range(-2, 3)} for _ in coords]


@pytest.fixture
def session_factory(load_fixture):
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, expire_on_commit=False)
    swpc = FakeSwpc(load_fixture)
    with factory() as session:
        ingest_solar_wind(session, swpc)
        ingest_kp(session, swpc)
        ingest_ovation(session, swpc)
    return factory


@pytest.fixture
def client(session_factory):
    def override_session():
        with session_factory() as session:
            yield session

    app.dependency_overrides[get_session] = override_session
    app.dependency_overrides[get_cloud_provider] = lambda: FakeClouds()
    yield TestClient(app)
    app.dependency_overrides.clear()


def test_ingest_is_idempotent(session_factory, load_fixture):
    with session_factory() as session:
        assert ingest_solar_wind(session, FakeSwpc(load_fixture)) == 4
        assert ingest_solar_wind(session, FakeSwpc(load_fixture)) == 4
        from app.models import SolarWind

        assert session.query(SolarWind).count() == 4


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}


def test_locations(client):
    slugs = [loc["slug"] for loc in client.get("/api/v1/locations").json()]
    assert "lake-tekapo" in slugs and slugs[0] == "stewart-island"


def test_now_reports_latest_sample(client):
    body = client.get("/api/v1/now").json()
    # 18:23 has only a magnetometer sample, so the newest complete minute is 18:22.
    assert body["solar_wind"]["time"] == "2026-12-16T18:22:00Z"
    assert body["solar_wind"]["speed"] == 382.6
    assert body["solar_wind"]["bz"] == 3.0
    assert body["solar_wind"]["source"] == "SOLAR1"
    assert body["ovation_observation_time"] == "2026-12-16T10:05:00Z"


def test_score_for_invercargill_on_a_dark_night(client):
    body = client.get(
        "/api/v1/score", params={"lat": -46.41, "lon": 168.35, "at": WINTER_NIGHT.isoformat()}
    ).json()
    assert body["darkness"] == 1.0
    assert body["cloud_cover"] == 10.0
    assert body["best_view"]["lat"] <= -50
    assert 0 < body["score"] <= 100


def test_score_locations_orders_south_to_north(client):
    body = client.get("/api/v1/score/locations", params={"at": WINTER_NIGHT.isoformat()}).json()
    assert len(body) == 8
    by_slug = {row["location"]["slug"]: row["score"] for row in body}
    assert by_slug["stewart-island"] >= by_slug["auckland"]


def test_score_unknown_location(client):
    assert client.get("/api/v1/score/locations/narnia").status_code == 404


def test_score_survives_cloud_outage(client):
    app.dependency_overrides[get_cloud_provider] = lambda: FakeClouds(fail=True)
    body = client.get("/api/v1/score/locations/dunedin").json()
    assert body["cloud_cover"] is None


def test_score_rejects_northern_hemisphere(client):
    assert client.get("/api/v1/score", params={"lat": 45, "lon": 170}).status_code == 422


def test_ovation_defaults_to_new_zealand_region(client):
    body = client.get("/api/v1/ovation").json()
    assert body["observation_time"] == "2026-12-16T10:05:00Z"
    # The fixture's point at longitude 10 is outside the NZ box.
    assert body["points"] and all(140 <= lon <= 200 for lon, _, _ in body["points"])
    strong = client.get("/api/v1/ovation", params={"min_probability": 50}).json()
    assert strong["points"] == [[170.0, -62.0, 60.0]]


def test_ovation_without_data_is_503(client, session_factory):
    from app.models import OvationSnapshot

    with session_factory() as session:
        session.query(OvationSnapshot).delete()
        session.commit()
    assert client.get("/api/v1/ovation").status_code == 503
