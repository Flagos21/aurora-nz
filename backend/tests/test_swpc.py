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


def test_parse_solar_wind_joins_plasma_and_mag(load_fixture):
    rows = parse_solar_wind(load_fixture("plasma-2-hour.json"), load_fixture("mag-2-hour.json"))
    assert len(rows) == 3
    first = rows[0]
    assert first["time"] == datetime(2026, 12, 16, 10, 0)
    assert first["speed"] == 612.4
    assert first["bz"] == -12.3
    assert rows[2]["speed"] is None and rows[2]["bz"] == -15.1


def test_parse_kp_forecast(load_fixture):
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
    respx_mock.get("/products/solar-wind/plasma-2-hour.json").mock(
        return_value=httpx.Response(200, json=load_fixture("plasma-2-hour.json"))
    )
    respx_mock.get("/products/solar-wind/mag-2-hour.json").mock(
        return_value=httpx.Response(200, json=load_fixture("mag-2-hour.json"))
    )
    client = SwpcClient("https://swpc.test")
    assert len(client.solar_wind()) == 3
