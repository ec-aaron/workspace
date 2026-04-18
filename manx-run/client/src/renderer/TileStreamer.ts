/**
 * TileStreamer — Loads procedural tile data and builds Three.js meshes.
 *
 * Phase 1 loads raw heightmap + JSON geometry directly.
 * Phase 2 will switch to 3d-tiles-renderer-js for full 3D Tiles streaming.
 */
import * as THREE from 'three';

export class TileStreamer {
  private _loadedCount = 0;
  /** Expose heightmap data for physics heightfield after load. */
  heightmapData: Uint16Array | null = null;
  heightmapMeta: { width: number; min: number; max: number } | null = null;

  constructor(_tilesetUrl: string) {
    // Future: parse tilesetUrl for 3D Tiles streaming
  }

  async load(scene: THREE.Scene): Promise<void> {
    await this._loadProceduralTile(scene);
  }

  update(_camera: THREE.Camera): void {
    // Future: LOD switching, tile loading/unloading
  }

  get loadedTileCount(): number {
    return this._loadedCount;
  }

  dispose(): void {
    // TODO: cleanup
  }

  // ---- private ----

  private async _loadProceduralTile(scene: THREE.Scene): Promise<void> {
    const baseUrl = '/tiles/douglas/tile_424_6007';

    // Try to load heightmap data
    let heightMeta: { width: number; height: number; min: number; max: number } | null = null;
    let heightData: Uint16Array | null = null;

    try {
      const metaResp = await fetch(`${baseUrl}/heightmap.json`);
      if (metaResp.ok) heightMeta = await metaResp.json();
      const rawResp = await fetch(`${baseUrl}/heightmap.raw`);
      if (rawResp.ok) {
        const buf = await rawResp.arrayBuffer();
        heightData = new Uint16Array(buf);
      }
    } catch {
      console.warn('[TileStreamer] Heightmap not available, using procedural terrain');
    }

    // Terrain
    if (heightMeta && heightData) {
      this.heightmapData = heightData;
      this.heightmapMeta = { width: heightMeta.width, min: heightMeta.min, max: heightMeta.max };
      this._buildTerrain(scene, heightMeta, heightData);
    } else {
      this._addProceduralTerrain(scene);
    }

    // Buildings
    try {
      const resp = await fetch(`${baseUrl}/buildings.json`);
      if (resp.ok) {
        const data = await resp.json();
        this._buildBuildings(scene, data);
      } else {
        this._addProceduralBuildings(scene);
      }
    } catch {
      this._addProceduralBuildings(scene);
    }

    // Roads
    try {
      const resp = await fetch(`${baseUrl}/roads.json`);
      if (resp.ok) {
        const data = await resp.json();
        this._buildRoads(scene, data);
      } else {
        this._addProceduralRoads(scene);
      }
    } catch {
      this._addProceduralRoads(scene);
    }

    // Trees / props
    try {
      const resp = await fetch(`${baseUrl}/props_instances.bin`);
      if (resp.ok) {
        const buf = await resp.arrayBuffer();
        this._buildProps(scene, buf);
      } else {
        this._addProceduralTrees(scene);
      }
    } catch {
      this._addProceduralTrees(scene);
    }

    this._loadedCount = 1;
    console.log('[TileStreamer] Tile loaded');
  }

  private _buildTerrain(
    scene: THREE.Scene,
    meta: { width: number; height: number; min: number; max: number },
    data: Uint16Array,
  ): void {
    const res = meta.width;
    const heightRange = meta.max - meta.min;
    const size = 1000;

    const geo = new THREE.PlaneGeometry(size, size, res - 1, res - 1);
    geo.rotateX(-Math.PI / 2);

    const pos = geo.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const h = (data[i] / 65535) * heightRange + meta.min;
      pos.setY(i, h);
      // Shift to tile coords [0,1000]
      pos.setX(i, pos.getX(i) + size / 2);
      pos.setZ(i, pos.getZ(i) + size / 2);
    }
    geo.computeVertexNormals();

