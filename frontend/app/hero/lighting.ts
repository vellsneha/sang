/** How the store is lit: soft cast shadows, warm lamps and daylight from the door. Shadows are worked out once. */
import * as THREE from "three";
import { canvasTexture } from "./textures";
import { DOOR } from "./entrance";

/** Call once, after everything that should cast or catch a shadow has been added. */
export function addLighting(renderer: THREE.WebGLRenderer, scene: THREE.Scene, lamps: [x: number, z: number][]) {
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.shadowMap.autoUpdate = false; // the store is still, so shadows are worked out once
  renderer.shadowMap.needsUpdate = true;

  // Less light from everywhere, so that the lamps and shadows can shape things.
  scene.add(new THREE.HemisphereLight("#ffe9c9", "#4a3a2c", 1.15));

  // One high light from each side of the aisle, each reaching into the shelves opposite.
  for (const [side, color, strength] of [[1, "#ffcf8f", 1.55], [-1, "#9fc4d8", 0.55]] as const) {
    const light = new THREE.DirectionalLight(color, strength);
    light.position.set(side * 3.2, 9, 1);
    light.target.position.set(0, 0, -8);
    light.castShadow = side === 1; // one set of shadows: each one costs on every pixel
    light.shadow.mapSize.set(2048, 2048);
    Object.assign(light.shadow.camera, { left: -11, right: 11, top: 11, bottom: -11, near: 1, far: 30 });
    light.shadow.bias = -0.0004;
    light.shadow.normalBias = 0.02;
    light.shadow.radius = 5;
    scene.add(light, light.target);
  }

  // Warm light that fades with distance, giving the aisle depth.
  const point = (color: string, strength: number, reach: number, x: number, y: number, z: number) => {
    const light = new THREE.PointLight(color, strength, reach, 1.6);
    light.position.set(x, y, z);
    scene.add(light);
  };
  for (const z of [-3.2, -8.5]) point("#ffb257", 6.5, 6.5, 0, 2.9, z);
  point("#ffd9a0", 4.5, 7, 0, 1.6, DOOR + 1.8); // daylight coming through the door

  scene.traverse(o => {
    const mesh = o as THREE.Mesh;
    const material = mesh.material as THREE.Material | undefined;
    if (!mesh.isMesh || !(material instanceof THREE.MeshLambertMaterial || material instanceof THREE.MeshPhongMaterial)) return;
    mesh.receiveShadow = true;
    mesh.castShadow = !mesh.userData.wall; // the outer walls would shut the side light out
  });

  const add = (g: THREE.BufferGeometry, m: THREE.Material, x: number, y: number, z: number) => {
    const mesh = new THREE.Mesh(g, m);
    mesh.position.set(x, y, z);
    scene.add(mesh);
    return mesh;
  };

  // the floor is drawn by its own shader, so its shadows go on a clear sheet just above it
  const shadows = add(new THREE.PlaneGeometry(19, 2 - DOOR),
    new THREE.ShadowMaterial({ color: "#160b02", opacity: 0.45, depthWrite: false }), 0, 0.0015, (2 + DOOR) / 2);
  shadows.rotation.x = -Math.PI / 2;
  shadows.receiveShadow = true;

  // ---------- light you can see ----------
  const glowing = (map: THREE.Texture, opacity: number) => new THREE.MeshBasicMaterial({
    map, opacity, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide, fog: false,
  });
  const pool = canvasTexture(128, 128, c => {
    const g = c.createRadialGradient(64, 64, 0, 64, 64, 64);
    g.addColorStop(0, "rgba(255,200,120,1)");
    g.addColorStop(1, "rgba(255,200,120,0)");
    c.fillStyle = g;
    c.fillRect(0, 0, 128, 128);
  });
  for (const z of [-3.2, -6, -8.8, -11.6]) for (const x of [-0.8, 0.8])
    add(new THREE.PlaneGeometry(2, 2.6), glowing(pool, 0.2), x, 0.012, z).rotation.x = -Math.PI / 2;

  // a soft cone of light under every hanging lamp
  const fall = canvasTexture(4, 128, c => {
    const g = c.createLinearGradient(0, 0, 0, 128);
    g.addColorStop(0, "rgba(255,214,140,1)");
    g.addColorStop(1, "rgba(255,214,140,0)");
    c.fillStyle = g;
    c.fillRect(0, 0, 4, 128);
  });
  const cone = new THREE.CylinderGeometry(0.24, 0.95, 1.8, 32, 1, true);
  const soft = glowing(fall, 0.42);
  soft.side = THREE.FrontSide;
  // thinner where the surface turns away from the eye, so there is no hard outline
  soft.onBeforeCompile = shader => {
    shader.vertexShader = shader.vertexShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vFacing, vToEye;")
      .replace("#include <project_vertex>", "#include <project_vertex>\nvFacing = normalize(normalMatrix * normal); vToEye = -mvPosition.xyz;");
    shader.fragmentShader = shader.fragmentShader
      .replace("#include <common>", "#include <common>\nvarying vec3 vFacing, vToEye;")
      .replace("#include <opaque_fragment>", "diffuseColor.a *= pow(abs(dot(normalize(vFacing), normalize(vToEye))), 1.8);\n#include <opaque_fragment>");
  };
  for (const [x, z] of lamps) add(cone, soft, x, 2.55, z);

  // a shaft of daylight slanting in over the door
  for (const [x, width, tilt] of [[-0.55, 0.7, 0.08], [0.5, 1.0, -0.05]] as const) {
    const shaft = add(new THREE.PlaneGeometry(width, 3.6), glowing(fall, 0.09), x, 1.55, DOOR + 1.4);
    shaft.rotation.set(-0.65, 0, tilt);
  }
}
