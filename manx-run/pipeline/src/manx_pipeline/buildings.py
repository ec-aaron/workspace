"""Building extrusion: OSM footprints → merged GLB mesh.

For M0 we create simple extruded boxes from building footprints.
Each footprint is extruded to a height derived from OSM tags or defaults.
All buildings in a tile are merged into a single buildings.glb.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from manx_pipeline.config import PipelineConfig
from manx_pipeline.coords import tile_bounds


def _extrude_building(
    coords: list[list[float]],
    height_m: float,
    base_z: float = 0.0,
) -> dict:
    """Create triangulated mesh data for an extruded polygon.

    coords: list of [easting, northing] pairs forming a closed ring (UTM metres).
    Returns dict with positions, normals, indices arrays.
    """
    n = len(coords) - 1  # last coord duplicates first
    if n < 3:
        return {"positions": [], "normals": [], "indices": []}

    positions: list[float] = []
    normals: list[float] = []
    indices: list[int] = []

    # Roof (top face) — simple fan triangulation
    base_idx = 0
    for i in range(1, n - 1):
        indices.extend([0, i, i + 1])

    for cx, cy in coords[:n]:
        positions.extend([cx, height_m, cy])
        normals.extend([0.0, 1.0, 0.0])

    # Walls
    for i in range(n):
        x0, y0 = coords[i]
        x1, y1 = coords[(i + 1) % n]

        # Wall quad: two triangles
        vi = len(positions) // 3
        # Bottom-left, bottom-right, top-right, top-left
        positions.extend([x0, base_z, y0, x1, base_z, y1, x1, height_m, y1, x0, height_m, y0])

        # Normal (outward)
        dx = x1 - x0
        dy = y1 - y0
        length = (dx * dx + dy * dy) ** 0.5 or 1.0
        nx = -dy / length
        nz = dx / length
        normals.extend([nx, 0.0, nz] * 4)

        indices.extend([vi, vi + 1, vi + 2, vi, vi + 2, vi + 3])

    return {"positions": positions, "normals": normals, "indices": indices}


def generate_buildings(cfg: PipelineConfig) -> Path | None:
    """Generate buildings.glb from OSM building GeoJSON.

    For M0, writes a simple JSON mesh file instead of GLB (GLB packaging
    requires trimesh/pygltflib which are heavy dependencies for the stub).
    """
    tile_dir = cfg.tile_dir
    tile_dir.mkdir(parents=True, exist_ok=True)

    geojson_path = tile_dir / "osm" / "buildings.geojson"
    if not geojson_path.exists():
        print("[buildings] No buildings.geojson found — skipping")
        return None

    data = json.loads(geojson_path.read_text())
    features = data.get("features", [])
    if not features:
        print("[buildings] No building features — writing empty placeholder")
        out = tile_dir / "buildings.json"
        out.write_text('{"meshes": []}')
        return out

    sw, ne = tile_bounds(cfg.tile_id)
    tile_origin_e = sw.easting
    tile_origin_n = sw.northing

    all_positions: list[float] = []
    all_normals: list[float] = []
    all_indices: list[int] = []
    vertex_offset = 0
    building_count = 0

    for feat in features:
        geom = feat.get("geometry", {})
        if geom.get("type") != "Polygon":
            continue
        rings = geom.get("coordinates", [])
        if not rings or not rings[0]:
            continue

        # Convert UTM coords to tile-local metres
        ring = rings[0]
        local_coords = [
            [c[0] - tile_origin_e, c[1] - tile_origin_n]
            for c in ring
        ]

        # Determine height
        props = feat.get("properties", {})
        h_str = props.get("height")
        levels = props.get("building:levels", "3")
        if h_str:
            try:
                height = float(str(h_str).replace("m", ""))
            except ValueError:
                height = 3.0 * int(levels) if str(levels).isdigit() else 10.0
        else:
            try:
                height = 3.0 * int(levels)
            except (ValueError, TypeError):
                height = 10.0

        mesh = _extrude_building(local_coords, height)
        if not mesh["positions"]:
            continue

        # Offset indices
        for idx in mesh["indices"]:
            all_indices.append(idx + vertex_offset)
        all_positions.extend(mesh["positions"])
        all_normals.extend(mesh["normals"])
        vertex_offset += len(mesh["positions"]) // 3
        building_count += 1

    out_path = tile_dir / "buildings.json"
    out_data = {
        "vertex_count": vertex_offset,
        "positions": all_positions,
        "normals": all_normals,
        "indices": all_indices,
        "building_count": building_count,
    }
    out_path.write_text(json.dumps(out_data))
    print(f"[buildings] Wrote {building_count} buildings ({vertex_offset} verts) → {out_path}")
    return out_path
