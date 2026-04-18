"""3D Tiles 1.1 tileset.json generation.

Creates the per-tile tileset.json and the root tileset that aggregates
all tiles in a region. Content URIs reference GLB files directly
(3D Tiles 1.1 allows raw GLB without b3dm wrapping).
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from manx_pipeline.config import PipelineConfig
from manx_pipeline.coords import tile_bounds, utm_to_wgs84


def _tile_bounding_volume(tile_id: str) -> dict:
    """Compute a region bounding volume in WGS84 for 3D Tiles."""
    sw, ne = tile_bounds(tile_id)
    sw_lon, sw_lat = utm_to_wgs84(sw.easting, sw.northing)
    ne_lon, ne_lat = utm_to_wgs84(ne.easting, ne.northing)

    # Region: [west, south, east, north] in radians, plus height range
    import math
    return {
        "region": [
            math.radians(sw_lon), math.radians(sw_lat),
            math.radians(ne_lon), math.radians(ne_lat),
            0, 300,  # min/max height (metres above ellipsoid)
        ]
    }


def write_tile_tileset(cfg: PipelineConfig) -> Path:
    """Write the per-tile tileset.json pointing to its GLB content."""
    tile_dir = cfg.tile_dir
    tile_dir.mkdir(parents=True, exist_ok=True)
    out_path = tile_dir / "tileset.json"

    bv = _tile_bounding_volume(cfg.tile_id)

    tileset = {
        "asset": {"version": "1.1"},
        "geometricError": 500,
        "root": {
            "boundingVolume": bv,
            "geometricError": 100,
            "refine": "REPLACE",
            "content": {
                "uri": "tile_content.json",
            },
            "children": [],
        },
    }

    # Check which content files exist
    content_groups = []
    for name in ("buildings", "roads"):
        glb_path = tile_dir / f"{name}.glb"
        json_path = tile_dir / f"{name}.json"
        if glb_path.exists() or json_path.exists():
            content_groups.append({
                "boundingVolume": bv,
                "geometricError": 0,
                "refine": "REPLACE",
                "content": {"uri": f"{name}.glb" if glb_path.exists() else f"{name}.json"},
            })

    # Heightmap as a separate content reference (client loads via custom logic)
    # For M0 we don't put terrain in 3D Tiles; the client loads it separately

    tileset["root"]["children"] = content_groups

    out_path.write_text(json.dumps(tileset, indent=2))
    print(f"[tileset] Wrote {out_path}")
    return out_path


def write_root_tileset(cfg: PipelineConfig, tile_ids: list[str]) -> Path:
    """Write the root tileset.json that aggregates all tiles."""
    out_dir = Path(cfg.output_dir) / cfg.region
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "tileset.json"

    children = []
    for tid in tile_ids:
        bv = _tile_bounding_volume(tid)
        children.append({
            "boundingVolume": bv,
            "geometricError": 200,
            "refine": "ADD",
            "content": {"uri": f"{tid}/tileset.json"},
        })

    # Root bounding volume encompasses all children
    all_lons = []
    all_lats = []
    for tid in tile_ids:
        sw, ne = tile_bounds(tid)
        sw_lon, sw_lat = utm_to_wgs84(sw.easting, sw.northing)
        ne_lon, ne_lat = utm_to_wgs84(ne.easting, ne.northing)
        all_lons.extend([sw_lon, ne_lon])
        all_lats.extend([sw_lat, ne_lat])

    root_bv = {
        "region": [
            math.radians(min(all_lons)), math.radians(min(all_lats)),
            math.radians(max(all_lons)), math.radians(max(all_lats)),
            0, 300,
        ]
    }

    tileset = {
        "asset": {"version": "1.1"},
        "geometricError": 2000,
        "root": {
            "boundingVolume": root_bv,
            "geometricError": 1000,
            "refine": "ADD",
            "children": children,
        },
    }

    out_path.write_text(json.dumps(tileset, indent=2))
    print(f"[tileset] Wrote root {out_path}")
    return out_path
