/**
 * CoordSystem — WGS84 ↔ UTM 30N ↔ world-space conversion.
 *
 * UTM Zone 30N (EPSG:32630) is the canonical coordinate system.
 * World-space origin is anchored to a tile-grid intersection so
 * tile coordinates map cleanly to integer-kilometre offsets.
 */

/** Douglas, Isle of Man approximate centre in WGS84 */
const DOUGLAS_LON = -4.4812;
const DOUGLAS_LAT = 54.1520;

/** Approximate UTM 30N coordinates for Douglas centre (computed offline) */
const DOUGLAS_UTM_E = 424300;
const DOUGLAS_UTM_N = 6007500;

/**
 * World origin: UTM easting/northing of the tile-grid anchor.
 * tile_424_6007 covers E 424000..425000, N 6007000..6008000
 */
export const WORLD_ORIGIN_E = 424000;
export const WORLD_ORIGIN_N = 6007000;

export class CoordSystem {
  /**
   * Convert UTM 30N (easting, northing) in metres to Three.js world space.
   * Y-up convention: easting → X, northing → -Z (north = negative Z).
   */
  static utmToWorld(easting: number, northing: number): { x: number; z: number } {
    return {
      x: easting - WORLD_ORIGIN_E,
      z: -(northing - WORLD_ORIGIN_N),
    };
  }

  /** Convert world-space x/z back to UTM 30N metres. */
  static worldToUtm(x: number, z: number): { easting: number; northing: number } {
    return {
      easting: x + WORLD_ORIGIN_E,
      northing: -z + WORLD_ORIGIN_N,
    };
  }

  /**
   * Tile ID from UTM coordinates: tile_{e_km}_{n_km_4digit}
   * n_km uses the last 4 digits of northing-in-km to keep IDs compact.
   * e.g. E=424500, N=6007500 → tile_424_6007
   */
  static tileIdFromUtm(easting: number, northing: number): string {
    const eKm = Math.floor(easting / 1000);
    const nKm = Math.floor(northing / 1000) % 10000;
    return `tile_${eKm}_${nKm}`;
  }

  /**
   * Rough WGS84 → UTM 30N. Use pyproj in the pipeline for precision;
   * this client-side version is for coordinate display only.
   */
  static latLonToUtmApprox(lat: number, lon: number): { easting: number; northing: number } {
    // Simplified UTM formula — sufficient for display, not for tile generation
    const centralMeridian = -3; // Zone 30 central meridian
    const dLon = ((lon - centralMeridian) * Math.PI) / 180;
    const latRad = (lat * Math.PI) / 180;
    const a = 6378137.0;
    const f = 1 / 298.257223563;
    const e2 = 2 * f - f * f;
    const k0 = 0.9996;

    const nu = a / Math.sqrt(1 - e2 * Math.sin(latRad) ** 2);
    const T = Math.tan(latRad) ** 2;
    const C = (e2 / (1 - e2)) * Math.cos(latRad) ** 2;
    const A = dLon * Math.cos(latRad);

    const S =
      111132.92 * lat -
      16216.94 * Math.sin(2 * latRad) +
      536.06 * Math.sin(4 * latRad);
    const easting = k0 * nu * (A + ((1 - T + C) * A ** 3) / 6) + 500000;
    const northing = k0 * (S + nu * Math.tan(latRad) * (A ** 2 / 2));

    return {
      easting: Math.round(easting),
      northing: Math.round(northing + (lat < 0 ? 10000000 : 0)),
    };
  }
}

/** Reference constants for Douglas centre */
export const DOUGLAS = {
  lat: DOUGLAS_LAT,
  lon: DOUGLAS_LON,
  utmE: DOUGLAS_UTM_E,
  utmN: DOUGLAS_UTM_N,
};
