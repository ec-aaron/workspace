/**
 * TerrainShader — Custom ShaderMaterial for GPU-displaced terrain.
 *
 * Vertex shader: samples a heightmap texture to displace Y.
 * Fragment shader: blends four material layers via splatmap weights.
 */
import * as THREE from 'three';

export const TERRAIN_VERT = /* glsl */ `
  uniform sampler2D uHeightmap;
  uniform float uHeightScale;
  uniform float uTileSize;
  uniform vec2 uTileOffset;

  varying vec2 vUv;
  varying float vHeight;

  void main() {
    vUv = uv;
    // Sample heightmap at vertex UV to displace Y
    float h = texture2D(uHeightmap, uv).r;
    vHeight = h;
    vec3 displaced = position;
    displaced.y += h * uHeightScale;
    gl_Position = projectionMatrix * modelViewMatrix * vec4(displaced, 1.0);
  }
`;

export const TERRAIN_FRAG = /* glsl */ `
  uniform sampler2D uSplatmap;
  uniform sampler2D uTerrain0; // grass
  uniform sampler2D uTerrain1; // asphalt
  uniform sampler2D uTerrain2; // stone
  uniform sampler2D uTerrain3; // concrete
  uniform vec3 uSunDir;

  varying vec2 vUv;
  varying float vHeight;

  void main() {
    vec4 splat = texture2D(uSplatmap, vUv);
    vec4 c0 = texture2D(uTerrain0, vUv * 40.0);
    vec4 c1 = texture2D(uTerrain1, vUv * 40.0);
    vec4 c2 = texture2D(uTerrain2, vUv * 40.0);
    vec4 c3 = texture2D(uTerrain3, vUv * 40.0);

    vec3 col = c0.rgb * splat.r
             + c1.rgb * splat.g
             + c2.rgb * splat.b
             + c3.rgb * splat.a;

    // Simple directional lighting
    float ndotl = max(dot(vec3(0.0, 1.0, 0.0), normalize(uSunDir)), 0.0);
    col *= 0.4 + 0.6 * ndotl;

    gl_FragColor = vec4(col, 1.0);
  }
`;

export function createTerrainMaterial(
  heightmap: THREE.Texture,
  splatmap: THREE.Texture,
  terrain0: THREE.Texture,
  terrain1: THREE.Texture,
  terrain2: THREE.Texture,
  terrain3: THREE.Texture,
  sunDir: THREE.Vector3,
): THREE.ShaderMaterial {
  return new THREE.ShaderMaterial({
    vertexShader: TERRAIN_VERT,
    fragmentShader: TERRAIN_FRAG,
    uniforms: {
      uHeightmap: { value: heightmap },
      uHeightScale: { value: 500.0 }, // metres of max elevation
      uTileSize: { value: 1000.0 },
      uTileOffset: { value: new THREE.Vector2(0, 0) },
      uSplatmap: { value: splatmap },
      uTerrain0: { value: terrain0 },
      uTerrain1: { value: terrain1 },
      uTerrain2: { value: terrain2 },
      uTerrain3: { value: terrain3 },
      uSunDir: { value: sunDir },
    },
    side: THREE.FrontSide,
  });
}
