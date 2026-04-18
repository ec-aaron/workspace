#!/usr/bin/env python3
"""Generate procedural test data for tile_424_6007 (Douglas).

Creates heightmap, splatmap, buildings, roads, props, and tileset.json
with synthetic data so the client can be tested end-to-end before
the real OSM/DEM pipeline is fully wired.
"""

from __future__ import annotations

import json
import math
import struct
import random
import sys
from pathlib import Path

# Deterministic seed
SEED = 42
TILE_ID = "tile_424_6007"
REGION = "douglas"
HEIGHTMAP_RES = 513
SPLATMAP_RES = 512

def main():
    base = Path(__file__).resolve().parent.parent.parent / "client" / "public" / "tiles" / REGION / TILE_ID
    base.mkdir(parents=True, exist_ok=True)
    rng = random.Random(SEED)

    # ── Heightmap ──────────────────────────────────────────────
    # 16-bit raw: 513×513, values 0–65535 mapped to ~0–80m elevation
    # Douglas sea-level ≈ 0 m, hills ~60 m
    heightmap = bytearray(HEIGHTMAP_RES * HEIGHTMAP_RES * 2)
    for y in range(HEIGHTMAP_RES):
        for x in range(HEIGHTMAP_RES):
            # Gentle rolling hills + a ridge along the east side
            fx = x / HEIGHTMAP_RES
            fy = y / HEIGHTMAP_RES
            h = (
                10.0 * math.sin(fx * 6.28 * 2) * math.cos(fy * 6.28 * 3)
                + 5.0 * math.sin(fx * 12.0 + fy * 8.0)
                + 20.0 * fy  # slope upward to the north
                + 15.0 * max(0, fx - 0.7) * 4  # ridge on east side
            )
            # Clamp to 0–80m, map to 0–65535
            h = max(0.0, min(80.0, h))
            val = int(h / 80.0 * 65535)
            offset = (y * HEIGHTMAP_RES + x) * 2
            heightmap[offset] = val & 0xFF
            heightmap[offset + 1] = (val >> 8) & 0xFF

    hm_path = base / "heightmap.raw"
    hm_path.write_bytes(bytes(heightmap))
    print(f"Wrote {hm_path}  ({HEIGHTMAP_RES}×{HEIGHTMAP_RES}, 16-bit LE)")

    hm_meta = {"width": HEIGHTMAP_RES, "height": HEIGHTMAP_RES, "min": 0.0, "max": 80.0}
    (base / "heightmap.json").write_text(json.dumps(hm_meta))

    # ── Splatmap ───────────────────────────────────────────────
    # RGBA8: R=grass, G=asphalt, B=stone, A=concrete
    splatmap = bytearray(SPLATMAP_RES * SPLATMAP_RES * 4)
    for y in range(SPLATMAP_RES):
        for x in range(SPLATMAP_RES):
            fx = x / SPLATMAP_RES
            fy = y / SPLATMAP_RES
            idx = (y * SPLATMAP_RES + x) * 4
            grass = int(200 + rng.randint(-20, 20))
            splatmap[idx] = max(0, min(255, grass))      # R
            splatmap[idx + 1] = 20                         # G (asphalt)
            splatmap[idx + 2] = 30                         # B (stone)
            splatmap[idx + 3] = 10                         # A (concrete)

    (base / "splatmap.raw").write_bytes(bytes(splatmap))
    (base / "splatmap.json").write_text(json.dumps({
        "width": SPLATMAP_RES, "height": SPLATMAP_RES,
        "channels": 4, "format": "rgba8"
    }))
    print(f"Wrote splatmap.raw ({SPLATMAP_RES}×{SPLATMAP_RES}, RGBA8)")

    # ── Roads ──────────────────────────────────────────────────
    # Main road grid: two north-south + two east-west roads
    road_positions = []
    road_normals = []
    road_indices = []
    vert_offset = 0

    def add_road_segment(x1: float, z1: float, x2: float, z2: float, width: float):
        nonlocal vert_offset
        dx = x2 - x1
        dz = z2 - z1
        length = math.sqrt(dx*dx + dz*dz) or 1.0
        nx = -dz / length * width / 2
        nz = dx / length * width / 2

        # 4 vertices: left-start, right-start, left-end, right-end
        road_positions.extend([
            x1 + nx, 0.15, z1 + nz,
            x1 - nx, 0.15, z1 - nz,
            x2 + nx, 0.15, z2 + nz,
            x2 - nx, 0.15, z2 - nz,
        ])
        road_normals.extend([0, 1, 0] * 4)
        road_indices.extend([
            vert_offset, vert_offset + 1, vert_offset + 2,
            vert_offset + 1, vert_offset + 3, vert_offset + 2,
        ])
        vert_offset += 4

    # Grid of roads in tile-local coordinates (0–1000m)
    for z_pos in [200, 500, 800]:
        add_road_segment(0, z_pos, 1000, z_pos, 7.0)  # E-W
    for x_pos in [300, 600, 900]:
        add_road_segment(x_pos, 0, x_pos, 1000, 5.0)   # N-S

    # Promenade along the "seafront" (south edge)
    add_road_segment(50, 50, 950, 50, 10.0)

    roads_data = {
        "vertex_count": vert_offset,
        "positions": road_positions,
        "normals": road_normals,
        "indices": road_indices,
        "road_count": 7,
    }
    (base / "roads.json").write_text(json.dumps(roads_data))
    print(f"Wrote roads.json ({roads_data['road_count']} segments, {vert_offset} verts)")

    # ── Buildings ──────────────────────────────────────────────
    building_positions = []
    building_normals = []
    building_indices = []
    b_vert_offset = 0
    building_count = 0

    def add_box(cx: float, cz: float, w: float, d: float, h: float):
        nonlocal b_vert_offset, building_count
        # 8 vertices for a box centred at (cx, h/2, cz)
        hw, hd = w / 2, d / 2
        x0, x1 = cx - hw, cx + hw
        z0, z1 = cz - hd, cz + hd
        y0, y1 = 0.0, h
        verts = [
            # top face (y = y1)
            x0,y1,z0, x1,y1,z0, x1,y1,z1, x0,y1,z1,
            # bottom face (y = y0)
            x0,y0,z0, x1,y0,z0, x1,y0,z1, x0,y0,z1,
        ]
        norms = [
            0,1,0, 0,1,0, 0,1,0, 0,1,0,
            0,-1,0, 0,-1,0, 0,-1,0, 0,-1,0,
        ]
        # front, back, left, right, top, bottom
        faces = [
            # top
            (b_vert_offset+0, b_vert_offset+1, b_vert_offset+2, b_vert_offset+0, b_vert_offset+2, b_vert_offset+3),
            # bottom
            (b_vert_offset+4, b_vert_offset+6, b_vert_offset+5, b_vert_offset+4, b_vert_offset+7, b_vert_offset+6),
            # front (z1)
        ]
        # Add wall verts separately for normals
        wall_verts = [
            # front  (+Z)
            x0,y0,z1, x1,y0,z1, x1,y1,z1, x0,y1,z1,
            # back   (-Z)
            x1,y0,z0, x0,y0,z0, x0,y1,z0, x1,y1,z0,
            # left   (-X)
            x0,y0,z0, x0,y0,z1, x0,y1,z1, x0,y1,z0,
            # right  (+X)
            x1,y0,z1, x1,y0,z0, x1,y1,z0, x1,y1,z1,
        ]
        wall_norms = [
            0,0,1, 0,0,1, 0,0,1, 0,0,1,
            0,0,-1, 0,0,-1, 0,0,-1, 0,0,-1,
            -1,0,0, -1,0,0, -1,0,0, -1,0,0,
            1,0,0, 1,0,0, 1,0,0, 1,0,0,
        ]

        building_positions.extend(verts + wall_verts)
        building_normals.extend(norms + wall_norms)

        v = b_vert_offset
        # top
        building_indices.extend([v,v+1,v+2, v,v+2,v+3])
        # bottom
        building_indices.extend([v+4,v+6,v+5, v+4,v+7,v+6])
        # front
        v8 = v + 8
        building_indices.extend([v8,v8+1,v8+2, v8,v8+2,v8+3])
        # back
        v12 = v + 12
        building_indices.extend([v12,v12+1,v12+2, v12,v12+2,v12+3])
        # left
        v16 = v + 16
        building_indices.extend([v16,v16+1,v16+2, v16,v16+2,v16+3])
        # right
        v20 = v + 20
        building_indices.extend([v20,v20+1,v20+2, v20,v20+2,v20+3])

        b_vert_offset += 24  # 8 top/bottom + 16 wall verts
        building_count += 1

    # Generate ~80 buildings in blocks near road grid
    for bx in range(50, 950, 50):
        for bz in range(80, 950, 50):
            if rng.random() < 0.35:
                w = rng.uniform(6, 18)
                d = rng.uniform(6, 18)
                h = rng.uniform(4, 18)
                cx = bx + rng.uniform(-10, 10)
                cz = bz + rng.uniform(-10, 10)
                add_box(cx, cz, w, d, h)

    buildings_data = {
        "vertex_count": b_vert_offset,
        "positions": building_positions,
        "normals": building_normals,
        "indices": building_indices,
        "building_count": building_count,
    }
    (base / "buildings.json").write_text(json.dumps(buildings_data))
    print(f"Wrote buildings.json ({building_count} buildings, {b_vert_offset} verts)")

    # ── Props instances ────────────────────────────────────────
    # Scatter trees in green areas
    instances = []
    for _ in range(500):
        x = rng.uniform(10, 990)
        z = rng.uniform(10, 990)
        rot = rng.uniform(0, 2 * math.pi)
        scale = rng.uniform(0.7, 1.3)
        instances.append((x, 0.0, z, rot, scale, 0))  # type_id=0 = tree

    props_path = base / "props_instances.bin"
    RECORD_FMT = "<fffffBxxx"  # 5 floats + 1 byte + 3 pad = 24 bytes
    RECORD_SIZE = struct.calcsize(RECORD_FMT)
    with open(props_path, "wb") as f:
        f.write(struct.pack("<II", len(instances), RECORD_SIZE))
        for x, y, z, rot, scale, typ in instances:
            f.write(struct.pack(RECORD_FMT, x, y, z, rot, scale, typ))
    print(f"Wrote props_instances.bin ({len(instances)} instances)")

    # ── Tileset.json ───────────────────────────────────────────
    tileset = {
        "asset": {"version": "1.1"},
        "geometricError": 500,
        "root": {
            "boundingVolume": {
                "region": [
                    math.radians(-4.50), math.radians(54.13),
                    math.radians(-4.46), math.radians(54.17),
                    0, 300,
                ]
            },
            "geometricError": 100,
            "refine": "REPLACE",
            "content": {"uri": "tile_content.json"},
        },
    }
    tileset_path = base / "tileset.json"
    tileset_path.write_text(json.dumps(tileset, indent=2))
    print(f"Wrote {tileset_path}")

    # Root tileset pointing at this tile
    root_dir = base.parent
    root_tileset = {
        "asset": {"version": "1.1"},
        "geometricError": 2000,
        "root": {
            "boundingVolume": {
                "region": [
                    math.radians(-4.50), math.radians(54.13),
                    math.radians(-4.46), math.radians(54.17),
                    0, 300,
                ]
            },
            "geometricError": 1000,
            "refine": "ADD",
            "children": [
                {
                    "boundingVolume": {
                        "region": [
                            math.radians(-4.50), math.radians(54.13),
                            math.radians(-4.46), math.radians(54.17),
                            0, 300,
                        ]
                    },
                    "geometricError": 100,
                    "refine": "REPLACE",
                    "content": {"uri": f"{TILE_ID}/tileset.json"},
                }
            ],
        },
    }
    (root_dir / "tileset.json").write_text(json.dumps(root_tileset, indent=2))
    print(f"Wrote {root_dir / 'tileset.json'}")

    print("\n✓ Procedural tile data generated in", base)


if __name__ == "__main__":
    main()
