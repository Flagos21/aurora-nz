from datetime import datetime

import httpx
import respx

from app.sources.swpc import (
    SwpcClient,
    parse_kp_forecast,
    parse_ovation,
    parse_solar_wind,
    rows_as_dicts,
)


def test_rows_as_dicts_accepts_tables_and_objects():
    table = [["time_tag", "Kp"], ["2026-12-16 00:00:00", "3"]]
    objects = [{"time_tag": "2026-12-16 00:00:00", "Kp": 3}]
    assert rows_as_dicts(table) == [{"time_tag": "2026-12-16 00:00:00", "kp": "3"}]
    assert rows_as_dicts(objects) == [{"time_tag": "2026-12-16 00:00:00", "kp": 3}]
    assert rows_as_dicts([]) == []


def test_parse_solar_wind_uses_active_spacecraft_only(load_fixture):
    rows = parse_solar_wind(load_fixture("rtsw-wind-1m.json"), load_fixture("rtsw-mag-1m.json"))
    assert [r["time"] for r in rows] == [datetime(2026, 12, 16, 18, m) for m in (20, 21, 22, 23)]
    at_1822 = rows[2]
    assert at_1822["source"] == "SOLAR1"
    assert at_1822["speed"] == 382.6  # SOLAR1, not the inactive ACE sample
    assert at_1822["bz"] == 3.0  # SOLAR1, not the inactive IMAP sample
    # 18:23 only has a magnetometer sample so far.
    assert "speed" not in rows[3] and rows[3]["bz"] == 3.08


def test_parse_kp_forecast_objects(load_fixture):
    records = parse_kp_forecast(load_fixture("kp-forecast-objects.json"))
    assert [r.kind for r in records] == [
        "observed",
        "observed",
        "estimated",
        "predicted",
        "predicted",
    ]
    assert records[0].time == datetime(2026, 12, 16, 12)


def test_parse_kp_forecast_table(load_fixture):
    records = parse_kp_forecast(load_fixture("kp-forecast.json"))
    assert [r.kind for r in records] == ["observed", "estimated", "predicted", "predicted"]
    assert records[2].kp == 7.0 and records[2].noaa_scale == "G3"
    assert records[3].noaa_scale is None


def test_parse_ovation_keeps_southern_nonzero_points(load_fixture):
    grid = parse_ovation(load_fixture("ovation.json"), max_latitude=-30)
    assert grid.observation_time == datetime(2026, 12, 16, 10, 5)
    assert [170, 65, 40] not in grid.points
    assert all(lat <= -30 and prob > 0 for _, lat, prob in grid.points)
    assert len(grid.points) == 5


@respx.mock(base_url="https://swpc.test")
def test_client_fetches_solar_wind(respx_mock, load_fixture):
    respx_mock.get("/json/rtsw/rtsw_wind_1m.json").mock(
        return_value=httpx.Response(200, json=load_fixture("rtsw-wind-1m.json"))
    )
    respx_mock.get("/json/rtsw/rtsw_mag_1m.json").mock(
        return_value=httpx.Response(200, json=load_fixture("rtsw-mag-1m.json"))
    )
    client = SwpcClient("https://swpc.test")
    assert len(client.solar_wind()) == 4
