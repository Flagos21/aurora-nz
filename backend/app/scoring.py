"""Scores for a set of places at a given time, shared by the API and the alert job."""

from __future__ import annotations

import logging
from dataclasses import asdict
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.astro import sky_conditions
from app.locations import Location
from app.models import OvationSnapshot
from app.schemas import LocationOut, ScoreOut
from app.score import visibility_score
from app.sources.openmeteo import CloudProvider, CloudSeries

log = logging.getLogger(__name__)


def latest_ovation(session: Session) -> OvationSnapshot | None:
    return session.scalar(select(OvationSnapshot).order_by(OvationSnapshot.observation_time.desc()))


def _cloud_at(series: CloudSeries | None, when: datetime) -> float | None:
    if not series:
        return None
    return series.get(when.replace(minute=0, second=0, microsecond=0))


def compute_scores(
    session: Session,
    clouds: CloudProvider,
    targets: list[tuple[float, float, Location | None]],
    when: datetime,
) -> list[ScoreOut]:
    ovation = latest_ovation(session)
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
