"""DEM download and heightmap extraction.

Downloads Copernicus GLO-30 DEM tiles from the AWS open-data bucket,
crops to tile bounds, and writes a 16-bit numpy array.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import numpy as np

try:
    import rasterio
    from rasterio.merge import merge
    from rasterio.warp import calculate_default_transform, reproject, Resampling
    HAS_RASTERIO = True
except ImportError:
    HAS_RASTERIO = False

from manx_pipeline.config import PipelineConfig
from manx_pipeline.coords import tile_bounds, utm_to_wgs84


# Copernicus DEM GLO-30 on AWS S3 (open access)
# Tile naming: Copernicus_DSM_COG_30_{NS}{lat:02d}_00_{EW}{lon:03d}_00_DEM.tif
# Lat/lon are the SW corner of a 1°×1° tile.
DEM_S3_BASE = (
    "https://copernicus-dem-30m.s3.eu-central-1.amazonaws.com"
    "/Copernicus_DSM_COG_30_{ns}{lat:02d}_00_{ew}{lon:03d}_00_DEM.tif"
)


def _dem_tile_names(lon: float, lat: float) -> list[str]:
    """Return the S3 keys for DEM tiles covering the given lat/lon bbox."""
    # Each Copernicus tile covers 1°×1°, named by its SW corner.
    # Isle of Man: lon -5 to -4, lat 54 to 55
    # That gives us one tile: N54_W005 (lat 54, lon -5)
    # But Douglas is at -4.48 so it might also touch N54_W004
    lon_floor = int(-5)  # -5
    lat_floor = int(54)
    names = []
    for lat_int in range(lat_floor, lat_floor + 2):
        for lon_int in range(lon_floor, lon_floor + 2):
            ns = "N" if lat_int >= 0 else "S"
            ew = "E" if lon_int >= 0 else "W"
            name = DEM_S3_BASE.format(
                ns=ns,
                lat=abs(lat_int),
                ew=ew,
                lon=abs(lon_int),
            )
            names.append(name)
    return names


def download_dem(cfg: PipelineConfig) -> list[Path]:
    """Download DEM tiles covering the Douglas region if not cached.

    Returns list of local TIFF paths.
    """
    if not HAS_RASTERIO:
        print("[dem] rasterio not installed — skipping DEM download")
        return []

    dem_dir = Path(cfg.data_dir) / "dem"
    dem_dir.mkdir(parents=True, exist_ok=True)

    urls = _dem_tile_names(-4.5, 54.15)
    local_paths: list[Path] = []

    for url in urls:
        fname = url.rsplit("/", 1)[-1]
        local = dem_dir / fname
        if local.exists():
            print(f"[dem] Cached: {local}")
            local_paths.append(local)
            continue

        print(f"[dem] Downloading {fname} …")
        import urllib.request
        try:
            urllib.request.urlretrieve(url, str(local))
            local_paths.append(local)
        except Exception as exc:
            print(f"[dem] Failed to download {url}: {exc}")

    return local_paths


def build_heightmap(cfg: PipelineConfig) -> np.ndarray | None:
    """Crop DEM to tile bounds, resample to HEIGHTMAP_RES×HEIGHTMAP_RES, return 16-bit array.

    Returns a numpy array of shape (HEIGHTMAP_RES, HEIGHTMAP_RES) with float32 elevations,
    or None if rasterio is unavailable / no DEM data found.
    """
    if not HAS_RASTERIO:
        print("[dem] rasterio not available — returning flat heightmap")
        return _flat_heightmap(cfg)

    from manx_pipeline.config import HEIGHTMAP_RES
    sw, ne = tile_bounds(cfg.tile_id)

    dem_files = list(Path(cfg.data_dir).joinpath("dem").glob("*.tif"))
    if not dem_files:
        print("[dem] No DEM files found, returning flat heightmap")
        return _flat_heightmap(cfg)

    # Open all DEM tiles and merge
    datasets = [rasterio.open(f) for f in dem_files]
    mosaic, _ = merge(datasets)
    for ds in datasets:
        ds.close()

    # Crop to tile bounds in UTM
    from rasterio.transform import from_bounds
    from rasterio.crs import CRS

    dst_transform, dst_width, dst_height = calculate_default_transform(
        CRS.from_epsg(32630), CRS.from_epsg(32630),
        HEIGHTMAP_RES, HEIGHTMAP_RES,
        left=sw.easting, bottom=sw.northing,
        right=ne.easting, top=ne.northing,
    )

    heightmap = np.zeros((HEIGHTMAP_RES, HEIGHTMAP_RES), dtype=np.float32)
    reproject(
        mosaic,
        heightmap,
        src_crs=CRS.from_epsg(32630),
        dst_crs=CRS.from_epsg(32630),
        src_transform=datasets[0].transform if datasets else None,
        dst_transform=dst_transform,
        dst_shape=(HEIGHTMAP_RES, HEIGHTMAP_RES),
        resampling=Resampling.bilinear,
    )

    return heightmap


def _flat_heightmap(cfg: PipelineConfig) -> np.ndarray:
    """Fallback flat heightmap for testing without DEM data."""
    from manx_pipeline.config import HEIGHTMAP_RES
    return np.zeros((HEIGHTMAP_RES, HEIGHTMAP_RES), dtype=np.float32)
