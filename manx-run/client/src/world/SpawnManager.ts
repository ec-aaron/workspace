/**
 * SpawnManager — Reads spawn-point annotations from the corrections layer.
 * Placeholder for Phase 2; will parse corrections/annotations.geojson.
 */

export interface SpawnPoint {
  x: number;
  y: number;
  z: number;
  heading: number; // radians
}

export class SpawnManager {
  private spawns: SpawnPoint[] = [];

  /** Load spawn points from a corrections annotations file. */
  async load(url: string): Promise<void> {
    try {
      const resp = await fetch(url);
      const geojson = await resp.json();
      this.spawns = (geojson.features ?? [])
        .filter((f: any) => f.properties?.type === 'vehicle_spawn')
        .map((f: any) => ({
          x: f.geometry.coordinates[0],
          y: f.geometry.coordinates[1] ?? 0,
          z: f.geometry.coordinates[2] ?? 0,
          heading: (f.properties.heading ?? 0) * Math.PI / 180,
        }));
      console.log(`[SpawnManager] ${this.spawns.length} spawn points loaded`);
    } catch {
      console.warn('[SpawnManager] No spawn annotations found, using default');
      this.spawns = [{ x: 0, y: 50, z: 0, heading: 0 }];
    }
  }

  get defaultSpawn(): SpawnPoint {
    return this.spawns[0] ?? { x: 0, y: 50, z: 0, heading: 0 };
  }
}
