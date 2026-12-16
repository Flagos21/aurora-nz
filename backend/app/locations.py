from dataclasses import dataclass


@dataclass(frozen=True)
class Location:
    slug: str
    name: str
    lat: float
    lon: float
    note: str = ""


# Popular aurora-watching spots, south to north.
LOCATIONS: tuple[Location, ...] = (
    Location("stewart-island", "Stewart Island / Rakiura", -46.90, 168.13, "Dark Sky Sanctuary"),
    Location("invercargill", "Invercargill", -46.41, 168.35),
    Location("dunedin", "Dunedin", -45.88, 170.50),
    Location("queenstown", "Queenstown", -45.03, 168.66),
    Location("lake-tekapo", "Lake Tekapo", -44.00, 170.48, "Aoraki Mackenzie Dark Sky Reserve"),
    Location("christchurch", "Christchurch", -43.53, 172.64),
    Location("wellington", "Wellington", -41.29, 174.78),
    Location("auckland", "Auckland", -36.85, 174.76),
)

BY_SLUG = {loc.slug: loc for loc in LOCATIONS}
