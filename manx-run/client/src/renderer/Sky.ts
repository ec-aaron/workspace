/**
 * Sky — Preetham/Hosek-Wilkie analytical sky shader.
 * Placeholder for Phase 3; will integrate Three.js sky implementation.
 */
import * as THREE from 'three';

export class Sky {
  private sunDirection = new THREE.Vector3(0, 1, 0);

  constructor(_scene: THREE.Scene) {
    // Phase 3: add Hosek-Wilkie sky dome or Three.js Sky addon
  }

  getSunDirection(): THREE.Vector3 {
    return this.sunDirection.clone();
  }

  update(_timeOfDay: number): void {
    // Placeholder: update sun position based on time
  }
}
