from datetime import datetime
from typing import Annotated

from pydantic import AfterValidator, BaseModel, ConfigDict

from app.timeutil import as_aware

# Stored as naive UTC; always serialised with an explicit +00:00 offset.
UtcDatetime = Annotated[datetime, AfterValidator(as_aware)]


class SolarWindOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    time: UtcDatetime
    source: str | None
    speed: float | None
    density: float | None
    temperature: float | None
    bx: float | None
    by: float | None
    bz: float | None
    bt: float | None


class KpOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    time: UtcDatetime
    kp: float
    kind: str
    noaa_scale: str | None


class NowOut(BaseModel):
    solar_wind: SolarWindOut | None
    kp_latest: KpOut | None
    kp_max_next_24h: KpOut | None
    ovation_observation_time: UtcDatetime | None
    ovation_forecast_time: UtcDatetime | None


class LocationOut(BaseModel):
    slug: str
    name: str
    lat: float
    lon: float
    note: str


class BestViewOut(BaseModel):
    lat: float
    lon: float
    probability: float
    distance_km: float
    elevation_deg: float


class ScoreOut(BaseModel):
    lat: float
    lon: float
    at: UtcDatetime
    location: LocationOut | None = None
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
    best_view: BestViewOut | None
    ovation_observation_time: UtcDatetime | None


class OvationOut(BaseModel):
    observation_time: UtcDatetime
    forecast_time: UtcDatetime
    points: list[list[float]]  # [longitude 0-360, latitude, probability %]


class KpForecastPoint(BaseModel):
    time: UtcDatetime
    kp: float
    p_storm: float  # probability that Kp >= 5 (G1 storm) in this 3-hour block


class KpObserved(BaseModel):
    time: UtcDatetime
    kp: float


class KpForecastSummary(BaseModel):
    peak_kp: float
    peak_time: UtcDatetime
    max_storm_probability: float
    aurora_level: str
    aurora_message: str


class KpForecastOut(BaseModel):
    issued_at: UtcDatetime
    model: str
    last_observed: KpObserved
    forecast: list[KpForecastPoint]
    summary: KpForecastSummary
