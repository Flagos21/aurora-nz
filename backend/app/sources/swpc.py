"""Clients and parsers for NOAA SWPC real-time products.

SWPC serves "products" as either a table (a list whose first row is the header)
or a list of objects. The parsers accept both so a format change upstream does not
break ingestion.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from typing import Any

import httpx

from app.timeutil import parse_utc

# Real-time solar wind (RTSW): last ~24 h of 1-minute data from every L1 spacecraft
# (e.g. SWFO-L1, ACE, IMAP). SWPC flags the one it uses operationally as "active".
RTSW_WIND = "/json/rtsw/rtsw_wind_1m.json"
RTSW_MAG = "/json/rtsw/rtsw_mag_1m.json"
KP_FORECAST = "/products/noaa-planetary-k-index-forecast.json"
OVATION = "/json/ovation_aurora_latest.json"


@dataclass(frozen=True)
class KpRecord:
    time: datetime
    kp: float
    kind: str
    noaa_scale: str | None


@dataclass(frozen=True)
class OvationGrid:
    observation_time: datetime
    forecast_time: datetime
    points: list[list[float]]  # [lon, lat, probability]


def _float(value: Any) -> float | None:
    if value is None or value == "":
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def rows_as_dicts(payload: Any) -> list[dict[str, Any]]:
    """Normalise a SWPC product (table or list of objects) to dicts with lowercase keys."""
    if not payload:
        return []
    if isinstance(payload[0], list):
        header = [str(h).lower() for h in payload[0]]
        return [dict(zip(header, row, strict=False)) for row in payload[1:]]
    return [{str(k).lower(): v for k, v in row.items()} for row in payload]


def _active_rows(payload: Any) -> list[dict[str, Any]]:
    rows = rows_as_dicts(payload)
    return [r for r in rows if r.get("active", True)]


def _minute(value: str) -> datetime:
    return parse_utc(value).replace(second=0, microsecond=0)


def parse_solar_wind(wind: Any, mag: Any) -> list[dict[str, Any]]:
    """Join plasma and magnetic field samples from the active spacecraft, per minute."""
    merged: dict[datetime, dict[str, Any]] = {}
    for row in _active_rows(wind):
        t = _minute(row["time_tag"])
        merged.setdefault(t, {"time": t}).update(
            source=row.get("source"),
            speed=_float(row.get("proton_speed", row.get("speed"))),
            density=_float(row.get("proton_density", row.get("density"))),
            temperature=_float(row.get("proton_temperature", row.get("temperature"))),
        )
    for row in _active_rows(mag):
        t = _minute(row["time_tag"])
        merged.setdefault(t, {"time": t}).update(
            bx=_float(row.get("bx_gsm")),
            by=_float(row.get("by_gsm")),
            bz=_float(row.get("bz_gsm")),
            bt=_float(row.get("bt")),
        )
    return [merged[t] for t in sorted(merged)]


def parse_kp_forecast(payload: Any) -> list[KpRecord]:
    records = []
    for row in rows_as_dicts(payload):
        kp = _float(row.get("kp"))
        if kp is None:
            continue
        scale = row.get("noaa_scale")
        records.append(
            KpRecord(
                time=parse_utc(row["time_tag"]),
                kp=kp,
                kind=str(row.get("observed") or "predicted").lower(),
                noaa_scale=str(scale) if scale else None,
            )
        )
    return records


def parse_ovation(payload: dict[str, Any], max_latitude: float = -30.0) -> OvationGrid:
    """Keep only southern-hemisphere points poleward of max_latitude with non-zero probability."""
    points = [
        [float(lon), float(lat), float(prob)]
        for lon, lat, prob in payload["coordinates"]
        if lat <= max_latitude and prob > 0
    ]
    return OvationGrid(
        observation_time=parse_utc(payload["Observation Time"]),
        forecast_time=parse_utc(payload["Forecast Time"]),
        points=points,
    )


class SwpcClient:
    def __init__(self, base_url: str, timeout: float = 20.0, client: httpx.Client | None = None):
        self._client = client or httpx.Client(base_url=base_url, timeout=timeout)

    def _get(self, path: str) -> Any:
        response = self._client.get(path)
        response.raise_for_status()
        return response.json()

    def solar_wind(self) -> list[dict[str, Any]]:
        return parse_solar_wind(self._get(RTSW_WIND), self._get(RTSW_MAG))

    def kp_forecast(self) -> list[KpRecord]:
        return parse_kp_forecast(self._get(KP_FORECAST))

    def ovation(self, max_latitude: float = -30.0) -> OvationGrid:
        return parse_ovation(self._get(OVATION), max_latitude)

    def close(self) -> None:
        self._client.close()
