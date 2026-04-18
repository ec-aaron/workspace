# Manx Run — M0 Implementation Plan

## Overview

Manx Run is a browser-playable, GTA-style open-world driving game set on the Isle of Man. M0 delivers a vertical slice covering ~4 km² around Douglas with a single driveable car on real OSM-derived roads, extruded building footprints, DEM terrain, and vegetation scatter — all streamed via 3D Tiles.

---

## Monorepo Layout

```
manx-run/
├── README.md
├── ATTRIBUTION.md
├── DECISIONS.md
├── package.json                  # Root workspace (npm workspaces)
├── tsconfig.base.json
├── .gitignore
├── client/                       # Three.js web app (Vite + TypeScript)
│   ├── package.json
│   ├── tsconfig.json
│   ├── vite.config.ts
│   ├── index.html
│   ├── public/
│   │   └── coi-serviceworker.js  # Fallback for SharedArrayBuffer
│   └── src/
│       ├── main.ts               # Entry point
│       ├── core/
│       │   ├── App.ts            # Bootstrap, resize loop, RAF
│       │   ├── Clock.ts          # Fixed-timestep game loop
│       │   └── InputManager.ts   # Keyboard state (WASD + Space)
│       ├── renderer/
│       │   ├── TileStreamer.ts   # 3d-tiles-renderer-js wrapper
│       │   ├── Sky.ts            # Preetham/Hosek-Wilkie sky
│       │   ├── TerrainShader.ts  # Custom terrain material (splatmap + heightmap displacement)
│       │   ├── ShadowManager.ts  # CSM 2–3 cascades, 1024²
│       │   └── StatsOverlay.ts   # FPS / draw-calls / memory / heap
│       ├── physics/
│       │   ├── PhysicsWorker.ts  # Web Worker entry (Rapier WASM)
│       │   ├── VehicleController.ts  # DynamicRayCastVehicleController wrapper
│       │   └── PhysicsBridge.ts  # SharedArrayBuffer message protocol
│       ├── world/
│       │   ├── CoordSystem.ts    # WGS84 → UTM 30N → world-space
│       │   ├── TileManager.ts    # Tile lifecycle & memory budget
│       │   └── SpawnManager.ts   # Vehicle spawn from corrections annotations
│       └── debug/
│           └── DebugUI.ts        # Hotkey-toggled stats overlay
├── pipeline/                     # Python data pipeline
│   ├── pyproject.toml
│   ├── requirements.txt
│   ├── src/
│   │   └── manx_pipeline/
│   │       ├── __init__.py
│   │       ├── cli.py            # Click CLI: build-tile, build-all, refresh-osm, validate-corrections
│   │       ├── config.py         # Bounding boxes, UTM zone, seed, paths
│   │       ├── coords.py         # WGS84 ↔ UTM 30N transforms
│   │       ├── dem.py            # DEM download & heightmap extraction
│   │       ├── osm.py            # OSM extract → FlatGeobuf/GeoJSON
│   │       ├── corrections.py    # Load/merge correction patches
│   │       ├── terrain.py        # Heightmap + splatmap → KTX2
│   │       ├── buildings.py      # Footprint extrusion → merged GLB
│   │       ├── roads.py          # Road ribbon mesh generation
│   │       ├── props.py          # Vegetation/street-furniture scatter → instances.bin
│   │       ├── glb_pack.py       # Merge, atlas, Meshopt+KTX2 via gltf-transform
│   │       ├── tileset.py        # 3D Tiles tileset.json generation
│   │       └── cache.py          # Content-hash caching for generated/ layer
│   └── corrections/              # Git-tracked correction patches
│       └── tile_424_5475/
│           └── corrections.geojson
├── tiles/                        # Generated output (gitignored)
│   └── douglas/
│       ├── tileset.json
│       └── tile_424_5475/
│           ├── heightmap.ktx2
│           ├── splatmap.ktx2
│           ├── buildings.glb
│           ├── roads.glb
│           ├── props_instances.bin
│           └── tileset.json      # Per-tile sub-tileset
├── data/                         # Raw data downloads (gitignored)
│   ├── osm/
│   │   └── isle-of-man-latest.osm.pbf
│   └── dem/
│       └── Copernicus_DSM_COG_30_*.tif
└── tests/
    └── e2e/
        ├── playwright.config.ts
        └── drive-douglas.spec.ts
```

