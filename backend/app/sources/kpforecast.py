"""Client for the kp-forecast service (github.com/Flagos21/kp-forecast), an LSTM Kp forecaster."""

from __future__ import annotations

import time
from typing import Any

import httpx


class KpForecastClient:
    def __init__(
        self, base_url: str, timeout: float = 10.0, ttl_s: float = 300.0, client=None
    ) -> None:
        self._client = client or httpx.Client(base_url=base_url, timeout=timeout)
        self._ttl = ttl_s
        self._cached: tuple[float, dict[str, Any]] | None = None

    def forecast(self) -> dict[str, Any]:
        """Latest forecast; serves the cached copy for ttl_s, and when the service is down."""
        now = time.monotonic()
        if self._cached and now - self._cached[0] < self._ttl:
            return self._cached[1]
        try:
            response = self._client.get("/forecast")
            response.raise_for_status()
        except httpx.HTTPError:
            if self._cached:
                return self._cached[1]
            raise
        self._cached = (now, response.json())
        return self._cached[1]
