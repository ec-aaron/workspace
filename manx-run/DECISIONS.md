# Decision Log — Manx Run

## D001: UTM Zone 30N (EPSG:32630) as world coordinate system

**Date**: 2026-04-18
**Context**: We need a flat metric coordinate system for physics, tile gridding, and world-space rendering.
**Options considered**:
- Web Mercator (EPSG:3857) — poor distance fidelity at 54°N latitude
- Local ENU (tangent plane at Douglas) — simple but non-standard, hard to extend
- UTM 30N (EPSG:32630) — metric, standard, Isle of Man sits squarely in zone 30
**Decision**: UTM 30N. Isle of Man (≈4.5°W) is within zone 30's range (−6° to 0°). Minimal distortion at this latitude (~0.4% scale factor). All coordinates in metres, tile grid snaps to integer km.

## D002: 1 km × 1 km tile grid

**Date**: 2026-04-18
**Context**: Need a tiling scheme that balances download size vs. coverage.
**Decision**: 1 km × 1 km tiles aligned to round UTM km coordinates. A single tile at ~513×513 heightmap + merged meshes fits comfortably within the per-tile memory budget. 4 km² M0 = 4 tiles → trivial streaming load.

## D003: 3D Tiles 1.1 with raw GLB content

**Date**: 2026-04-18
**Context**: Need a LOD/streaming format compatible with `3d-tiles-renderer-js`.
**Decision**: Use 3D Tiles 1.1 with `content.uri` pointing to `.glb` files directly (no b3dm wrapping). The NASA AMMOS renderer supports this format. Simpler pipeline — no batch table or feature table padding needed for our static geometry.

## D004: Heightmap as KTX2 texture, not geometry

**Date**: 2026-04-18
**Context**: Terrain could be pre-built mesh geometry or runtime-displaced from texture.
**Decision**: Store heightmap as KTX2 texture, displace vertices in the vertex shader. Benefits: smaller download (GPU-compressed), terrain LOD comes naturally via mipmaps, and the same texture drives both rendering and physics heightfield colliders. 513×513 R16 layout gives ~0.5 m precision in a ±256 m range at 16-bit.

## D005: Rapier on Web Worker with SharedArrayBuffer

**Date**: 2026-04-18
**Context**: Physics must not block the render thread. Rapier's WASM init is heavy.
**Decision**: Load Rapier WASM in a dedicated Web Worker. Communicate via SharedArrayBuffer (SAB) ring buffer for per-frame state (position, rotation, velocity). Input commands posted via `postMessage`. Requires COOP/COEP headers for SAB availability — enforced from day one.

## D006: Rapier heightfield nrows/ncols are cell counts, not point counts

**Date**: 2026-04-18
**Context**: Rapier3D `ColliderDesc.heightfield(nrows, ncols, heights, scale)` was causing WASM `unreachable` panic when creating heightfield colliders.
**Root cause**: In Rapier's API, `nrows` and `ncols` refer to the number of **cells** (triangles), not the number of sample points. The heights array must contain `(nrows+1) * (ncols+1)` values. Passing point counts (e.g. 513) as nrows/ncols expects 514×514=262,196 heights but only provides 513×513=263,169, causing a bounds-check panic in the WASM.
**Decision**: Always pass `cellCount = sampleCount - 1` for nrows/ncols. For our 513×513 heightmap downsampled to 129×129 points, we pass nrows=ncols=128 (128×128 cells, 129×129=16,641 height values). Also downsample by 4× for physics performance.

## D007: Rapier physics on main thread for M0

**Date**: 2026-04-18
**Context**: SharedArrayBuffer requires COOP/COEP headers which conflict with the deploy tool's health checker. Web Worker adds complexity.
**Decision**: For M0, run Rapier physics on the main thread. The SharedArrayBuffer worker bridge is deferred to a later milestone. COOP/COEP headers are removed from Vite config for now.
