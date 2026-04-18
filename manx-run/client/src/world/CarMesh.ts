/**
 * CarMesh — Low-poly car mesh for the player vehicle.
 *
 * Built from BoxGeometry primitives with colour-coded parts:
 * red body, dark cabin, glass windshield, headlights/tail-lights.
 * An arrow marker helps locate the car from orbit view.
 */
import * as THREE from 'three';

export class CarMesh {
  readonly group: THREE.Group;
  private wheelMeshes: THREE.Mesh[] = [];
  private readonly wheelRadius = 0.35;
  private arrow: THREE.Mesh;

  constructor() {
    this.group = new THREE.Group();

    // --- Chassis body ---
    const bodyGeo = new THREE.BoxGeometry(2.0, 0.7, 4.4);
    const bodyMat = new THREE.MeshStandardMaterial({ color: 0xcc2222, metalness: 0.6, roughness: 0.4 });
    const body = new THREE.Mesh(bodyGeo, bodyMat);
    body.position.y = 0.35 + 0.35;
    body.castShadow = true;
    body.receiveShadow = true;
    this.group.add(body);

    // --- Cabin (roof) ---
    const cabinGeo = new THREE.BoxGeometry(1.8, 0.6, 2.0);
    const cabinMat = new THREE.MeshStandardMaterial({ color: 0x222233, metalness: 0.3, roughness: 0.2 });
    const cabin = new THREE.Mesh(cabinGeo, cabinMat);
    cabin.position.set(0, 1.05, -0.3);
    cabin.castShadow = true;
    this.group.add(cabin);

    // --- Windshield ---
    const glassMat = new THREE.MeshStandardMaterial({
      color: 0x88ccff,
      metalness: 0.9,
      roughness: 0.1,
      transparent: true,
      opacity: 0.5,
    });
    const windshieldGeo = new THREE.PlaneGeometry(1.7, 0.55);
    const windshield = new THREE.Mesh(windshieldGeo, glassMat);
    windshield.position.set(0, 1.0, 0.7);
    windshield.rotation.x = -0.15;
    this.group.add(windshield);

    // --- Headlights ---
    const lightGeo = new THREE.CircleGeometry(0.12, 8);
    const lightMat = new THREE.MeshBasicMaterial({ color: 0xffffcc });
    for (const xOff of [-0.65, 0.65]) {
      const light = new THREE.Mesh(lightGeo, lightMat);
      light.position.set(xOff, 0.55, 2.21);
      this.group.add(light);
    }

    // --- Tail lights ---
    const tailMat = new THREE.MeshBasicMaterial({ color: 0xff0000 });
    for (const xOff of [-0.65, 0.65]) {
      const light = new THREE.Mesh(lightGeo, tailMat);
      light.position.set(xOff, 0.55, -2.21);
      light.rotation.y = Math.PI;
      this.group.add(light);
    }

    // --- Arrow marker (small direction indicator above car) ---
    const arrowGeo = new THREE.ConeGeometry(0.5, 2, 4);
    arrowGeo.rotateX(Math.PI / 2);
    const arrowMat = new THREE.MeshBasicMaterial({ color: 0xff4444 });
    this.arrow = new THREE.Mesh(arrowGeo, arrowMat);
    this.arrow.position.set(0, 3, 2);
    this.group.add(this.arrow);

    // --- Wheels ---
    const wheelGeo = new THREE.CylinderGeometry(this.wheelRadius, this.wheelRadius, 0.25, 12);
    wheelGeo.rotateZ(Math.PI / 2);
    const wheelMat = new THREE.MeshStandardMaterial({ color: 0x222222 });

    const wheelPositions: [number, number, number][] = [
      [-0.85, 0.35, 1.5],  // FL
      [0.85, 0.35, 1.5],   // FR
      [-0.85, 0.35, -1.4], // RL
      [0.85, 0.35, -1.4],  // RR
    ];

    for (const [x, y, z] of wheelPositions) {
      const wheel = new THREE.Mesh(wheelGeo, wheelMat);
      wheel.position.set(x, y, z);
      wheel.castShadow = true;
      this.group.add(wheel);
      this.wheelMeshes.push(wheel);
    }
  }

  /** Update wheel visuals from physics state. */
  updateWheels(_wheelPositions: THREE.Vector3[], wheelRotations: number[]): void {
    for (let i = 0; i < this.wheelMeshes.length; i++) {
      if (i < wheelRotations.length) {
        this.wheelMeshes[i].rotation.x = wheelRotations[i];
      }
    }
  }

  /** Show or hide the orbit-view arrow marker. */
  setArrowVisible(visible: boolean): void {
    this.arrow.visible = visible;
  }
}
