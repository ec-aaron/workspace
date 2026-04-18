"""CLI entry-point for the Manx Run pipeline."""

from __future__ import annotations

import click

from manx_pipeline.config import PipelineConfig
from manx_pipeline.coords import douglas_tiles


@click.group()
def cli() -> None:
    """Manx Run — Isle of Man tile pipeline."""


@cli.command()
@click.argument("tile_id")
@click.option("--data-dir", default="../data", help="Root directory for raw data")
@click.option("--output-dir", default="../tiles", help="Output tile directory")
@click.option("--seed", default=42, type=int, help="Global deterministic seed")
def build_tile(tile_id: str, data_dir: str, output_dir: str, seed: int) -> None:
    """Build a single tile through all four layers."""
    cfg = PipelineConfig(tile_id=tile_id, data_dir=data_dir, output_dir=output_dir, seed=seed)

    click.echo(f"Building tile {tile_id} …")

    from manx_pipeline.dem import build_heightmap
    from manx_pipeline.terrain import generate_heightmap, generate_splatmap
    from manx_pipeline.osm import extract_tile_osm, parse_osm_to_geojson
    from manx_pipeline.corrections import load_corrections
    from manx_pipeline.buildings import generate_buildings
    from manx_pipeline.roads import generate_roads
    from manx_pipeline.props import generate_props
    from manx_pipeline.tileset import write_tile_tileset

    # Layer 1 — base (DEM → heightmap + splatmap)
    click.echo("  [1/4] Terrain …")
    heightmap = build_heightmap(cfg)
    generate_heightmap(cfg)
    generate_splatmap(cfg, heightmap)

    # Layer 2 — OSM extract
    click.echo("  [2/4] OSM extract …")
    extract_tile_osm(cfg)
    parse_osm_to_geojson(cfg)

    # Layer 3 — Corrections
    click.echo("  [3/4] Corrections …")
    corrections = load_corrections(cfg)
    click.echo(f"    {len(corrections)} corrections loaded")

    # Layer 4 — Generated outputs
    click.echo("  [4/4] Generating assets …")
    generate_buildings(cfg)
    generate_roads(cfg)
    generate_props(cfg)
    write_tile_tileset(cfg)

    click.echo(f"✓ tile {tile_id} → {cfg.tile_dir}")


@cli.command()
@click.option("--data-dir", default="../data")
@click.option("--output-dir", default="../tiles")
@click.option("--seed", default=42, type=int)
@click.option("--workers", default=1, type=int, help="Parallel tile workers")
def build_all(data_dir: str, output_dir: str, seed: int, workers: int) -> None:
    """Build every tile in the Douglas region."""
    tiles = douglas_tiles()
    click.echo(f"Building {len(tiles)} tiles: {tiles}")
    for tid in tiles:
        click.echo(f"\n=== {tid} ===")
        try:
            build_tile.invoke(click.Context(build_tile), args=[
                tid, "--data-dir", data_dir, "--output-dir", output_dir, "--seed", str(seed),
            ])
        except Exception as exc:
            click.echo(f"  ERROR: {exc}", err=True)


@cli.command()
@click.option("--data-dir", default="../data")
def refresh_osm(data_dir: str) -> None:
    """Pull latest OSM extract and diff against corrections."""
    click.echo("refresh-osm: checking for updates …")
    click.echo("(not yet implemented)")


@cli.command()
@click.option("--corrections-dir", default="corrections")
def validate_corrections(corrections_dir: str) -> None:
    """Lint the corrections layer against the current OSM snapshot."""
    from manx_pipeline.corrections import validate_corrections
    errors = validate_corrections(corrections_dir)
    if errors:
        for e in errors:
            click.echo(f"  ✗ {e}", err=True)
        raise SystemExit(1)
    else:
        click.echo("✓ No corrections errors found")


if __name__ == "__main__":
    cli()
