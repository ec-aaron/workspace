"""OSM data extraction: PBF → per-tile GeoJSON.

Uses pyosmium to parse the Geofabrik Isle of Man PBF extract,
filtering buildings, roads, and land-use within each tile's bbox.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from manx_pipeline.config import PipelineConfig
from manx_pipeline.coords import tile_bounds, tile_center_wgs84


def download_osm_extract(cfg: PipelineConfig) -> Path:
    """Download the Geofabrik Isle of Man PBF if not cached."""
    osm_dir = Path(cfg.data_dir) / "osm"
    osm_dir.mkdir(parents=True, exist_ok=True)
    dest = osm_dir / "isle-of-man-latest.osm.pbf"

    if dest.exists():
        print(f"[osm] Cached: {dest}")
        return dest

    url = "https://download.geofabrik.de/europe/isle-of-man-latest.osm.pbf"
    print(f"[osm] Downloading {url} …")
    import urllib.request
    urllib.request.urlretrieve(url, str(dest))
    return dest


def _tile_wgs84_bounds(tile_id: str) -> tuple[float, float, float, float]:
    """Return (west, south, east, north) in WGS84 degrees for osmium extract."""
    sw, ne = tile_bounds(tile_id)
    sw_lon, sw_lat = tile_center_wgs84(tile_id)  # approximate
    # We need corner coords, not centre
    from manx_pipeline.coords import utm_to_wgs84
    west_lon, south_lat = utm_to_wgs84(sw.easting, sw.northing)
    east_lon, north_lat = utm_to_wgs84(ne.easting, ne.northing)
    return west_lon, south_lat, east_lon, north_lat


def extract_tile_osm(cfg: PipelineConfig) -> Path:
    """Clip the OSM PBF to the tile bbox using osmium tool.

    Writes a per-tile PBF and returns its path.
    """
    pbf_path = cfg.osm_path
    if not pbf_path.exists():
        print(f"[osm] PBF not found at {pbf_path}, downloading …")
        download_osm_extract(cfg)

    if not pbf_path.exists():
        raise FileNotFoundError(f"OSM PBF not found: {pbf_path}")

    west, south, east, north = _tile_wgs84_bounds(cfg.tile_id)
    out_dir = cfg.tile_dir / "osm"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_pbf = out_dir / f"{cfg.tile_id}.osm.pbf"

    if out_pbf.exists():
        print(f"[osm] Tile extract cached: {out_pbf}")
        return out_pbf

    bbox_str = f"{west},{south},{east},{north}"
    print(f"[osm] Extracting bbox {bbox_str} → {out_pbf}")
    subprocess.run(
        ["osmium", "extract", "-b", bbox_str, "-o", str(out_pbf), str(pbf_path)],
        check=True,
    )
    return out_pbf


def parse_osm_to_geojson(cfg: PipelineConfig) -> dict[str, Path]:
    """Parse the tile PBF into per-feature-type GeoJSON files.

    Returns dict mapping feature type → path:
      buildings.geojson, roads.geojson, landuse.geojson
    """
    import osmium
    import shapely.geometry as geom
    import shapely.ops as ops

    pbf_path = cfg.osm_path
    out_dir = cfg.tile_dir / "osm"
    out_dir.mkdir(parents=True, exist_ok=True)

    buildings_path = out_dir / "buildings.geojson"
    roads_path = out_dir / "roads.geojson"
    landuse_path = out_dir / "landuse.geojson"

    if buildings_path.exists() and roads_path.exists() and landuse_path.exists():
        print("[osm] GeoJSON extracts cached")
        return {
            "buildings": buildings_path,
            "roads": roads_path,
            "landuse": landuse_path,
        }

    sw, ne = tile_bounds(cfg.tile_id)

    buildings: list[dict] = []
    roads: list[dict] = []
    landuse_features: list[dict] = []

    class Handler(osmium.SimpleHandler):
        def __init__(self):
            super().__init__()
            self._coords: dict[int, tuple[float, float]] = {}

        def node(self, n: osmium.osm.Node):
            self._coords[n.id] = (n.lon, n.lat)

        def way(self, w: osmium.osm.Way):
            # Collect buildings
            tags = {t.k: t.v for t in w.tags}
            if "building" in tags and len(w.nodes) >= 4:
                try:
                    coords = [(self._coords[nd.ref][0], self._coords[nd.ref][1])
                              for nd in w.nodes if nd.ref in self._coords]
                    if len(coords) < 4:
                        return
                    poly = geom.Polygon(coords)
                    if not poly.is_valid:
                        return
                    # Project to UTM
                    from manx_pipeline.coords import wgs84_to_utm
                    utm_coords = []
                    for lon, lat in coords:
                        uc = wgs84_to_utm(lon, lat)
                        utm_coords.append((uc.easting, uc.northing))
                    buildings.append({
                        "type": "Feature",
                        "id": f"way/{w.id}",
                        "properties": {
                            "osm_id": w.id,
                            "height": tags.get("height"),
                            "building:levels": tags.get("building:levels", "3"),
                            "name": tags.get("name", ""),
                        },
                        "geometry": geom.mapping(geom.Polygon(utm_coords)),
                    })
                except Exception:
                    pass

            # Collect roads
            if "highway" in tags and len(w.nodes) >= 2:
                try:
                    coords = [(self._coords[nd.ref][0], self._coords[nd.ref][1])
                              for nd in w.nodes if nd.ref in self._coords]
                    if len(coords) < 2:
                        return
                    from manx_pipeline.coords import wgs84_to_utm
                    utm_coords = [(wgs84_to_utm(lon, lat).easting,
                                   wgs84_to_utm(lon, lat).northing)
                                  for lon, lat in coords]
                    road_type = tags["highway"]
                    width = {"motorway": 10, "trunk": 8, "primary": 7,
                             "secondary": 6, "tertiary": 5, "residential": 5,
                             "unclassified": 4, "service": 3}.get(road_type, 4)
                    roads.append({
                        "type": "Feature",
                        "id": f"way/{w.id}",
                        "properties": {
                            "osm_id": w.id,
                            "highway": road_type,
                            "name": tags.get("name", ""),
                            "width": width,
                            "surface": tags.get("surface", "asphalt"),
                        },
                        "geometry": geom.mapping(geom.LineString(utm_coords)),
                    })
                except Exception:
                    pass

            # Collect land-use
            if "landuse" in tags or "leisure" in tags or "natural" in tags:
                try:
                    if len(w.nodes) < 3:
                        return
                    coords = [(self._coords[nd.ref][0], self._coords[nd.ref][1])
                              for nd in w.nodes if nd.ref in self._coords]
                    if len(coords) < 3:
                        return
                    from manx_pipeline.coords import wgs84_to_utm
                    utm_coords = [(wgs84_to_utm(lon, lat).easting,
                                   wgs84_to_utm(lon, lat).northing)
                                  for lon, lat in coords]
                    landuse_features.append({
                        "type": "Feature",
                        "id": f"way/{w.id}",
                        "properties": {
                            "osm_id": w.id,
                            "landuse": tags.get("landuse", tags.get("leisure", tags.get("natural", ""))),
                        },
                        "geometry": geom.mapping(geom.Polygon(utm_coords)),
                    })
                except Exception:
                    pass

    handler = Handler()
    handler.apply_file(str(pbf_path), locations=True)

    # Write GeoJSON outputs
    for features, path in [
        (buildings, buildings_path),
        (roads, roads_path),
        (landuse_features, landuse_path),
    ]:
        fc = {"type": "FeatureCollection", "features": features}
        path.write_text(json.dumps(fc, indent=2))
        print(f"[osm] Wrote {len(features)} features → {path}")

    return {
        "buildings": buildings_path,
        "roads": roads_path,
        "landuse": landuse_path,
    }
