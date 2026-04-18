"""Vegetation and street-furniture scatter — Poisson-disk placement.

Outputs props_instances.bin: array of packed instance records.
For M0, we scatter simple tree props on green-space polygons.
"""

from __future__ import annotations

import json
import struct
import hashlib
from pathlib import Path

import numpy as np

from manx_pipeline.config import PipelineConfig
from manx_pipeline.coords import tile_bounds


def _seeded_random(seed: int):
    """Simple LCG PRNG for deterministic scatter."""
    state = seed
    def rand():
        nonlocal state
        state = (state * 1103515245 + 12345) & 0x7FFFFFFF
        return state / 0x7FFFFFFF
    return rand


def _hash_seed(tile_id: str, global_seed: int) -> int:
    """Deterministic seed from tile ID + global seed."""
    h = hashlib.sha256(f"{tile_id}:{global_seed}".encode()).digest()
    return int.from_bytes(h[:4], "little")


def generate_props(cfg: PipelineConfig) -> Path:
    """Scatter vegetation props within the tile.

    Each instance: float32 x, y, z, rot_y, scale, uint8 type_id
    Packed as binary: 4+4+4+4+4+1 = 21 bytes per instance.
    """
    tile_dir = cfg.tile_dir
    tile_dir.mkdir(parents=True, exist_ok=True)

    sw, ne = tile_bounds(cfg.tile_id)
    tile_size = 1000.0  # metres

    landuse_path = tile_dir / "osm" / "landuse.geojson"
    green_areas: list[tuple[float, float, float, float]] = []  # (minx, miny, maxx, maxy)

    if landuse_path.exists():
        data = json.loads(landuse_path.read_text())
        for feat in data.get("features", []):
            lu = feat.get("properties", {}).get("landuse", "")
            if lu in ("grass", "forest", "meadow", "park", "garden", "grassland"):
                geom = feat.get("geometry", {})
                if geom.get("type") == "Polygon" and geom.get("coordinates"):
                    ring = geom["coordinates"][0]
                    xs = [c[0] for c in ring]
                    ys = [c[1] for c in ring]
                    green_areas.append((min(xs), min(ys), max(xs), max(ys)))

    # If no green areas, scatter across the whole tile (sparse)
    if not green_areas:
        green_areas = [(sw.easting, sw.northing, ne.easting, ne.northing)]

    rng = _seeded_random(_hash_seed(cfg.tile_id, cfg.seed))

    instances: list[dict] = []
    target_density = 0.003  # trees per m²
    max_instances = 2000

    for bbox in green_areas:
        area = (bbox[2] - bbox[0]) * (bbox[3] - bbox[1])
        count = int(area * target_density)
        count = min(count, max_instances - len(instances))

        for _ in range(count):
            x = bbox[0] + rng() * (bbox[2] - bbox[0]) - sw.easting
            z = bbox[1] + rng() * (bbox[3] - bbox[1]) - sw.northing
            rot_y = rng() * 2 * np.pi
            scale = 0.7 + rng() * 0.6  # 0.7–1.3
            type_id = 0  # tree

            instances.append({
                "x": x,
                "y": 0.0,  # will be displaced by heightmap in client
                "z": z,
                "rot_y": rot_y,
                "scale": scale,
                "type_id": type_id,
            })

    # Pack binary
    # Format: float32 x, float32 y, float32 z, float32 rot_y, float32 scale, uint8 type_id
    # = 21 bytes per instance, padded to 24 for alignment
    RECORD_FMT = "<fffffBxxx"  # 5 floats + 1 byte + 3 padding = 24 bytes
    RECORD_SIZE = struct.calcsize(RECORD_FMT)

    out_path = tile_dir / "props_instances.bin"
    with open(out_path, "wb") as f:
        # Header: uint32 count, uint32 record_size
        f.write(struct.pack("<II", len(instances), RECORD_SIZE))
        for inst in instances:
            f.write(struct.pack(
                RECORD_FMT,
                inst["x"], inst["y"], inst["z"],
                inst["rot_y"], inst["scale"], inst["type_id"],
            ))

    print(f"[props] Wrote {len(instances)} instances → {out_path}")
    return out_path
