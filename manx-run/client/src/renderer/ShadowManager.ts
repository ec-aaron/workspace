/**
 * ShadowManager — Cascaded shadow maps for the directional sun light.
 * Only shadows dynamic objects (the car); static shadows are baked per-tile.
 */
import * as THREE from 'three';
export class ShadowManager {
  private light: THREE.DirectionalLight;

  constructor(_camera: THREE.PerspectiveCamera) {
    this.light = new THREE.DirectionalLight(0xffffff, 1.0);
    this.light.castShadow = true;
    this.light.shadow.mapSize.setScalar(1024);
    this.light.shadow.camera.near = 1;
    this.light.shadow.camera.far = 200;
    this.light.shadow.camera.left = -50;
    this.light.shadow.camera.right = 50;
    this.light.shadow.camera.top = 50;
    this.light.shadow.camera.bottom = -50;
    // TODO: implement 2–3 cascade splits
  }

  get direction(): THREE.DirectionalLight {
    return this.light;
  }

  update(_carPosition: THREE.Vector3): void {
    // TODO: snap shadow camera to follow car, compute cascade splits
  }
}
