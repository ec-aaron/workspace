"""Terrain layer — heightmap + splatmap generation.

Reads DEM data, writes:
  - heightmap.ktx2 (16-bit single-channel, 513×513)
  - splatmap.ktx2 (RGBA8, 512×512, weights for 4 terrain materials)
"""

from __future__ import annotations

import struct
from pathlib import Path

import numpy as np

from manx_pipeline.config import PipelineConfig, HEIGHTMAP_RES
from manx_pipeline.coords import tile_bounds
from manx_pipeline.dem import build_heightmap


def _encode_ktx2_header(width: int, height: int, channels: int, fmt: str) -> bytes:
    """Minimal KTX2 header for a single-mipmap 2D texture.

    This is a simplified writer — enough for Three.js to consume.
    For production, use the full KTX2 spec or the ``ktx2`` Python package.
    """
    # KTX2 magic + header
    # See: https://registry.khronos.org/KTX/specs/2.0/ktxspec.v2.html
    KTX2_MAGIC = b"\xabKTX 20\xbb\r\n\x1a\n"

    vk_format = {
        "R16": 86,       # VK_FORMAT_R16_UNORM
        "RGBA8": 37,     # VK_FORMAT_R8G8B8A8_UNORM
    }[fmt]

    header = struct.pack("<12sIIIIIIIIIIIIIIIIIIIIIIIIIIIIIQQQ",
        b"",  # placeholder — we'll prepend magic separately
        0, 0,  # vkFormat, typeSize
        0, 0,  # pixelWidth, pixelHeight
        0,     # pixelDepth
        0, 0,  # layerCount, faceCount
        1,     # levelCount
        0,     # supercompressionScheme (none)
        0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0,  # dof fields (12 × 4 bytes)
        0, 0, 0,  # kvdLen, sgdLen
        0, 0, 0, 0, 0, 0, 0, 0,  # reserved
    )
    # This is a stub — in production, use ktx2-tools or basisu encoder
    return KTX2_MAGIC


def generate_heightmap(cfg: PipelineConfig) -> Path:
    """Generate heightmap.ktx2 for a tile.

    For M0 we write a raw binary (.raw) instead of KTX2 since
    the KTX2 format is complex. The client will load it as a
    DataTexture. A proper KTX2 encoder will be added later.
    """
    heightmap = build_heightmap(cfg)
    if heightmap is None:
        print("[terrain] Using flat heightmap (no DEM data)")
        heightmap = np.zeros((HEIGHTMAP_RES, HEIGHTMAP_RES), dtype=np.float32)

    out_dir = cfg.tile_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    # Write as raw 16-bit uint16 (normalise to 0–65535 range)
    h_min = heightmap.min()
    h_max = heightmap.max()
    if h_max - h_min < 0.01:
        h_max = h_min + 1.0  # avoid division by zero for flat terrain
    normalized = ((heightmap - h_min) / (h_max - h_min) * 65535).astype(np.uint16)

    raw_path = out_dir / "heightmap.raw"
    normalized.tofile(str(raw_path))
    print(f"[terrain] Wrote heightmap → {raw_path}  ({HEIGHTMAP_RES}×{HEIGHTMAP_RES}, 16-bit)")

    # Also write a JSON sidecar with min/max for the client to reconstruct metres
    meta = {"width": HEIGHTMAP_RES, "height": HEIGHTMAP_RES, "min": float(h_min), "max": float(h_max)}
    meta_path = out_dir / "heightmap.json"
    meta_path.write_text(json.dumps(meta, indent=2) if False else "")
    import json
    meta_path.write_text(json.dumps(meta, indent=2))
    print(f"[terrain] Wrote metadata → {meta_path}")

    return raw_path


def generate_splatmap(cfg: PipelineConfig, heightmap: np.ndarray | None = None) -> Path:
    """Generate splatmap RGBA8 (512×512) with terrain-class weights.

    Channels: R=grass, G=asphalt, B=stone, A=concrete.
    For M0 this is a simple slope-based heuristic.
    """
    import json

    RES = 512
    if heightmap is None:
        heightmap = np.zeros((RES, RES), dtype=np.float32)

    out_dir = cfg.tile_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    # Compute slope from heightmap
    if heightmap.shape[0] >= 3 and heightmap.shape[1] >= 3:
        gy, gx = np.gradient(heightmap)
        slope = np.sqrt(gx ** 2 + gy ** 2)
    else:
        slope = np.zeros_like(heightmap)

    # Resample slope to splatmap resolution
    from numpy import interp as np_interp
    if slope.shape[0] != RES:
        # Simple nearest-neighbour resize
        indices_y = np.linspace(0, slope.shape[0] - 1, RES).astype(int)
        indices_x = np.linspace(0, slope.shape[1] - 1, RES).astype(int)
        slope_resized = slope[np.ix_(indices_y, indices_x)]
    else:
        slope_resized = slope

    # Splat weights: flat → grass, steep → stone, default low asphalt/concrete
    grass = np.clip(1.0 - slope_resized * 5, 0, 1)
    stone = np.clip(slope_resized * 5 - 0.3, 0, 1)
    asphalt = np.zeros_like(slope_resized)
    concrete = np.zeros_like(slope_resized)

    # Normalise so R+G+B+A = 1 per pixel
    total = grass + stone + asphalt + concrete + 1e-6
    grass /= total
    stone /= total
    asphalt /= total
    concrete /= total

    # Pack into RGBA8
    splat = np.zeros((RES, RES, 4), dtype=np.uint8)
    splat[:, :, 0] = (grass * 255).astype(np.uint8)
    splat[:, :, 1] = (asphalt * 255).astype(np.uint8)
    splat[:, :, 2] = (stone * 255).astype(np.uint8)
    splat[:, :, 3] = (concrete * 255).astype(np.uint8)

    raw_path = out_dir / "splatmap.raw"
    splat.tofile(str(raw_path))
    print(f"[terrain] Wrote splatmap → {raw_path}  ({RES}×{RES}, RGBA8)")

    meta = {"width": RES, "height": RES, "channels": 4, "format": "rgba8"}
    meta_path = out_dir / "splatmap.json"
    meta_path.write_text(json.dumps(meta, indent=2))

    return raw_path
