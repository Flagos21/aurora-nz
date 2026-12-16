from datetime import datetime

import httpx
import respx

from app.sources.openmeteo import OpenMeteoClient, parse_cloud_cover

ONE = {"hourly": {"time": ["2026-12-16T10:00", "2026-12-16T11:00"], "cloud_cover": [20, None]}}


def test_parse_single_and_multiple_locations():
    assert parse_cloud_cover(ONE) == [{datetime(2026, 12, 16, 10): 20.0}]
    assert len(parse_cloud_cover([ONE, ONE])) == 2


@respx.mock
def test_client_batches_and_caches():
    route = respx.get("https://meteo.test/v1/forecast").mock(
        return_value=httpx.Response(200, json=[ONE, ONE])
    )
    client = OpenMeteoClient("https://meteo.test/v1/forecast")
    coords = [(-46.41, 168.35), (-45.88, 170.5)]
    assert len(client.cloud_cover(coords)) == 2
    assert len(client.cloud_cover(coords)) == 2
    assert route.call_count == 1
    assert route.calls[0].request.url.params["latitude"] == "-46.41,-45.88"


@respx.mock
def test_client_serves_stale_data_when_rate_limited():
    route = respx.get("https://meteo.test/v1/forecast")
    route.side_effect = [httpx.Response(200, json=ONE), httpx.Response(429)]
    client = OpenMeteoClient("https://meteo.test/v1/forecast", ttl_s=0)
    first = client.cloud_cover([(-46.41, 168.35)])
    assert client.cloud_cover([(-46.41, 168.35)]) == first
