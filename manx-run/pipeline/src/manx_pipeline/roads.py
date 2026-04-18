"""Road ribbon mesh generation from OSM line data.

Converts road LineStrings in UTM coords to ribbon meshes with width
derived from highway tag. Merges all roads into a single mesh per tile.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

from manx_pipeline.config import PipelineConfig
from manx_pipeline.coords import tile_bounds


def _ribbon_from_line(
    coords: list[list[float]], width: float, tile_origin_e: float, tile_origin_n: float
) -> tuple[list[float], list[float], list[int]]:
    """Generate a ribbon mesh (triangle strip) from a line string.

    Returns (positions, normals, indices) in tile-local coordinates.
    """
    positions: list[float] = []
    normals: list[float] = []
    indices: list[int] = []
    half_w = width / 2.0

    for i in range(len(coords)):
        x, y = coords[i][0] - tile_origin_e, coords[i][1] - tile_origin_n

        # Compute perpendicular direction
        if i == 0:
            nx, ny = coords[1][0] - coords[0][0], coords[1][1] - coords[0][1]
        elif i == len(coords) - 1:
            nx, ny = coords[i][0] - coords[i - 1][0], coords[i][1] - coords[i - 1][1]
        else:
            nx = coords[i + 1][0] - coords[i - 1][0]
            ny = coords[i + 1][1] - coords[i - 1][1]

        length = math.sqrt(nx * nx + ny * ny) or 1.0
        nx, ny = -ny / length, nx / length  # perpendicular

        # Two vertices per road node (left and right edge)
        positions.extend([x - nx * half_w, 0.05, y - ny * half_w])  # left
        positions.extend([x + nx * half_w, 0.05, y + ny * half_w])  # right
        normals.extend([0.0, 1.0, 0.0] * 2)

        # Connect to previous segment
        if i > 0:
            vi = (i - 1) * 2
            indices.extend([vi, vi + 1, vi + 2, vi + 1, vi + 3, vi + 2])

    return positions, normals, indices


def generate_roads(cfg: PipelineConfig) -> Path | None:
    """Generate roads.json from OSM roads GeoJSON.

    M0 writes JSON mesh data; a later pass converts to GLB via gltf-transform.
    """
    tile_dir = cfg.tile_dir
    tile_dir.mkdir(parents=True, exist_ok=True)

    geojson_path = tile_dir / "osm" / "roads.geojson"
    if not geojson_path.exists():
        print("[roads] No roads.geojson found — skipping")
        return None

    data = json.loads(geojson_path.read_text())
    features = data.get("features", [])
    if not features:
        print("[roads] No road features — writing empty placeholder")
        out = tile_dir / "roads.json"
        out.write_text('{"meshes": []}')
        return out

    sw, _ = tile_bounds(cfg.tile_id)
    tile_origin_e = sw.easting
    tile_origin_n = sw.northing

    all_positions: list[float] = []
    all_normals: list[float] = []
    all_indices: list[int] = []
    vertex_offset = 0
    road_count = 0

    for feat in features:
        geom = feat.get("geometry", {})
        if geom.get("type") != "LineString":
            continue
        coords = geom.get("coordinates", [])
        if len(coords) < 2:
            continue

        width = feat.get("properties", {}).get("width", 5)
        pos, nrm, idx = _ribbon_from_line(coords, float(width), tile_origin_e, tile_origin_n)

        for i in idx:
            all_indices.append(i + vertex_offset)
        all_positions.extend(pos)
        all_normals.extend(nrm)
        vertex_offset += len(pos) // 3
        road_count += 1

    out_path = tile_dir / "roads.json"
    out_data = {
        "vertex_count": vertex_offset,
        "positions": all_positions,
        "normals": all_normals,
        "indices": all_indices,
        "road_count": road_count,
    }
    out_path.write_text(json.dumps(out_data))
    print(f"[roads] Wrote {road_count} roads ({vertex_offset} verts) → {out_path}")
    return out_path
