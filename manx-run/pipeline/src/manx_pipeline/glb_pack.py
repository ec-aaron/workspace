"""glb_pack — Pack per-tile meshes into compressed GLB files.

Uses trimesh + pygltflib to merge building/road meshes per tile,
apply Meshopt compression, and reference KTX2 texture atlases.
"""

from __future__ import annotations

from pathlib import Path

from manx_pipeline.config import PipelineConfig


def pack_buildings_glb(cfg: PipelineConfig) -> Path:
    """Merge building meshes for a tile into a single GLB with Meshopt compression."""
    out = cfg.tile_dir / "buildings.glb"
    # TODO: merge extruded building footprints into one mesh
    # TODO: apply texture atlas UV remap
    # TODO: run gltf-transform meshopt + ktx2 via CLI
    print(f"[glb_pack] buildings → {out} (stub)")
    return out


def pack_roads_glb(cfg: PipelineConfig) -> Path:
    """Merge road ribbon meshes for a tile into a single GLB."""
    out = cfg.tile_dir / "roads.glb"
    # TODO: merge road ribbons into one mesh
    # TODO: apply meshopt compression
    print(f"[glb_pack] roads → {out} (stub)")
    return out
