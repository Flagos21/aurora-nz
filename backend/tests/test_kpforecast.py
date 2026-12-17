import httpx
import pytest
import respx
from fastapi.testclient import TestClient

from app.api.main import app, get_kp_forecaster
from app.sources.kpforecast import KpForecastClient


@pytest.fixture
def lstm(load_fixture):
    return load_fixture("kp-forecast-lstm.json")


@respx.mock(base_url="http://kp.test")
def test_client_caches_and_serves_stale_on_outage(respx_mock, lstm):
    route = respx_mock.get("/forecast")
    route.side_effect = [httpx.Response(200, json=lstm), httpx.Response(503)]
    client = KpForecastClient("http://kp.test", ttl_s=0)
    first = client.forecast()
    assert client.forecast() == first
    assert route.call_count == 2


@respx.mock(base_url="http://kp.test")
def test_client_raises_without_cache(respx_mock):
    respx_mock.get("/forecast").mock(return_value=httpx.Response(503))
    with pytest.raises(httpx.HTTPError):
        KpForecastClient("http://kp.test").forecast()


@respx.mock(base_url="http://kp.test")
def test_forecast_endpoint(respx_mock, lstm):
    respx_mock.get("/forecast").mock(return_value=httpx.Response(200, json=lstm))
    app.dependency_overrides[get_kp_forecaster] = lambda: KpForecastClient("http://kp.test")
    try:
        body = TestClient(app).get("/api/v1/forecast").json()
    finally:
        app.dependency_overrides.clear()
    assert body["model"] == "lstm"
    assert len(body["forecast"]) == 8
    assert body["forecast"][0]["time"].endswith("Z")
    assert body["summary"]["aurora_level"] == "unlikely"


def test_forecast_endpoint_when_not_configured():
    app.dependency_overrides[get_kp_forecaster] = lambda: None
    try:
        response = TestClient(app).get("/api/v1/forecast")
    finally:
        app.dependency_overrides.clear()
    assert response.status_code == 503
