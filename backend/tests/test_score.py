import pytest

from app.astro import SkyConditions, moon_illumination
from app.score import (
    darkness_factor,
    elevation_angle_deg,
    geomagnetic_factor,
    haversine_km,
    moon_factor,
    rating,
    visibility_score,
)

DARK_NO_MOON = SkyConditions(sun_elevation=-25, moon_elevation=-10, moon_illumination=0.5)


def test_haversine_one_degree_of_latitude():
    assert haversine_km(-46, 168, -47, 168) == pytest.approx(111.2, abs=0.5)


def test_elevation_angle_drops_below_horizon_far_away():
    assert elevation_angle_deg(0.001) == pytest.approx(90, abs=0.1)
    assert elevation_angle_deg(500) > 10
    # 200 km high emission sinks below the horizon roughly 1,600 km away.
    assert elevation_angle_deg(1500) > 0 > elevation_angle_deg(1700)


def test_geomagnetic_ignores_equatorward_and_far_cells():
    lat, lon = -46.4, 168.3
    equatorward = [[168, -40, 90]]
    far = [[168, -70, 90]]
    assert geomagnetic_factor(equatorward, lat, lon) == (0.0, None)
    assert geomagnetic_factor(far, lat, lon) == (0.0, None)


def test_geomagnetic_prefers_visible_cells():
    value, best = geomagnetic_factor([[168, -50, 50], [168, -60, 50]], -46.4, 168.3)
    assert best is not None and best.lat == -50
    assert value == pytest.approx(0.5)


@pytest.mark.parametrize(("sun", "expected"), [(5, 0), (-6, 0), (-12, 0.5), (-18, 1), (-30, 1)])
def test_darkness(sun, expected):
    assert darkness_factor(sun) == pytest.approx(expected)


def test_moon_factor():
    assert moon_factor(-5, 1.0) == 1.0
    assert moon_factor(45, 1.0) == 0.5
    assert moon_factor(45, 0.0) == 1.0


def test_moon_illumination():
    assert moon_illumination(0) == pytest.approx(0)
    assert moon_illumination(29.530588 / 2) == pytest.approx(1)


@pytest.mark.parametrize(
    ("score", "label"), [(0, "unlikely"), (15, "possible"), (45, "good"), (80, "excellent")]
)
def test_rating(score, label):
    assert rating(score) == label


def test_visibility_score_combines_factors():
    points = [[168, -50, 80]]
    clear = visibility_score(-46.4, 168.3, points, DARK_NO_MOON, cloud_cover=0)
    cloudy = visibility_score(-46.4, 168.3, points, DARK_NO_MOON, cloud_cover=75)
    daylight = visibility_score(-46.4, 168.3, points, SkyConditions(10, -10, 0), cloud_cover=0)
    assert clear.score == pytest.approx(80)
    assert clear.rating == "excellent"
    assert cloudy.score == pytest.approx(20)
    assert daylight.score == 0
