"""Build the bundled offline geodata.

Inputs (not committed):
  * Natural Earth 1:50m admin-0 countries GeoJSON (public domain)
    https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_50m_admin_0_countries.geojson
  * IANA tz database zone.tab (public domain), e.g. /usr/share/zoneinfo/zone.tab

Outputs:
  custom_components/residency_days/data/countries.json.gz
  custom_components/residency_days/data/timezones.json

  * Natural Earth 1:10m admin-0 countries GeoJSON, used only for territories too small to be in 1:50m
    (e.g. Gibraltar). These are marked "small" and checked first, because the 1:50m neighbour
    (Spain) overlaps them.

Usage: python scripts/build_geodata.py ne_50m.geojson /usr/share/zoneinfo/zone.tab [ne_10m.geojson]
"""

from __future__ import annotations

import gzip
import hashlib
import json
from pathlib import Path
import re
import sys

OUT = Path(__file__).resolve().parent.parent / "custom_components" / "residency_days" / "data"

# Natural Earth features with no usable ISO code, mapped to the de jure country.
OVERRIDES = {"Somaliland": "SO", "N. Cyprus": "CY"}
PRECISION = 3
NE_SOURCE = (
    "https://github.com/nvkelso/natural-earth-vector (geojson/, public domain)"  # ~110 m, finer than the 1:50m source
)


def _ring(coords: list) -> list:
    out: list = []
    for lon, lat, *_ in coords:
        pt = [round(lon, PRECISION), round(lat, PRECISION)]
        if not out or out[-1] != pt:
            out.append(pt)
    return out


def build_countries(src: Path, only: set[str] | None = None, skip: set[str] | None = None) -> dict:
    data = json.loads(src.read_text(encoding="utf-8"))
    countries: dict[str, dict] = {}
    for feat in data["features"]:
        props = feat["properties"]
        code = OVERRIDES.get(props["NAME"]) or props.get("ISO_A2_EH")
        if not code or code == "-99":
            continue
        if (only is not None and code not in only) or (skip and code in skip):
            continue
        geom = feat["geometry"]
        polys = geom["coordinates"] if geom["type"] == "MultiPolygon" else [geom["coordinates"]]
        entry = countries.setdefault(code, {"name": props["NAME"], "polygons": []})
        for poly in polys:
            rings = [_ring(r) for r in poly]
            if len(rings[0]) < 4:
                continue
            xs = [p[0] for p in rings[0]]
            ys = [p[1] for p in rings[0]]
            entry["polygons"].append({"bbox": [min(xs), min(ys), max(xs), max(ys)], "rings": rings})
    return countries


def build_timezones(src: Path) -> dict:
    zones: dict[str, list] = {}
    for line in src.read_text(encoding="utf-8").splitlines():
        if line.startswith("#") or not line.strip():
            continue
        cc, coord, tz = line.split("\t")[:3]
        m = re.match(r"([+-]\d+)([+-]\d+)", coord)
        lat_s, lon_s = m.group(1), m.group(2)

        def conv(s: str, deg_digits: int) -> float:
            sign = -1 if s[0] == "-" else 1
            s = s[1:]
            deg = int(s[:deg_digits])
            minutes = int(s[deg_digits : deg_digits + 2])
            secs = int(s[deg_digits + 2 : deg_digits + 4] or 0)
            return round(sign * (deg + minutes / 60 + secs / 3600), 3)

        zones.setdefault(cc, []).append([conv(lat_s, 2), conv(lon_s, 3), tz])
    return zones


def main() -> None:
    countries = build_countries(Path(sys.argv[1]))
    if len(sys.argv) > 3:
        small = build_countries(Path(sys.argv[3]), skip=set(countries))
        for entry in small.values():
            entry["small"] = True
        countries.update(small)
    zones = build_timezones(Path(sys.argv[2]))
    OUT.mkdir(parents=True, exist_ok=True)
    payload = json.dumps(countries, separators=(",", ":"), sort_keys=True).encode("utf-8")
    # mtime=0 and no file name in the header make the output byte-for-byte reproducible.
    with (
        open(OUT / "countries.json.gz", "wb") as raw,
        gzip.GzipFile(filename="", mode="wb", compresslevel=9, fileobj=raw, mtime=0) as fh,
    ):
        fh.write(payload)
    (OUT / "timezones.json").write_text(
        json.dumps(zones, separators=(",", ":"), sort_keys=True) + "\n", encoding="utf-8"
    )
    write_provenance([Path(a) for a in sys.argv[1:]])
    print(f"{len(countries)} countries, {sum(len(v) for v in zones.values())} zones")


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_provenance(inputs: list[Path]) -> None:
    """Record input and output hashes so changes to the bundled data are reviewable."""
    prov = {
        "inputs": {p.name: _sha256(p) for p in inputs},
        "outputs": {name: _sha256(OUT / name) for name in ("countries.json.gz", "timezones.json")},
        "sources": {
            "ne_50m_admin_0_countries.geojson": NE_SOURCE,
            "ne_10m_admin_0_countries.geojson": NE_SOURCE,
            "zone.tab": "IANA tz database (public domain)",
        },
    }
    (OUT / "provenance.json").write_text(json.dumps(prov, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
