"""Coordinate transforms: WGS84 ↔ UTM 30N, tile-grid helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Tuple

import pyproj

# UTM Zone 30N (EPSG:32630) — covers the Isle of Man
_UTM_30N = pyproj.Proj("EPSG:32630")
_WGS84 = pyproj.Proj("EPSG:4326")
_WGS84_TO_UTM = pyproj.Transformer.from_proj(_WGS84, _UTM_30N, always_xy=True)
_UTM_TO_WGS84 = pyproj.Transformer.from_proj(_UTM_30N, _WGS84, always_xy=True)

# UTM northing prefix for the Isle of Man (northern hemisphere band N)
# All IoM tiles have northing ~6,000,000–6,010,000 m
_NORTHING_MILLION = 6  # 6 million metre prefix for UTM band N


@dataclass(frozen=True)
class UtmCoord:
    """A point in UTM Zone 30N (easting, northing in metres)."""
    easting: float
    northing: float


def wgs84_to_utm(lon: float, lat: float) -> UtmCoord:
    """Convert WGS84 (lon, lat) in degrees to UTM 30N metres."""
    e, n = _WGS84_TO_UTM.transform(lon, lat)
    return UtmCoord(easting=e, northing=n)


def utm_to_wgs84(easting: float, northing: float) -> Tuple[float, float]:
    """Convert UTM 30N metres to WGS84 (lon, lat) degrees."""
    lon, lat = _UTM_TO_WGS84.transform(easting, northing)
    return lon, lat


def tile_id_from_utm(easting: float, northing: float) -> str:
    """Compute tile ID from UTM coordinates.

    Format: ``tile_{e_km}_{n_km_short}`` where:
      - e_km = int(easting / 1000)
      - n_km_short = int(northing / 1000) % 10000  (last 4 digits)

    Example: E=424300, N=6007500 → tile_424_6007
    """
    e_km = int(easting // 1000)
    n_km = int(northing // 1000) % 10_000
    return f"tile_{e_km}_{n_km}"


def tile_id_from_km(e_km: int, n_km: int) -> str:
    """Build tile ID from kilometre grid indices (full northing km)."""
    return f"tile_{e_km}_{n_km % 10_000}"


def tile_bounds(tile_id: str) -> Tuple[UtmCoord, UtmCoord]:
    """Return (SW, NE) UTM corners for a tile ID like ``tile_424_6007``.

    The northing prefix is assumed to be 6 000 000 m (Isle of Man).
    """
    parts = tile_id.split("_")
    assert len(parts) == 3 and parts[0] == "tile", f"Invalid tile_id: {tile_id}"
    e_km = int(parts[1])
    n_km_short = int(parts[2])
    n_full_km = _NORTHING_MILLION * 1000 + n_km_short
    sw = UtmCoord(easting=e_km * 1000, northing=n_full_km * 1000)
    ne = UtmCoord(easting=(e_km + 1) * 1000, northing=(n_full_km + 1) * 1000)
    return sw, ne


def tile_center_wgs84(tile_id: str) -> Tuple[float, float]:
    """Return (lon, lat) of tile centre."""
    sw, ne = tile_bounds(tile_id)
    mid_e = (sw.easting + ne.easting) / 2
    mid_n = (sw.northing + ne.northing) / 2
    return utm_to_wgs84(mid_e, mid_n)


def douglas_tiles() -> list[str]:
    """Tile IDs covering the Douglas M0 area (~4 km²).

    Douglas centre ≈ 54.152°N, −4.481°W → UTM E≈424300, N≈6007500.
    A 2×2 grid centred on tile_424_6007 gives ~4 km².
    """
    return [
        "tile_424_6007",
        "tile_425_6007",
        "tile_424_6008",
        "tile_425_6008",
    ]
