"""Corrections layer — load and merge hand-authored GeoJSON patches.

Corrections are stored in ``corrections/<tile_id>/corrections.geojson``.
Each feature has an ``op`` property: "add", "replace", or "delete".
Features with ``manx:type`` in properties are game annotations (not OSM overrides).
"""

from __future__ import annotations

import json
from pathlib import Path

from manx_pipeline.config import PipelineConfig


def load_corrections(cfg: PipelineConfig) -> dict[str, dict]:
    """Load corrections for a tile, keyed by feature ID.

    Returns {feature_id: feature} for all corrections.
    """
    cdir = Path(cfg.corrections_dir)
    corrections: dict[str, dict] = {}

    if not cdir.exists():
        return corrections

    for geojson_file in cdir.glob("*.geojson"):
        data = json.loads(geojson_file.read_text())
        for feat in data.get("features", []):
            fid = str(feat.get("id", feat.get("properties", {}).get("id", "")))
            if fid:
                corrections[fid] = feat

    if corrections:
        print(f"[corrections] Loaded {len(corrections)} corrections from {cdir}")
    return corrections


def apply_corrections(
    osm_features: list[dict],
    corrections: dict[str, dict],
) -> list[dict]:
    """Merge corrections into OSM features.

    - ``replace``: override geometry/tags of existing OSM feature
    - ``delete``: remove OSM feature
    - ``add``: insert new feature (not in OSM data)
    """
    result: list[dict] = []
    deleted_ids: set[str] = set()

    # Index OSM features by their ID
    osm_index: dict[str, dict] = {}
    for feat in osm_features:
        fid = str(feat.get("id", ""))
        osm_index[fid] = feat

    # Process corrections
    for cid, cfeat in corrections.items():
        op = cfeat.get("properties", {}).get("op", "add")
        if op == "delete":
            deleted_ids.add(cid)
        elif op == "replace" and cid in osm_index:
            # Keep OSM id but override geometry/tags
            merged = dict(osm_index[cid])
            merged["geometry"] = cfeat.get("geometry", merged["geometry"])
            merged["properties"].update(cfeat.get("properties", {}))
            osm_index[cid] = merged
        elif op == "add":
            osm_index[cid] = cfeat

    # Build output, excluding deletes
    for fid, feat in osm_index.items():
        if fid not in deleted_ids:
            result.append(feat)

    return result


def validate_corrections(corrections_dir: str = "corrections") -> list[str]:
    """Lint all correction files. Returns list of error strings."""
    errors: list[str] = []
    cdir = Path(corrections_dir)

    if not cdir.exists():
        return errors

    for geojson_file in cdir.rglob("*.geojson"):
        try:
            data = json.loads(geojson_file.read_text())
        except json.JSONDecodeError as e:
            errors.append(f"{geojson_file}: invalid JSON — {e}")
            continue

        for feat in data.get("features", []):
            fid = feat.get("id", "")
            props = feat.get("properties", {})
            op = props.get("op")

            if not fid:
                errors.append(f"{geojson_file}: feature missing 'id'")
            if op not in ("add", "replace", "delete"):
                errors.append(
                    f"{geojson_file}: feature {fid} has invalid op '{op}' "
                    f"(must be add/replace/delete)"
                )

    return errors
