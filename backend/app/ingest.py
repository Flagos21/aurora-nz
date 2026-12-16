"""Fetch SWPC products and store them. Each function is idempotent (upserts by time)."""

from __future__ import annotations

import logging
from datetime import timedelta

from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.models import KpIndex, OvationSnapshot, SolarWind
from app.sources.swpc import SwpcClient

log = logging.getLogger(__name__)


def ingest_solar_wind(session: Session, swpc: SwpcClient) -> int:
    rows = swpc.solar_wind()
    for row in rows:
        session.merge(SolarWind(**row))
    session.commit()
    log.info("solar wind: upserted %d samples", len(rows))
    return len(rows)


def ingest_kp(session: Session, swpc: SwpcClient) -> int:
    records = swpc.kp_forecast()
    for r in records:
        session.merge(KpIndex(time=r.time, kp=r.kp, kind=r.kind, noaa_scale=r.noaa_scale))
    session.commit()
    log.info("kp: upserted %d records", len(records))
    return len(records)


def ingest_ovation(
    session: Session,
    swpc: SwpcClient,
    max_latitude: float = -30.0,
    retention: timedelta = timedelta(hours=6),
) -> int:
    """Store the latest OVATION grid and drop snapshots older than retention (grids are large)."""
    grid = swpc.ovation(max_latitude)
    session.merge(
        OvationSnapshot(
            observation_time=grid.observation_time,
            forecast_time=grid.forecast_time,
            points=grid.points,
        )
    )
    session.execute(
        delete(OvationSnapshot).where(
            OvationSnapshot.observation_time < grid.observation_time - retention
        )
    )
    session.commit()
    log.info("ovation: stored %s with %d points", grid.observation_time, len(grid.points))
    return len(grid.points)
