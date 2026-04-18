/**
 * PhysicsBridge — SharedArrayBuffer-based bridge to Rapier physics worker.
 * Placeholder for Phase 2.
 */

export interface PhysicsState {
  carPosition: Float32Array;
  carRotation: Float32Array;
  carVelocity: Float32Array;
}

export class PhysicsBridge {
  private worker: Worker | null = null;

  async init(): Promise<void> {
    // Will create Worker and set up SharedArrayBuffer in Phase 2
    console.log('[PhysicsBridge] Will init Rapier worker in Phase 2');
  }

  sendInput(input: {
    forward: boolean;
    backward: boolean;
    left: boolean;
    right: boolean;
    handbrake: boolean;
  }): void {
    void input; // placeholder
  }

  readState(): PhysicsState | null {
    // Placeholder — returns null until worker is live
    return null;
  }

  dispose(): void {
    this.worker?.terminate();
  }
}