---

## Phase 0: Project Scaffolding

### Step 0.1 — Initialise monorepo
- Create root `package.json` with npm workspaces (`client/`, `tests/`)
- Add `tsconfig.base.json` with strict mode, ES2022 target, module NodeNext
- `.gitignore` covering `data/`, `tiles/`, `node_modules/`, `*.ktx2`, `*.glb`, `__pycache__`
- `DECISIONS.md` — living decision log (first entry: why UTM 30N, why 1 km tiles)

### Step 0.2 — Vite + Three.js client scaffold
- `npm create vite@latest client -- --template vanilla-ts`
- Install: `three @types/three 3d-tiles-renderer @dimforge/rapier3d-compat`
- Configure Vite: WASM support (`vite-plugin-wasm`), COOP/COEP headers in dev server, `assetsInclude` for `.bin`/`.ktx2`
- Verify: blank scene renders a grid helper, FPS counter visible

### Step 0.3 — Python pipeline scaffold
- `pip install pyosmium geopandas shapely rasterio py3dtiles click ktx2` (or equivalent)
- `pyproject.toml` with entry-points for the CLI
- Verify: `python -m manx_pipeline --help` prints commands

### Step 0.4 — Playwright harness
- Install Playwright, headless Chromium
- Smoke test: opens `index.html`, waits for canvas, screenshots blank scene

---

## Phase 1: Single Tile End-to-End (the "golden path")

This phase gets ONE tile (`tile_424_5475` — Douglas town centre) from raw data to rendered in browser.

### Step 1.1 — Coordinate system & tile grid
- Define the Douglas bounding box in WGS84: roughly 54.13°N–54.17°N, -4.50°W to -4.46°W
- Convert to UTM 30N (EPSG:32630). Douglas centre ≈ 54.15°N, -4.48°W → E ~424000, N ~6007500 (approximate)
- Tile grid anchored to round km: the tile containing Douglas centre is `tile_424_5475` where easting_km=424, northing_km=5475 (first 3 digits of northing in km — need to verify exact UTM coords)
- Implement `coords.py`: WGS84 ↔ UTM 30N conversion with `pyproj`/`osr` 
- Implement `CoordSystem.ts` on client side matching same transform

### Step 1.2 — DEM download & terrain layer
- Download Copernicus GLO-30 DEM tiles covering Douglas from AWS S3 (`copernicus-dem-30m` bucket)
- The DEM tile naming: `Copernicus_DSM_COG_30_N_54_00_W_005_00` etc.
- Crop to tile bbox, resample to 513×513 (2 m postings ≈ 1 km tile), write as 16-bit single-channel KTX2
- Generate splatmap: classify terrain from slope + curvature → grass/rock/asphalt/soil weights, write RGBA8 KTX2
- Client: write `TerrainShader.ts` — vertex shader displaces Y from heightmap texture, fragment blends 4 materials via splatmap

### Step 1.3 — OSM extract & processing
- Download Geofabrik Isle of Man PBF (~5.4 MB)
- Filter to Douglas bbox with `osmium extract` or `osmium-tool`
- Extract: buildings (way[polygon], tag `building`), roads (way, tag `highway`), land-use, vegetation
- Write `osm.py`: parse PBF → GeoJSON per feature-type, projected to UTM 30N
- Store per-tile extracts as FlatGeobuf (or GeoJSON for M0 simplicity)

### Step 1.4 — Buildings layer
- Read building footprints from OSM extract
- Extrude: height from `height` tag or `building:levels` tag (default 3 levels = 10 m)
- Merge all buildings per tile into a single mesh with vertex colors or a simple material atlas
- Export as GLB with Meshopt compression + KTX2 textures via `gltf-transform` CLI (or `gltfpack`)
- Place at `tiles/douglas/tile_424_5475/buildings.glb`

