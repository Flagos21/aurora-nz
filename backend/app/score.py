"""Aurora Visibility Score: how likely you are to see the aurora australis from a place, now.

The score (0-100) is the product of four factors, each between 0 and 1:

* geomagnetic: OVATION aurora probability in the part of the oval you can actually see.
  Aurora seen from New Zealand sits low on the southern horizon, so each grid cell is
  weighted by how high above the horizon emission at ``AURORA_ALTITUDE_KM`` would appear.
* darkness: 0 in daylight or civil twilight, 1 once the sun is 18 degrees below the horizon.
* moon: a bright moon high in the sky washes out faint aurora.
* cloud: clear sky fraction from the hourly cloud-cover forecast.
"""

from __future__ import annotations

import math
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

from app.astro import SkyConditions

EARTH_RADIUS_KM = 6371.0
AURORA_ALTITUDE_KM = 200.0  # upper part of the green/red emission, seen from far away
MIN_ELEVATION_DEG = 2.0  # below this the horizon, hills and haze hide it
FULL_ELEVATION_DEG = 15.0  # at or above this the cell counts fully


@dataclass(frozen=True)
class BestView:
    lat: float
    lon: float
    probability: float
    distance_km: float
    elevation_deg: float


@dataclass(frozen=True)
class ScoreBreakdown:
    score: float
    rating: str
    geomagnetic: float
    darkness: float
    moon: float
    cloud: float
    sun_elevation: float
    moon_elevation: float
    moon_illumination: float
    cloud_cover: float | None
    best_view: BestView | None


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(a))


def elevation_angle_deg(distance_km: float, altitude_km: float = AURORA_ALTITUDE_KM) -> float:
    """Elevation above the horizon of a point at altitude_km, distance_km away along the ground."""
    theta = distance_km / EARTH_RADIUS_KM
    r = EARTH_RADIUS_KM + altitude_km
    return math.degrees(math.atan2(r * math.cos(theta) - EARTH_RADIUS_KM, r * math.sin(theta)))


def elevation_weight(elevation_deg: float) -> float:
    if elevation_deg <= MIN_ELEVATION_DEG:
        return 0.0
    return min(1.0, (elevation_deg - MIN_ELEVATION_DEG) / (FULL_ELEVATION_DEG - MIN_ELEVATION_DEG))


def geomagnetic_factor(
    points: Iterable[Sequence[float]], lat: float, lon: float
) -> tuple[float, BestView | None]:
    """Best visibility-weighted OVATION probability (0-1) among cells poleward of the observer."""
    best_value, best = 0.0, None
    for p_lon, p_lat, prob in points:
        if p_lat > lat or prob <= 0:
            continue
        distance = haversine_km(lat, lon, p_lat, p_lon)
        elevation = elevation_angle_deg(distance)
        value = prob / 100.0 * elevation_weight(elevation)
        if value > best_value:
            best_value = value
            best = BestView(p_lat, p_lon, prob, round(distance, 1), round(elevation, 1))
    return best_value, best


def darkness_factor(sun_elevation: float) -> float:
    if sun_elevation >= -6:
        return 0.0
    if sun_elevation <= -18:
        return 1.0
    return (-6 - sun_elevation) / 12


def moon_factor(moon_elevation: float, illumination: float) -> float:
    if moon_elevation <= 0:
        return 1.0
    return 1.0 - 0.5 * illumination * min(1.0, moon_elevation / 30)


def cloud_factor(cloud_cover: float | None) -> float:
    if cloud_cover is None:
        return 1.0  # unknown: do not hide the geomagnetic signal
    return max(0.0, 1.0 - cloud_cover / 100)


def rating(score: float) -> str:
    if score >= 60:
        return "excellent"
    if score >= 30:
        return "good"
    if score >= 10:
        return "possible"
    return "unlikely"


def visibility_score(
    lat: float,
    lon: float,
    points: Iterable[Sequence[float]],
    sky: SkyConditions,
    cloud_cover: float | None,
) -> ScoreBreakdown:
    geo, best = geomagnetic_factor(points, lat, lon)
    dark = darkness_factor(sky.sun_elevation)
    lunar = moon_factor(sky.moon_elevation, sky.moon_illumination)
    clear = cloud_factor(cloud_cover)
    score = round(100 * geo * dark * lunar * clear, 1)
    return ScoreBreakdown(
        score=score,
        rating=rating(score),
        geomagnetic=round(geo, 3),
        darkness=round(dark, 3),
        moon=round(lunar, 3),
        cloud=round(clear, 3),
        sun_elevation=round(sky.sun_elevation, 1),
        moon_elevation=round(sky.moon_elevation, 1),
        moon_illumination=round(sky.moon_illumination, 2),
        cloud_cover=cloud_cover,
        best_view=best,
    )
