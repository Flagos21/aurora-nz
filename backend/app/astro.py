"""Sun and moon geometry for an observer, using astral (no ephemeris download needed)."""

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime

from astral import Observer, moon, sun

from app.timeutil import as_aware

SYNODIC_MONTH_DAYS = 29.530588


@dataclass(frozen=True)
class SkyConditions:
    sun_elevation: float  # degrees
    moon_elevation: float  # degrees
    moon_illumination: float  # 0 (new) .. 1 (full)


def moon_illumination(phase_days: float) -> float:
    """Illuminated fraction from astral's phase (0 = new, ~14.77 = full)."""
    return (1 - math.cos(2 * math.pi * phase_days / SYNODIC_MONTH_DAYS)) / 2


def sky_conditions(lat: float, lon: float, at: datetime) -> SkyConditions:
    observer = Observer(latitude=lat, longitude=lon)
    when = as_aware(at)
    return SkyConditions(
        sun_elevation=sun.elevation(observer, when),
        moon_elevation=moon.elevation(observer, when),
        moon_illumination=moon_illumination(moon.phase(when.date())),
    )
