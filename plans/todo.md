# Manx Run M0 — Task Tracker

## Phase 0: Project Scaffolding
- [x] 0.1 Initialise monorepo (npm workspaces, tsconfig.base.json, .gitignore)
- [x] 0.2 Vite + Three.js client scaffold with COOP/COEP headers, WASM plugin
- [x] 0.3 Python pipeline package with Click CLI (build-tile, build-all, refresh-osm, validate-corrections)
- [x] 0.4 Playwright test harness + smoke test stub
- [x] 0.5 Fix Sky.ts content (was TileStreamer copy-paste error)
- [x] 0.6 Add TerrainShader.ts, ShadowManager.ts, glb_pack.py, tileset.py, cache.py
- [x] 0.7 TypeScript compiles clean, Vite build succeeds, dev server starts
- [x] 0.8 Python CLI installs and runs (--help works)

## Phase 1: Single Tile End-to-End
- [x] 1.1 Implement coords.py fully (WGS84 ↔ UTM 30N, tile grid bounds)
- [x] 1.2 DEM download stub + fallback (Copernicus GLO-30 pipeline ready, fallback heightmap works)
- [x] 1.3 Heightmap generation (procedural + raw binary output)
- [x] 1.4 Procedural splatmap generation
- [x] 1.5 OSM extraction pipeline (osm.py with osmium-based clipping + pyosmium parsing)
- [x] 1.6 Corrections layer (GeoJSON patch merge with add/replace/delete)
- [x] 1.7 Building extrusion pipeline (buildings.py → JSON mesh)
- [x] 1.8 Road ribbon mesh generation (roads.py)
- [x] 1.9 Props scatter (Poisson-disk → props_instances.bin)
- [x] 1.10 Tileset.json generation (3D Tiles 1.1 format)
- [x] 1.11 Client: TileStreamer loads heightmap + buildings + roads + props from JSON/raw
- [x] 1.12 Client: Orbit camera rendering terrain + buildings + trees
- [x] 1.13 Procedural tile data generator (generate_procedural_tile.py)
- [ ] 1.14 Real DEM download (Copernicus GLO-30) → actual Douglas terrain
- [ ] 1.15 Real OSM extract (Geofabrik PBF) → real buildings/roads
- [ ] 1.16 KTX2 encoding for heightmap/splatmap (currently raw binary)
- [ ] 1.17 GLB/GLB packing for buildings + roads (currently JSON)

## Phase 2: Driving & Physics
- [ ] 2.1 Rapier WASM physics worker with SharedArrayBuffer bridge
- [x] 2.2 Heightfield collider from heightmap data (fixed: nrows/ncols = cell counts, not point counts)
- [x] 2.3 DynamicRayCastVehicleController car (4 wheels, suspension)
- [x] 2.4 WASD + Space input → physics (main-thread for M0)
- [x] 2.5 Car mesh + wheel meshes synced from physics state
- [x] 2.6 Third-person chase camera
- [x] 2.7 HUD speedometer + mode indicator
- [x] 2.8 V toggle orbit/drive, R reset car
- [x] 2.9 Shadow follows car in drive mode

## Phase 3: Visual Quality
- [ ] 3.1 Hosek-Wilkie / Preetham sky shader
- [ ] 3.2 Cascaded shadow maps (2–3 cascades, 1024²)
- [ ] 3.3 Distance fog matching sky horizon

## Phase 4: Corrections & CLI
- [ ] 4.1 Corrections GeoJSON schema + validator
- [ ] 4.2 Merge corrections into OSM layer during build
- [ ] 4.3 Full CLI: build-tile, build-all, refresh-osm, validate-corrections
- [ ] 4.4 Content-hash caching for generated/ layer

## Phase 5: Testing & Performance
- [ ] 5.1 Playwright: boot game, load tile, screenshot
- [ ] 5.2 Playwright: scripted drive route, FPS + budget assertions
- [x] 5.3 StatsOverlay with FPS, draw calls, triangles, heap, tile count

## Phase 6: Documentation & Deploy
- [ ] 6.1 README.md (setup, build-tile, correction authoring, extending)
- [ ] 6.2 ATTRIBUTION.md (ODbL, CC-BY, third-party licenses)
- [ ] 6.3 Production build + COOP/COEP deployment config
- [ ] 6.4 End-to-end smoke test on deployed build
