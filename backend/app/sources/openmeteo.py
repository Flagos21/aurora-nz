"""Hourly cloud cover from Open-Meteo (free, no API key)."""

from __future__ import annotations

import time
from collections.abc import Sequence
from datetime import datetime
from typing import Any, Protocol

import httpx

from app.timeutil import parse_utc

CloudSeries = dict[datetime, float]  # naive UTC hour -> total cloud cover %


class CloudProvider(Protocol):
    def cloud_cover(self, coords: Sequence[tuple[float, float]]) -> list[CloudSeries]: ...


def parse_cloud_cover(payload: Any) -> list[CloudSeries]:
    """Open-Meteo returns one object for a single location and a list for several."""
    items = payload if isinstance(payload, list) else [payload]
    series = []
    for item in items:
        hourly = item["hourly"]
        series.append(
            {
                parse_utc(t): float(c)
                for t, c in zip(hourly["time"], hourly["cloud_cover"], strict=True)
                if c is not None
            }
        )
    return series


class OpenMeteoClient:
    """Fetches cloud cover for many coordinates in one request, with a small TTL cache."""

    def __init__(
        self,
        url: str,
        timeout: float = 20.0,
        ttl_s: float = 900.0,
        client: httpx.Client | None = None,
    ):
        self._url = url
        self._client = client or httpx.Client(timeout=timeout)
        self._ttl = ttl_s
        self._cache: dict[tuple[float, float], tuple[float, CloudSeries]] = {}

    def cloud_cover(self, coords: Sequence[tuple[float, float]]) -> list[CloudSeries]:
        now = time.monotonic()
        keys = [(round(lat, 2), round(lon, 2)) for lat, lon in coords]
        missing = [k for k in dict.fromkeys(keys) if not self._fresh(k, now)]
        if missing:
            try:
                fetched = self._fetch(missing)
            except httpx.HTTPError:
                # Open-Meteo rate-limits shared IPs; serve stale data rather than nothing.
                if all(k in self._cache for k in keys):
                    return [self._cache[k][1] for k in keys]
                raise
            for key, series in zip(missing, fetched, strict=True):
                self._cache[key] = (now, series)
        return [self._cache[k][1] for k in keys]

    def _fetch(self, coords: list[tuple[float, float]]) -> list[CloudSeries]:
        response = self._client.get(
            self._url,
            params={
                "latitude": ",".join(str(lat) for lat, _ in coords),
                "longitude": ",".join(str(lon) for _, lon in coords),
                "hourly": "cloud_cover",
                "timezone": "GMT",
                "past_days": 1,
                "forecast_days": 2,
            },
        )
        response.raise_for_status()
        return parse_cloud_cover(response.json())

    def _fresh(self, key: tuple[float, float], now: float) -> bool:
        hit = self._cache.get(key)
        return hit is not None and now - hit[0] < self._ttl
