import json
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.db import Base
from app.ingest import ingest_kp, ingest_ovation, ingest_solar_wind
from app.sources.swpc import SwpcClient, parse_kp_forecast, parse_ovation, parse_solar_wind

FIXTURES = Path(__file__).parent / "fixtures"


@pytest.fixture
def load_fixture():
    def _load(name: str):
        return json.loads((FIXTURES / name).read_text())

    return _load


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
