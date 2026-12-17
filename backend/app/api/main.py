from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from dataclasses import asdict
from datetime import datetime, timedelta
from functools import lru_cache
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.astro import sky_conditions
from app.config import get_settings
from app.db import get_session, init_db
from app.locations import BY_SLUG, LOCATIONS, Location
from app.models import KpIndex, OvationSnapshot, SolarWind
from app.schemas import (
    KpForecastOut,
    KpOut,
    LocationOut,
    NowOut,
    OvationOut,
    ScoreOut,
    SolarWindOut,
)
from app.score import visibility_score
from app.sources.kpforecast import KpForecastClient
from app.sources.openmeteo import CloudProvider, CloudSeries, OpenMeteoClient
from app.timeutil import to_naive_utc, utcnow

log = logging.getLogger(__name__)
SessionDep = Annotated[Session, Depends(get_session)]


@lru_cache
def get_cloud_provider() -> CloudProvider:
    settings = get_settings()
    return OpenMeteoClient(settings.open_meteo_url, settings.http_timeout_s)


CloudDep = Annotated[CloudProvider, Depends(get_cloud_provider)]


@lru_cache
def get_kp_forecaster() -> KpForecastClient | None:
    settings = get_settings()
    if not settings.kp_forecast_url:
        return None
    return KpForecastClient(settings.kp_forecast_url, ttl_s=settings.kp_forecast_ttl_s)


