"""Offline country and time zone lookup from bundled public-domain data.

Country shapes: Natural Earth 1:50m admin-0 (public domain).
Time zones: IANA tz database zone.tab (public domain).
Nothing leaves the machine.
"""

from __future__ import annotations

from functools import lru_cache
import gzip
import json
import math
from pathlib import Path

DATA = Path(__file__).parent / "data"
COAST_TOLERANCE_DEG = 0.3  # ~30 km, for coastal points outside the simplified shapes


@lru_cache(maxsize=1)
def _countries() -> dict:
    with gzip.open(DATA / "countries.json.gz", "rt", encoding="utf-8") as fh:
        return json.load(fh)


@lru_cache(maxsize=1)
def _zones() -> dict:
    return json.loads((DATA / "timezones.json").read_text(encoding="utf-8"))


def preload() -> None:
    """Load the data (blocking); call from an executor."""
    _countries()
    _zones()


def _in_ring(lon: float, lat: float, ring: list) -> bool:
    inside = False
    j = len(ring) - 1
    for i in range(len(ring)):
        xi, yi = ring[i]
        xj, yj = ring[j]
        if (yi > lat) != (yj > lat):
            x = (xj - xi) * (lat - yi) / (yj - yi) + xi
            if lon < x:
                inside = not inside
        j = i
    return inside


def _in_polygon(lon: float, lat: float, poly: dict) -> bool:
    x0, y0, x1, y1 = poly["bbox"]
    if not (x0 <= lon <= x1 and y0 <= lat <= y1):
        return False
    rings = poly["rings"]
    if not _in_ring(lon, lat, rings[0]):
        return False
    return not any(_in_ring(lon, lat, hole) for hole in rings[1:])


def country_at(lat: float, lon: float) -> str | None:
    """ISO 3166-1 alpha-2 code for a point, or None at sea / unknown."""
    countries = _countries()
    # Small territories (from finer-scale data) first: their larger neighbours overlap them.
    ordered = sorted(countries.items(), key=lambda ce: not ce[1].get("small", False))
    for code, entry in ordered:
        for poly in entry["polygons"]:
            if _in_polygon(lon, lat, poly):
                return code
    # Coastal fallback: nearest outline vertex within tolerance.
    best, best_d = None, COAST_TOLERANCE_DEG**2
    for code, entry in countries.items():
        for poly in entry["polygons"]:
            x0, y0, x1, y1 = poly["bbox"]
            t = COAST_TOLERANCE_DEG
            if not (x0 - t <= lon <= x1 + t and y0 - t <= lat <= y1 + t):
                continue
            scale = math.cos(math.radians(lat))
            for px, py in poly["rings"][0]:
                d = ((px - lon) * scale) ** 2 + (py - lat) ** 2
                if d < best_d:
                    best, best_d = code, d
    return best


def country_name(code: str | None) -> str | None:
    if not code:
        return None
    entry = _countries().get(code)
    return entry["name"] if entry else code


def timezone_for(country: str | None, lat: float | None = None, lon: float | None = None) -> str | None:
    """Best-guess IANA zone: the nearest zone centre in that country."""
    if not country:
        return None
    zones = _zones().get(country)
    if not zones:
        return None
    if len(zones) == 1 or lat is None or lon is None:
        return zones[0][2]
    scale = math.cos(math.radians(lat))
    return min(zones, key=lambda z: ((z[1] - lon) * scale) ** 2 + (z[0] - lat) ** 2)[2]


def all_countries() -> list[tuple[str, str]]:
    """(code, name) for every country in the bundled data, sorted by name."""
    return sorted(((c, e["name"]) for c, e in _countries().items()), key=lambda ce: ce[1])