    // Vertex colours based on height for a nicer look
    const colours = new Float32Array(pos.count * 3);
    for (let i = 0; i < pos.count; i++) {
      const h = pos.getY(i);
      const t = Math.max(0, Math.min(1, h / meta.max));
      // Low = dark green, high = lighter green/brown
      colours[i * 3] = 0.18 + t * 0.15;     // R
      colours[i * 3 + 1] = 0.42 + t * 0.05;  // G
      colours[i * 3 + 2] = 0.12 + t * 0.08;  // B
    }
    geo.setAttribute('color', new THREE.BufferAttribute(colours, 3));

    const mat = new THREE.MeshStandardMaterial({
      vertexColors: true,
      roughness: 0.9,
      metalness: 0.0,
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = 'terrain';
    mesh.receiveShadow = true;
    scene.add(mesh);
  }

  private _addProceduralTerrain(scene: THREE.Scene): void {
    const size = 1000;
    const segs = 128;
    const geo = new THREE.PlaneGeometry(size, size, segs, segs);
    geo.rotateX(-Math.PI / 2);

    const pos = geo.attributes.position;
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i) + size / 2;
      const z = pos.getZ(i) + size / 2;
      const y =
        Math.sin(x * 0.008) * 8 +
        Math.cos(z * 0.012) * 6 +
        Math.sin((x + z) * 0.02) * 3;
      pos.setX(i, x);
      pos.setZ(i, z);
      pos.setY(i, y);
    }
    geo.computeVertexNormals();

    // Vertex colours
    const colours = new Float32Array(pos.count * 3);
    for (let i = 0; i < pos.count; i++) {
      const h = pos.getY(i);
      const t = Math.max(0, Math.min(1, (h + 15) / 40));
      colours[i * 3] = 0.18 + t * 0.15;
      colours[i * 3 + 1] = 0.42 + t * 0.05;
      colours[i * 3 + 2] = 0.12 + t * 0.08;
    }
    geo.setAttribute('color', new THREE.BufferAttribute(colours, 3));

    const mat = new THREE.MeshStandardMaterial({
      vertexColors: true,
      roughness: 0.9,
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = 'procedural-terrain';
    mesh.receiveShadow = true;
    scene.add(mesh);
  }

  private _buildBuildings(
    scene: THREE.Scene,
    data: { positions: number[]; normals: number[]; indices: number[]; building_count: number },
  ): void {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(data.positions, 3));
    geo.setAttribute('normal', new THREE.Float32BufferAttribute(data.normals, 3));
    geo.setIndex(data.indices);

    const mat = new THREE.MeshStandardMaterial({
      color: 0xd4c4a8,
      roughness: 0.75,
      metalness: 0.05,
    });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = 'buildings';
    mesh.castShadow = true;
    mesh.receiveShadow = true;
    scene.add(mesh);
    console.log(`[TileStreamer] ${data.building_count} buildings loaded`);
  }

  private _addProceduralBuildings(scene: THREE.Scene): void {
    const mat = new THREE.MeshStandardMaterial({ color: 0xd4c4a8, roughness: 0.75 });
    const rng = this._seededRandom(123);
    for (let i = 0; i < 60; i++) {
      const w = 8 + rng() * 15;
      const h = 6 + rng() * 14;
      const d = 8 + rng() * 15;
      const geo = new THREE.BoxGeometry(w, h, d);
      const mesh = new THREE.Mesh(geo, mat);
      mesh.position.set(50 + rng() * 900, h / 2, 50 + rng() * 900);
      mesh.castShadow = true;
      mesh.receiveShadow = true;
      scene.add(mesh);
    }
  }

  private _buildRoads(
    scene: THREE.Scene,
    data: { positions: number[]; normals: number[]; indices: number[]; road_count: number },
  ): void {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute('position', new THREE.Float32BufferAttribute(data.positions, 3));
    geo.setAttribute('normal', new THREE.Float32BufferAttribute(data.normals, 3));
    geo.setIndex(data.indices);

    const mat = new THREE.MeshStandardMaterial({ color: 0x444444, roughness: 0.85 });
    const mesh = new THREE.Mesh(geo, mat);
    mesh.name = 'roads';
    mesh.receiveShadow = true;
    scene.add(mesh);
    console.log(`[TileStreamer] ${data.road_count} road segments loaded`);
  }

