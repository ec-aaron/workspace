/**
 * TileManager — Tracks which tiles are loaded, manages memory budget.
 * Placeholder for Phase 1; will integrate with TileStreamer.
 */

export interface TileState {
  id: string;
  loaded: boolean;
  memoryBytes: number;
}

const MAX_RESIDENT_BYTES = 500 * 1024 * 1024; // 500 MB budget

export class TileManager {
  private tiles = new Map<string, TileState>();
  private totalBytes = 0;

  register(id: string, bytes: number): void {
    this.tiles.set(id, { id, loaded: true, memoryBytes: bytes });
    this.totalBytes += bytes;
    this.enforceBudget();
  }

  unload(id: string): void {
    const tile = this.tiles.get(id);
    if (tile) {
      this.totalBytes -= tile.memoryBytes;
      this.tiles.delete(id);
    }
  }

  private enforceBudget(): void {
    // LRU eviction placeholder — full impl in Phase 1
    if (this.totalBytes > MAX_RESIDENT_BYTES) {
      console.warn(
        `[TileManager] Over budget: ${(this.totalBytes / 1e6).toFixed(1)} MB / ${MAX_RESIDENT_BYTES / 1e6} MB`,
      );
    }
  }

  get loadedCount(): number {
    return this.tiles.size;
  }

  get residentBytes(): number {
    return this.totalBytes;
  }
}