### Step 1.5 — Roads layer
- Extract highway ways from OSM
- Generate ribbon mesh: width from highway tag (residential=6m, trunk=8m, motorway=10m, etc.)
- UV-map road surface with tiling asphalt texture
- Merge into single `roads.glb` per tile

### Step 1.6 — Props / vegetation scatter
- Seed-based pseudo-random scatter of trees along green spaces (landuse=grass, leisure=park)
- Poisson-disk sampling seeded by `hash(tile_id, global_seed)`
- Output: binary `props_instances.bin` — array of `{x, y, z, rot_y, scale, type_id}` structs
- Client: `InstancedMesh` per prop type (tree, bench, lamp post), read from `.bin`

### Step 1.7 — Tileset.json generation
- Generate OGC 3D Tiles 1.0 `tileset.json` for each tile's content
- Root `tileset.json` aggregates all leaf tiles with bounding volumes and geometricError
- Each tile content references its GLB files as `b3dm` or simply as GLB (3D Tiles 1.1 supports GLB directly)
- Use 3D Tiles 1.1 format with `.glb` content to avoid b3dm wrapping overhead

### Step 1.8 — Client tile streaming
- Integrate `3d-tiles-renderer-js` `TilesRenderer`
- Load the root `tileset.json`, set camera, verify tile loads and renders terrain + buildings + roads
- Orbit camera controls for initial testing (no car yet)
- Validate: screenshot shows Douglas buildings on terrain

---

## Phase 2: Driving & Physics

### Step 2.1 — Rapier physics worker
- Web Worker loading `@dimforge/rapier3d-compat` WASM
- SharedArrayBuffer ring buffer for physics state (positions, velocities)
- `PhysicsBridge.ts`: main-thread side that posts input state and reads physics results each frame
- Terrain collider: build heightfield collider from the heightmap data for loaded tiles

### Step 2.2 — Vehicle controller
- `DynamicRayCastVehicleController` with 4 wheels
- Suspension: stiffness ~30, damping ~2.5 (tunable)
- Engine force mapped to W key, brake to S, steering to A/D, handbrake to Space
- Camera: third-person chase cam behind car

### Step 2.3 — Car model
- Simple box-ish car mesh (can be a placeholder GLB or procedurally generated)
- Wheel meshes attached to vehicle controller wheel transforms
- Headlights (two spot lights), taillights (emissive red)

### Step 2.4 — Terrain collider sync
- When a tile streams in, create Rapier heightfield collider from its heightmap
- When a tile unloads, remove collider
- Physics world origin = tile grid origin; all positions in UTM meters

---

## Phase 3: Visual Quality

### Step 3.1 — Sky and lighting
- Preetham or Hosek-Wilkie analytical sky shader
- Single directional light (sun) matching sky's sun position
- Per-tile irradiance probe (can be a single ambient value for M0)

### Step 3.2 — Shadows
- CSM with 2–3 cascades, 1024² each, only for the car + nearby dynamic objects
- Baked ambient occlusion in per-tile shadow texture for static geometry (stretch goal; can defer to post-M0)

### Step 3.3 — Fog / atmosphere
- Distance fog matching sky color for horizon blending
- Helps mask tile loading pop-in

---

## Phase 4: Corrections Layer & CLI

### Step 4.1 — Corrections format
- GeoJSON FeatureCollection per tile, each feature has `id` matching OSM feature ID
- Properties: `op` (add/replace/delete), plus normal OSM-like tags
- `annotations` feature type for game-only metadata (spawn points, etc.)

### Step 4.2 — CLI commands
- `build-tile <tile_id>`: runs layers 1→4, caches if inputs unchanged
- `build-all`: parallel build across tiles (multiprocessing)
- `refresh-osm`: download new PBF, diff against previous, flag conflicts
- `validate-corrections`: schema validation, orphan-ID check

---

## Phase 5: Testing & Performance

### Step 5.1 — Playwright test harness
- Boot the game headlessly with WebGL software rendering (`--use-gl=swiftshader`)
- Drive scripted route via keyboard simulation
- Assert: no console errors, FPS ≥ 30 at checkpoints, memory ≤ 2 GB heap
- Screenshot at waypoints for visual regression