  private _addProceduralRoads(scene: THREE.Scene): void {
    const mat = new THREE.MeshStandardMaterial({ color: 0x444444, roughness: 0.85 });
    // E-W road
    const geo1 = new THREE.PlaneGeometry(1000, 8);
    geo1.rotateX(-Math.PI / 2);
    const road1 = new THREE.Mesh(geo1, mat);
    road1.position.set(500, 0.15, 500);
    road1.receiveShadow = true;
    scene.add(road1);
    // N-S road
    const geo2 = new THREE.PlaneGeometry(8, 1000);
    geo2.rotateX(-Math.PI / 2);
    const road2 = new THREE.Mesh(geo2, mat);
    road2.position.set(500, 0.15, 500);
    road2.receiveShadow = true;
    scene.add(road2);
  }

  private _buildProps(scene: THREE.Scene, buf: ArrayBuffer): void {
    const view = new DataView(buf);
    const count = view.getUint32(0, true);
    const recordSize = view.getUint32(4, true);

    // Tree geometry: trunk + canopy
    const trunkGeo = new THREE.CylinderGeometry(0.3, 0.4, 4, 6);
    trunkGeo.translate(0, 2, 0);
    const canopyGeo = new THREE.ConeGeometry(3, 6, 6);
    canopyGeo.translate(0, 7, 0);

    // Simple tree shape for instancing
    const simpleGeo = new THREE.ConeGeometry(3, 10, 6);
    simpleGeo.translate(0, 5, 0);
    const treeMat = new THREE.MeshStandardMaterial({ color: 0x2d6b1e, roughness: 0.9 });
    const instancedMesh = new THREE.InstancedMesh(simpleGeo, treeMat, count);

    const dummy = new THREE.Object3D();
    for (let i = 0; i < count; i++) {
      const off = 8 + i * recordSize;
      const x = view.getFloat32(off, true);
      const y = view.getFloat32(off + 4, true);
      const z = view.getFloat32(off + 8, true);
      const rotY = view.getFloat32(off + 12, true);
      const scale = view.getFloat32(off + 16, true);

      dummy.position.set(x, y, z);
      dummy.rotation.set(0, rotY, 0);
      dummy.scale.setScalar(scale);
      dummy.updateMatrix();
      instancedMesh.setMatrixAt(i, dummy.matrix);
    }
    instancedMesh.instanceMatrix.needsUpdate = true;
    instancedMesh.name = 'trees';
    instancedMesh.castShadow = true;
    scene.add(instancedMesh);
    console.log(`[TileStreamer] ${count} tree instances loaded`);
  }

  private _addProceduralTrees(scene: THREE.Scene): void {
    const geo = new THREE.ConeGeometry(3, 10, 6);
    geo.translate(0, 5, 0);
    const mat = new THREE.MeshStandardMaterial({ color: 0x2d6b1e, roughness: 0.9 });
    const count = 400;
    const mesh = new THREE.InstancedMesh(geo, mat, count);
    const dummy = new THREE.Object3D();
    const rng = this._seededRandom(42);
    for (let i = 0; i < count; i++) {
      dummy.position.set(50 + rng() * 900, 0, 50 + rng() * 900);
      dummy.rotation.set(0, rng() * Math.PI * 2, 0);
      dummy.scale.setScalar(0.7 + rng() * 0.6);
      dummy.updateMatrix();
      mesh.setMatrixAt(i, dummy.matrix);
    }
    mesh.instanceMatrix.needsUpdate = true;
    mesh.castShadow = true;
    mesh.name = 'procedural-trees';
    scene.add(mesh);
  }

  /** Simple LCG PRNG for deterministic scatter */
  private _seededRandom(seed: number): () => number {
    let s = seed;
    return () => {
      s = (s * 1103515245 + 12345) & 0x7fffffff;
      return s / 0x7fffffff;
    };
  }
}
