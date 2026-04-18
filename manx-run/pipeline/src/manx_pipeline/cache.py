"""Content-hash caching for the generated/ layer."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from manx_pipeline.config import PipelineConfig


def content_hash(*inputs: str | bytes) -> str:
    """Deterministic SHA-256 of concatenated inputs."""
    h = hashlib.sha256()
    for i in inputs:
        h.update(i.encode() if isinstance(i, str) else i)
    return h.hexdigest()[:16]


def is_cached(cfg: PipelineConfig, stage: str, inputs: dict) -> bool:
    """Check if a stage output is already cached with identical inputs."""
    cache_dir = cfg.tile_dir / ".cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    manifest = cache_dir / f"{stage}.json"
    if not manifest.exists():
        return False
    current = content_hash(json.dumps(inputs, sort_keys=True))
    stored = json.loads(manifest.read_text()).get("hash", "")
    return current == stored


def write_cache(cfg: PipelineConfig, stage: str, inputs: dict) -> None:
    """Mark a stage as cached with its input hash."""
    cache_dir = cfg.tile_dir / ".cache"
    cache_dir.mkdir(parents=True, exist_ok=True)
    manifest = cache_dir / f"{stage}.json"
    current = content_hash(json.dumps(inputs, sort_keys=True))
    manifest.write_text(json.dumps({"hash": current}))