ForecasterDep = Annotated[KpForecastClient | None, Depends(get_kp_forecaster)]


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="Aurora NZ API",
    version="0.1.0",
    description="Aurora australis visibility nowcast for New Zealand from open space weather data.",
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origins,
    allow_methods=["GET"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/api/v1/now", response_model=NowOut)
def now(session: SessionDep) -> NowOut:
    current = utcnow()
    # Plasma and magnetometer minutes arrive separately; prefer the newest complete sample.
    latest = select(SolarWind).order_by(SolarWind.time.desc())
    wind = session.scalar(
        latest.where(SolarWind.speed.is_not(None), SolarWind.bz.is_not(None))
    ) or session.scalar(latest)
    kp_latest = session.scalar(
        select(KpIndex)
        .where(KpIndex.kind != "predicted", KpIndex.time <= current)
        .order_by(KpIndex.time.desc())
    )
    kp_next = session.scalar(
        select(KpIndex)
        .where(
            KpIndex.time > current - timedelta(hours=3),
            KpIndex.time <= current + timedelta(hours=24),
        )
        .order_by(KpIndex.kp.desc(), KpIndex.time)
    )
    ovation = _latest_ovation(session)
    return NowOut(
        solar_wind=SolarWindOut.model_validate(wind) if wind else None,
        kp_latest=KpOut.model_validate(kp_latest) if kp_latest else None,
        kp_max_next_24h=KpOut.model_validate(kp_next) if kp_next else None,
        ovation_observation_time=ovation.observation_time if ovation else None,
        ovation_forecast_time=ovation.forecast_time if ovation else None,
    )


@app.get("/api/v1/forecast", response_model=KpForecastOut)
def forecast(forecaster: ForecasterDep):
    """Next-24 h Kp forecast from the LSTM model in the kp-forecast service."""
    if forecaster is None:
        raise HTTPException(503, "Kp forecast service is not configured")
    try:
        return forecaster.forecast()
    except Exception as exc:
        log.warning("kp-forecast unavailable", exc_info=True)
        raise HTTPException(503, "Kp forecast service is unavailable") from exc


@app.get("/api/v1/solar-wind", response_model=list[SolarWindOut])
def solar_wind(session: SessionDep, hours: Annotated[int, Query(ge=1, le=168)] = 24):
    since = utcnow() - timedelta(hours=hours)
    return session.scalars(
        select(SolarWind).where(SolarWind.time >= since).order_by(SolarWind.time)
    ).all()


@app.get("/api/v1/kp", response_model=list[KpOut])
def kp(session: SessionDep, days: Annotated[int, Query(ge=1, le=30)] = 3):
    since = utcnow() - timedelta(days=days)
    query = select(KpIndex).where(KpIndex.time >= since).order_by(KpIndex.time)
    return session.scalars(query).all()


@app.get("/api/v1/ovation", response_model=OvationOut)
def ovation(
    session: SessionDep,
    lat_min: Annotated[float, Query(ge=-90, le=0)] = -75,
    lat_max: Annotated[float, Query(ge=-90, le=0)] = -30,
    lon_min: Annotated[float, Query(ge=0, le=360)] = 140,
    lon_max: Annotated[float, Query(ge=0, le=360)] = 200,
    min_probability: Annotated[float, Query(ge=0, le=100)] = 1,
) -> OvationOut:
    """Latest OVATION aurora probability grid. Defaults to the region around New Zealand.

    Longitudes are 0-360 (east), so the box can cross the antimeridian (e.g. 140-200).
    """
    snapshot = _latest_ovation(session)
    if snapshot is None:
        raise HTTPException(503, "No OVATION data ingested yet")
    points = [
        p
        for p in snapshot.points
        if lat_min <= p[1] <= lat_max and lon_min <= p[0] <= lon_max and p[2] >= min_probability
    ]
    return OvationOut(
        observation_time=snapshot.observation_time,
        forecast_time=snapshot.forecast_time,
        points=points,
    )


@app.get("/api/v1/locations", response_model=list[LocationOut])
def locations() -> list[LocationOut]:
    return [LocationOut(**asdict(loc)) for loc in LOCATIONS]


@app.get("/api/v1/score", response_model=ScoreOut)
def score(
    session: SessionDep,
    clouds: CloudDep,
    lat: Annotated[float, Query(ge=-90, le=0, description="Southern hemisphere latitude")],
    lon: Annotated[float, Query(ge=-180, le=360)],
    at: datetime | None = None,
) -> ScoreOut:
    when = to_naive_utc(at) if at else utcnow()
    return _scores(session, clouds, [(lat, lon, None)], when)[0]


@app.get("/api/v1/score/locations", response_model=list[ScoreOut])
def score_locations(session: SessionDep, clouds: CloudDep, at: datetime | None = None):
    when = to_naive_utc(at) if at else utcnow()
    return _scores(session, clouds, [(loc.lat, loc.lon, loc) for loc in LOCATIONS], when)


@app.get("/api/v1/score/locations/{slug}", response_model=ScoreOut)
def score_location(slug: str, session: SessionDep, clouds: CloudDep, at: datetime | None = None):
    loc = BY_SLUG.get(slug)
    if loc is None:
        raise HTTPException(404, f"Unknown location {slug!r}")
    when = to_naive_utc(at) if at else utcnow()
    return _scores(session, clouds, [(loc.lat, loc.lon, loc)], when)[0]


def _latest_ovation(session: Session) -> OvationSnapshot | None:
    return session.scalar(select(OvationSnapshot).order_by(OvationSnapshot.observation_time.desc()))


def _cloud_at(series: CloudSeries | None, when: datetime) -> float | None:
    if not series:
        return None
    return series.get(when.replace(minute=0, second=0, microsecond=0))


def _scores(
    session: Session,
    clouds: CloudProvider,
    targets: list[tuple[float, float, Location | None]],
    when: datetime,
) -> list[ScoreOut]:
    ovation = _latest_ovation(session)
    points = ovation.points if ovation else []
    try:
        cloud_series: list[CloudSeries | None] = list(
            clouds.cloud_cover([(lat, lon) for lat, lon, _ in targets])
        )
    except Exception:
        log.warning("cloud cover unavailable; scoring without it", exc_info=True)
        cloud_series = [None] * len(targets)

    results = []
    for (lat, lon, loc), series in zip(targets, cloud_series, strict=True):
        breakdown = visibility_score(
            lat, lon, points, sky_conditions(lat, lon, when), _cloud_at(series, when)
        )
        results.append(
            ScoreOut(
                lat=lat,
                lon=lon,
                at=when,
                location=LocationOut(**asdict(loc)) if loc else None,
                ovation_observation_time=ovation.observation_time if ovation else None,
                **asdict(breakdown),
            )
        )
    return results
