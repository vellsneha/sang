/**
 * A calm, simplified grocery aisle, in metres. The camera stands at x=0, level, looking down -z,
 * so the shelf lines meet at one point near the middle of the screen.
 */
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { Reflector } from "three/addons/objects/Reflector.js";
import { banner, canvasTexture } from "./textures";

const EYE = 1.75;
const AISLE = 1.45;          // half the width of the floor between shelves
const NEAR = 0.8, FAR = 22;  // how deep the shelving runs
const SHELVES = [0.14, 0.64, 1.14, 1.64];
const MIST = "#ece8e1";

/** Muted pack colours: sage, clay, sand, dusty blue, oat, rose. */
const TONES = ["#9caf94", "#c4917a", "#d9c29a", "#93a9b8", "#e6ddcb", "#c9a5a0"];

/** Repeatable randomness, so the store looks the same on every visit. */
let seed = 7;
const random = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
const between = (a: number, b: number) => a + random() * (b - a);
const choose = <T,>(list: T[]) => list[Math.floor(random() * list.length)];

export function createAisle(host: HTMLElement) {
  seed = 7;
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(Math.min(devicePixelRatio, 2));
  renderer.domElement.style.display = "block";
  host.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(MIST);
  scene.fog = new THREE.Fog(MIST, 7, 34); // the far end fades softly
  const camera = new THREE.PerspectiveCamera(60, 1, 0.1, 80);

  scene.add(new THREE.HemisphereLight("#ffffff", "#c4bbae", 2.4));
  const key = new THREE.DirectionalLight("#fff6ea", 0.9);
  key.position.set(1, 4, 3);
  scene.add(key);

  const lambert = (p: THREE.MeshLambertMaterialParameters) => new THREE.MeshLambertMaterial(p);
  const flat = (p: THREE.MeshBasicMaterialParameters) => new THREE.MeshBasicMaterial(p);

  function add(geometry: THREE.BufferGeometry, material: THREE.Material, x: number, y: number, z: number) {
    const mesh = new THREE.Mesh(geometry, material);
    mesh.position.set(x, y, z);
    scene.add(mesh);
    return mesh;
  }
  const box = (w: number, h: number, d: number, m: THREE.Material, x: number, y: number, z: number) =>
    add(new THREE.BoxGeometry(w, h, d), m, x, y, z);

  // ---------- products: three plain shapes, each with a pale label band ----------
  type Shape = { body: THREE.BufferGeometry; band: THREE.BufferGeometry; w: number; h: number; d: number };
  const turned = (points: [number, number][]) => new THREE.LatheGeometry(points.map(([r, y]) => new THREE.Vector2(r, y)), 20);
  const sleeve = (from: number, to: number) =>
    new THREE.CylinderGeometry(0.505, 0.505, to - from, 20, 1, true).translate(0, (from + to) / 2, 0);
  const bottle: Shape = {
    body: turned([[0, 0], [.44, 0], [.5, .04], [.5, .62], [.4, .74], [.18, .82], [.18, 1], [0, 1]]),
    band: sleeve(.22, .48), w: .15, h: .39, d: .15,
  };
  const jar: Shape = {
    body: turned([[0, 0], [.45, 0], [.5, .06], [.5, .78], [.38, .86], [.4, 1], [0, 1]]),
    band: sleeve(.26, .58), w: .19, h: .25, d: .19,
  };
  const pack: Shape = {
    body: new RoundedBoxGeometry(1, 1, 1, 3, 0.09).translate(0, 0.5, 0),
    band: new THREE.BoxGeometry(1.012, 0.3, 0.8).translate(0, 0.52, 0), w: .22, h: .33, d: .2,
  };

  const places = new Map<Shape, { matrix: THREE.Matrix4; color: string }[]>([[bottle, []], [jar, []], [pack, []]]);
  const dummy = new THREE.Object3D();

  /** Fill one shelf in blocks of the same item, with a little air between blocks. */
  function stock(side: number, y: number, edge: number) {
    let z = -NEAR;
    while (z > -FAR) {
      const shape = choose([bottle, jar, pack, pack]);
      const color = choose(TONES);
      const count = 3 + Math.floor(random() * 4);
      const tall = between(0.92, 1.06);
      for (let i = 0; i < count && z > -FAR; i++, z -= shape.d + 0.025) {
        dummy.position.set(side * (edge + shape.w / 2 + 0.03), y, z - shape.d / 2);
        dummy.scale.set(shape.w, shape.h * tall, shape.d);
        dummy.updateMatrix();
        places.get(shape)!.push({ matrix: dummy.matrix.clone(), color });
      }
      z -= 0.1;
    }
  }

  // ---------- shelving: pale wood boards on a light back ----------
  const wood = lambert({ color: "#d8c6a8" });
  const back = lambert({ color: "#d9d3c8" });
  const length = FAR - NEAR, middle = -(NEAR + FAR) / 2;
  for (const side of [-1, 1]) {
    box(0.05, 2.15, length, back, side * (AISLE + 0.45), 1.075, middle);
    box(0.4, 0.12, length, lambert({ color: "#b9b1a4" }), side * (AISLE + 0.23), 0.06, middle);
    for (const y of SHELVES) {
      box(0.44, 0.04, length, wood, side * (AISLE + 0.22), y - 0.02, middle);
      stock(side, y, AISLE);
    }
    box(0.5, 0.06, length, wood, side * (AISLE + 0.22), 2.15, middle);
    for (let z = -NEAR; z >= -FAR; z -= 2.65) box(0.46, 2.15, 0.045, wood, side * (AISLE + 0.22), 1.075, z);
  }

  const white = new THREE.Color("#f3efe7");
  for (const [shape, list] of places) {
    const body = new THREE.InstancedMesh(shape.body, lambert({}), list.length);
    const band = new THREE.InstancedMesh(shape.band, lambert({ color: white }), list.length);
    list.forEach(({ matrix, color }, i) => {
      body.setMatrixAt(i, matrix);
      body.setColorAt(i, new THREE.Color(color));
      band.setMatrixAt(i, matrix);
    });
    body.frustumCulled = band.frustumCulled = false;
    scene.add(body, band);
  }

  // ---------- floor: pale, with a faint soft reflection ----------
  const floor = new Reflector(new THREE.PlaneGeometry(14, 44), {
    textureWidth: 1024, textureHeight: 1024,
    shader: {
      name: "SoftFloor",
      uniforms: {
        color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null },
        base: { value: new THREE.Color("#c9c4bb") }, mist: { value: new THREE.Color(MIST) },
      },
      vertexShader: `
        uniform mat4 textureMatrix; varying vec4 vUv; varying vec3 vAt;
        void main() {
          vUv = textureMatrix * vec4(position, 1.0);
          vAt = (modelMatrix * vec4(position, 1.0)).xyz;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }`,
      fragmentShader: `
        uniform sampler2D tDiffuse; uniform vec3 base, mist; varying vec4 vUv; varying vec3 vAt;
        void main() {
          vec3 mirror = vec3(0.0);
          vec2 uv = vUv.xy / vUv.w;
          for (int x = -3; x <= 3; x++) for (int y = -5; y <= 5; y++)
            mirror += texture2D(tDiffuse, uv + vec2(float(x) * 0.004, float(y) * 0.006)).rgb;
          mirror /= 77.0;
          vec3 ground = base * (1.0 - 0.16 * smoothstep(0.85, 1.5, abs(vAt.x)));
          gl_FragColor = vec4(mix(mix(ground, mirror, 0.18), mist, smoothstep(7.0, 34.0, -vAt.z)), 1.0);
          #include <colorspace_fragment>
        }`,
    },
  });
  floor.rotation.x = -Math.PI / 2;
  floor.position.z = -20;
  scene.add(floor);

  // ---------- a plain ceiling, three soft light strips and a far wall ----------
  const plane = (w: number, h: number) => new THREE.PlaneGeometry(w, h);
  add(plane(14, 44), lambert({ color: "#eeeae2", emissive: "#77736b" }), 0, 4.6, -20).rotation.x = Math.PI / 2;
  const beam = lambert({ color: "#e2dcd0", emissive: "#55514a" });
  for (let z = -4; z > -32; z -= 4) box(14, 0.16, 0.12, beam, 0, 4.52, z);
  const lamp = flat({ color: "#ffffff", fog: false, transparent: true, opacity: 0.95 });
  for (const x of [-2.6, 0, 2.6]) box(0.09, 0.04, 26, lamp, x, 4.3, -15);
  add(plane(14, 5), lambert({ color: "#d3cdc1" }), 0, 2.3, -31);
  for (const side of [-1, 1]) add(plane(44, 5), back, side * 7, 2.3, -20).rotation.y = -side * Math.PI / 2;

  // ---------- two hanging banners ----------
  const cord = lambert({ color: "#8d867a" });
  const hang = (ground: string, line: string, x: number, y: number, z: number) => {
    add(plane(0.72, 1.2), flat({ map: banner(ground, line) }), x, y, z);
    box(0.78, 0.025, 0.025, cord, x, y + 0.6, z);
    for (const dx of [-0.3, 0.3]) box(0.006, 4.6 - y - 0.6, 0.006, cord, x + dx, (4.6 + y + 0.6) / 2, z);
  };
  hang("#7f9479", "Orders by chat", -1.35, 3.0, -6.5);
  hang("#b07f6b", "In your language", 1.35, 3.0, -6.5);

  // A soft shadow where each shelf unit meets the floor.
  const contact = flat({
    transparent: true, depthWrite: false,
    map: canvasTexture(64, 4, c => {
      const g = c.createLinearGradient(0, 0, 64, 0);
      g.addColorStop(0, "rgba(60,50,40,0)");
      g.addColorStop(0.5, "rgba(60,50,40,.3)");
      g.addColorStop(1, "rgba(60,50,40,0)");
      c.fillStyle = g;
      c.fillRect(0, 0, 64, 4);
    }),
  });
  for (const side of [-1, 1]) add(plane(0.34, length), contact, side * AISLE, 0.003, middle).rotation.x = -Math.PI / 2;

  // ---------- camera and drawing ----------
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const aim = new THREE.Vector2(), now = new THREE.Vector2();
  let frame = 0;
  function draw() {
    frame = 0;
    now.lerp(aim, 0.06);
    camera.position.set(now.x * 0.25, EYE - now.y * 0.12, 0);
    renderer.render(scene, camera);
    if (now.distanceTo(aim) > 0.001) redraw(); // draw only while something moves
  }
  function redraw() { frame ||= requestAnimationFrame(draw); }

  function resize() {
    const w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h);
    camera.aspect = w / h;
    // 80° across on wide screens; on tall screens keep the height and crop the sides.
    camera.fov = 2 * THREE.MathUtils.radToDeg(Math.atan(0.839 / Math.max(camera.aspect, 1.1)));
    camera.setViewOffset(w, h, 0, h * 0.03, w, h);
    redraw();
  }
  function move(e: PointerEvent) {
    if (still.matches) return;
    const r = host.getBoundingClientRect();
    aim.set((e.clientX - r.left) / r.width * 2 - 1, (e.clientY - r.top) / r.height * 2 - 1).clampScalar(-1, 1);
    redraw();
  }
  const observer = new ResizeObserver(resize);
  observer.observe(host);
  host.addEventListener("pointermove", move);
  resize();

  return () => {
    observer.disconnect();
    host.removeEventListener("pointermove", move);
    cancelAnimationFrame(frame);
    scene.traverse(o => {
      const mesh = o as THREE.Mesh;
      mesh.geometry?.dispose();
      for (const m of [mesh.material ?? []].flat()) {
        (m as THREE.MeshBasicMaterial).map?.dispose();
        m.dispose();
      }
    });
    floor.dispose();
    renderer.dispose();
    renderer.domElement.remove();
  };
}