### Step 5.2 — Performance instrumentation
- `StatsOverlay.ts`: toggle with F3 key
  - FPS (average over 60 frames)
  - Draw calls (from `renderer.info`)
  - Triangle count (from `renderer.info`)
  - JS heap (from `performance.memory` if available)
  - Loaded tile count & resident data estimate

### Step 5.3 — Budget assertions
- Playwright asserts draw calls ≤ 1500, triangles ≤ 2M, heap ≤ 2GB
- Budget validated at 3 checkpoints along the drive route

---

## Phase 6: Documentation & Deployment

### Step 6.1 — README.md
- Prerequisites (Node 20+, Python 3.11+, GDAL CLI tools)
- Quick-start: clone → `npm install` → `pip install` → `build-tile tile_424_5475` → `npm run dev`
- Correction authoring walkthrough with a worked example (move a building, add a spawn point)
- Extending to more tiles

### Step 6.2 — ATTRIBUTION.md
- OSM © OpenStreetMap contributors (ODbL)
- Copernicus DEM © EU Copernicus (CC-BY)
- data.gov.im attribution if used
- Three.js, Rapier, 3d-tiles-renderer-js licenses

### Step 6.3 — Deployment config
- Vite build → static site
- `_headers` file for Netlify/Vercel/Cloudflare Pages: COOP + COEP
- Fallback: include `coi-serviceworker.js` for hosts without header control
- Verify `crossOriginIsolated` in production

---

## Key Technical Decisions

| Decision | Choice | Rationale |
|---|---|---|
| 3D Tiles version | 1.1 with GLB content | Avoids b3dm wrapping; 3d-tiles-renderer-js supports it |
| Tile content format | Raw GLB (not b3dm/i3dm) | Simpler pipeline, works with 3D Tiles 1.1 |
| Heightmap resolution | 513×513 per km² (~2m postings) | Matches 30m DEM upsampled reasonably; power-of-2+1 for vertex displacement |
| Road mesh approach | Ribbon geometry with UV tiling | Simpler than spline-based; sufficient for M0 |
| Physics terrain | Rapier Heightfield collider | Direct from heightmap; one per tile |
| Vehicle auth | Server-authoritative not needed for M0 | Single-player, no sync concerns |
| KTX2 textures | BasisU supercompression | Universal GPU decode, smallest download |
| Corrections format | GeoJSON patches keyed by OSM ID | Human-readable, diffable in git, easy merge |

---

## Dependency Risk Matrix

| Risk | Mitigation |
|---|---|
| 3d-tiles-renderer-js may not load custom GLB tilesets easily | Test early in Phase 1; fallback: write custom GLB loader with same LOD logic |
| Rapier vehicle controller API stability | Pin `@dimforge/rapier3d-compat@0.12` or latest stable; wrap in adapter |
| Copernicus DEM download requires ESA credentials | Use AWS open bucket (`copernicus-dem-30m`) or OpenTopography API |
| WASM + Worker + SharedArrayBuffer complexity | COOP/COEP headers from day one; coi-serviceworker fallback |
| py3dtiles API may not match our custom tile layout | May write tileset.json generator from scratch (simple JSON structure) |

---

## Milestone Acceptance Criteria

| Milestone | Criteria |
|---|---|
| Phase 1 complete | `build-tile tile_424_5475` produces valid tileset; browser renders terrain + buildings + roads with orbit camera |
| Phase 2 complete | WASD drives a car on terrain; physics stays grounded on heightmap |
| Phase 3 complete | Sky + shadows + fog; car casts shadow; screenshot looks recognisably Douglas-ish |
| Phase 4 complete | `refresh-osm` runs without error; `validate-corrections` catches schema errors |
| Phase 5 complete | Playwright test passes with FPS ≥ 30, draw calls ≤ 1500, heap ≤ 2 GB |
| M0 shipped | README + ATTRIBUTION complete; deployed build loads in ≤ 50 MB; all Playwright tests green |
