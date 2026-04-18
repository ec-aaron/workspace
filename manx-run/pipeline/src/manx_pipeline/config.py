"""Central configuration: bounding boxes, UTM zone, paths, seeds."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

# Isle of Man bounding box (WGS84)
IOM_BBOX_WGS84 = {
    "south": 54.03,
    "north": 54.42,
    "west": -4.83,
    "east": -4.30,
}

# Douglas area bounding box (WGS84) — approximately 4 km²
DOUGLAS_BBOX_WGS84 = {
    "south": 54.13,
    "north": 54.17,
    "west": -4.50,
    "east": -4.46,
}

# UTM Zone 30N — EPSG:32630
UTM_CRS = "EPSG:32630"

# Douglas UTM approximate centre (computed from pyproj)
DOUGLAS_UTM_E = 424_300
DOUGLAS_UTM_N = 6_007_500

# Tile grid: 1 km × 1 km aligned to round UTM kilometres
TILE_SIZE_M = 1000

# DEM source identifier
DEM_SOURCE = "copernicus_glo30"

# Default region name
REGION = "douglas"

# Heightmap resolution per tile (vertices per side)
HEIGHTMAP_RES = 513  # 513×513 for bilinear interpolation at tile edges


@dataclass
class PipelineConfig:
    tile_id: str
    data_dir: str = "../data"
    output_dir: str = "../tiles"
    seed: int = 42
    region: str = REGION

    @property
    def tile_dir(self) -> Path:
        return Path(self.output_dir) / self.region / self.tile_id

    @property
    def osm_path(self) -> Path:
        return Path(self.data_dir) / "osm" / "isle-of-man-latest.osm.pbf"

    @property
    def dem_dir(self) -> Path:
        return Path(self.data_dir) / "dem"

    @property
    def corrections_dir(self) -> Path:
        return Path(self.data_dir) / ".." / "corrections" / self.tile_id
