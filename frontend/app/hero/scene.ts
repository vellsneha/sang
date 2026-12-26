/**
 * A grocery aisle in metres. The camera stands at x=0, 1.85 m up, looking level down -z,
 * so shelf lines meet at one point just above the middle of the screen.
 */
import * as THREE from "three";
import { Reflector } from "three/addons/objects/Reflector.js";
import { banner, canvasTexture, type Design, front, priceRail, text, wrap } from "./textures";

const EYE = 1.85;
const AISLE = 1.29;          // half the width of the floor between shelves
const NEAR = 0.6, FAR = 24;  // how deep the shelving runs
const SHELVES = [0.14, 0.55, 0.96, 1.37, 1.79];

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
  scene.background = new THREE.Color("#b08a52");
  scene.fog = new THREE.Fog("#d8b77c", 18, 60);
  const camera = new THREE.PerspectiveCamera(60, 1, 0.1, 80);

  scene.add(new THREE.HemisphereLight("#fff8ea", "#b3a183", 2.9));
  const key = new THREE.DirectionalLight("#fff3dc", 1.15);
  key.position.set(0.5, 4, 3);
  scene.add(key);

  const lambert = (p: THREE.MeshLambertMaterialParameters) => new THREE.MeshLambertMaterial(p);
  const flat = (p: THREE.MeshBasicMaterialParameters) => new THREE.MeshBasicMaterial(p);

  function box(w: number, h: number, d: number, material: THREE.Material | THREE.Material[], x: number, y: number, z: number) {
    const mesh = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), material);
    mesh.position.set(x, y, z);
    scene.add(mesh);
    return mesh;
  }
  function panel(w: number, h: number, material: THREE.Material, x: number, y: number, z: number, turn = 0) {
    const mesh = new THREE.Mesh(new THREE.PlaneGeometry(w, h), material);
    mesh.position.set(x, y, z);
    mesh.rotation.y = turn;
    scene.add(mesh);
    return mesh;
  }

  // ---------- products: one instanced mesh per shape and design ----------
  type Kind = {
    geometry: THREE.BufferGeometry; materials: THREE.Material | THREE.Material[];
    w: number; h: number; d: number; places: THREE.Matrix4[]; shades: number[];
  };
  const kind = (geometry: THREE.BufferGeometry, materials: THREE.Material | THREE.Material[], w: number, h: number, d: number): Kind =>
    ({ geometry, materials, w, h, d, places: [], shades: [] });

  /** A turned shape standing on y=0, 1 wide and 1 tall, with texture height following real height. */
  function turned(profile: [radius: number, y: number][], sides = 10) {
    const g = new THREE.LatheGeometry(profile.map(([r, y]) => new THREE.Vector2(r, y)), sides);
    const pos = g.getAttribute("position"), uv = g.getAttribute("uv");
    for (let i = 0; i < uv.count; i++) uv.setY(i, pos.getY(i));
    return g;
  }
  const bottle = turned([[0, 0], [.46, 0], [.5, .05], [.5, .6], [.42, .7], [.17, .8], [.16, .91], [.19, .92], [.19, 1], [0, 1]]);
  const jug = turned([[0, 0], [.47, 0], [.5, .08], [.46, .3], [.5, .5], [.48, .72], [.3, .86], [.18, .9], [.2, 1], [0, 1]]);
  const jar = turned([[0, 0], [.48, 0], [.5, .06], [.5, .8], [.4, .87], [.42, .9], [.42, 1], [0, 1]]);
  const tin = turned([[0, 0], [.47, 0], [.5, .05], [.5, .95], [.47, 1], [0, 1]]);
  const cube = new THREE.BoxGeometry(1, 1, 1).translate(0, 0.5, 0);
  const sack = new THREE.BoxGeometry(1, 1, 1, 4, 4, 1).translate(0, 0.5, 0);
  {
    const p = sack.getAttribute("position");
    for (let i = 0; i < p.count; i++) { // pinch the top, bulge the middle
      const y = p.getY(i);
      p.setZ(i, p.getZ(i) * (y > 0.8 ? 0.45 : 1.05));
      p.setX(i, p.getX(i) * (y > 0.8 ? 0.86 : 1));
    }
    sack.computeVertexNormals();
  }

  const turnedKinds = (geometry: THREE.BufferGeometry, w: number, h: number, from: number, to: number, cap: string, designs: Design[]) =>
    designs.map(d => kind(geometry, lambert({ map: wrap(d, from, to, cap) }), w, h, w));
  const boxKinds = (geometry: THREE.BufferGeometry, w: number, h: number, d: number, designs: Design[]) =>
    designs.map(design => {
      const face = lambert({ map: front(design) }), side = lambert({ color: design[0] });
      // +x, -x, +y, -y, +z, -z. Packs face the aisle on x and the camera on z.
      return kind(geometry, [face, face, side, side, face, face], w, h, d);
    });

  const darkBottles = turnedKinds(bottle, .085, .33, .12, .52, "#141414", [
    ["#1d2b16", "#e8d3a2", "#4a2c12", "OLIVE"], ["#24190f", "#c78a4a", "#2b160a", "SESAME"],
    ["#16261b", "#2f6db5", "#ffffff", "VINEGAR"], ["#2a1a10", "#8c1f1a", "#ffe9b0", "SOY"],
  ]);
  const oils = turnedKinds(bottle, .1, .31, .18, .55, "#1f5fb0", [
    ["#e7b92f", "#3d8b3a", "#ffffff", "SUNFLOWER"], ["#dfa927", "#6f2c78", "#ffffff", "GROUNDNUT"],
    ["#ecc74a", "#fdf8e6", "#1d6b3c", "RICE BRAN"], ["#d99b1f", "#c4261d", "#ffe27a", "MUSTARD"],
  ]);
  const jugs = turnedKinds(jug, .18, .34, .16, .52, "#1d7a46", [
    ["#f1d56a", "#ffffff", "#c4261d", "SUNDROP"], ["#ecca55", "#2458a6", "#ffffff", "FRYWELL"],
    ["#f4de86", "#2f8f4e", "#fff7c2", "LIGHT OIL"],
  ]);
  const jars = turnedKinds(jar, .11, .17, .15, .7, "#b3261e", [
    ["#8d2f16", "#ffe08a", "#8c1f12", "PICKLE"], ["#c98a1e", "#ffffff", "#1d6b3c", "HONEY"],
    ["#a3201a", "#fdf3d8", "#a3201a", "SAUCE"], ["#4b2a17", "#d7352b", "#ffffff", "COFFEE"],
  ]);
  const tins = turnedKinds(tin, .1, .14, .08, .92, "#c9ccd1", [
    ["#c4261d", "#c4261d", "#fff1c9", "TOMATO"], ["#1e4fa3", "#f4f6fb", "#1e4fa3", "MILK"],
    ["#17784a", "#f3c12f", "#14532f", "PEAS"], ["#6b1f5c", "#f7e9f4", "#6b1f5c", "JAMUN"],
  ]);
  const sprays = turnedKinds(tin, .085, .3, .1, .8, "#d7352b", [
    ["#f2b51d", "#1e4fa3", "#ffffff", "GHEE"], ["#d7352b", "#ffd21f", "#a3140c", "MASALA"],
  ]);
  const cartons = boxKinds(cube, .17, .26, .09, [
    ["#f2b51d", "#c4261d", "#fff4c2", "CORN"], ["#1e4fa3", "#ffffff", "#1e4fa3", "OATS"],
    ["#d7352b", "#fff6df", "#b3261e", "NOODLES"], ["#7b2d8e", "#ffd86b", "#4a1558", "PASTA"],
    ["#1d8a55", "#f4fbe9", "#14683f", "TEA"], ["#e8741e", "#fff0d4", "#a84a07", "RUSK"],
    ["#2aa3c9", "#ffffff", "#0d6482", "SALT"], ["#f4efe2", "#2f6b3a", "#ffffff", "RAGI"],
  ]);
  const sacks = boxKinds(sack, .24, .33, .13, [
    ["#f7f3e8", "#1e4fa3", "#ffffff", "ATTA"], ["#f4eee0", "#c4261d", "#ffffff", "MAIDA"],
    ["#b77a3c", "#fbeac4", "#6b3a12", "FLOUR"], ["#c93a2b", "#fff3d6", "#8d1c10", "RICE"],
    ["#e9a23b", "#ffffff", "#9a4d05", "POHA"], ["#2f7d46", "#f7f1d0", "#1c5530", "TOOR DAL"],
  ]);
  const snacks = boxKinds(sack, .17, .2, .08, [
    ["#5a2a14", "#f4c430", "#3b1a0b", "COCOA"], ["#b3141c", "#ffffff", "#b3141c", "CHIPS"],
    ["#d9a514", "#4a2a7a", "#ffffff", "MIXTURE"], ["#14213d", "#ff8a2a", "#14213d", "DATES"],
    ["#2b7a3d", "#ffe14d", "#1a4f27", "SEV"],
  ]);

  const dummy = new THREE.Object3D();
  function place(k: Kind, x: number, y: number, z: number, scale = 1, turn = 0) {
    dummy.position.set(x, y, z);
    dummy.scale.set(k.w * scale, k.h * scale, k.d * scale);
    dummy.rotation.set(0, turn, 0);
    dummy.updateMatrix();
    k.places.push(dummy.matrix.clone());
    k.shades.push(between(0.86, 1));
  }

  /** Fill a stretch of one shelf with rows of the same item, like a real shelf. */
  function stock(side: number, y: number, room: number, families: Kind[][], edge: number) {
    let z = -NEAR;
    while (z > -FAR) {
      const item = choose(choose(families));
      const scale = Math.min(between(0.88, 1.05), room / item.h);
      const step = item.d * scale * 1.06;
      const facings = 2 + Math.floor(random() * 5);
      // Only the rows nearest the camera need a second item behind the first.
      const rows = z > -9 ? 2 : 1;
      for (let i = 0; i < facings && z > -FAR; i++, z -= step) {
        for (let r = 0; r < rows; r++) {
          const x = side * (edge + item.w * scale / 2 + 0.015 + r * (item.w + 0.02));
          place(item, x, y, z - step / 2, scale, between(-0.12, 0.12) + Math.PI / 2 * (item.geometry === cube || item.geometry === sack ? 0 : side));
        }
      }
      z -= 0.03;
    }
  }

  // ---------- shelving ----------
  const rail = priceRail();
  const back = lambert({ color: "#776a58" });
  const steel = lambert({ color: "#e9e5da" });
  const shade = flat({
    transparent: true, depthWrite: false,
    map: canvasTexture(4, 64, (c, w, h) => {
      const g = c.createLinearGradient(0, 0, 0, h);
      g.addColorStop(0, "rgba(20,10,0,.55)");
      g.addColorStop(1, "rgba(20,10,0,0)");
      c.fillStyle = g;
      c.fillRect(0, 0, w, h);
    }),
  });
  const length = FAR - NEAR, middle = -(NEAR + FAR) / 2;
  const railMap = rail.clone();
  railMap.repeat.x = length / 1.6;
  const railFace = flat({ map: railMap, color: "#f4efe4" });

  const plan = {
    [-1]: [[cartons, jugs], [jugs, darkBottles], [oils, oils, jars], [sprays, cartons, oils], [darkBottles]],
    [1]: [[sacks], [sacks, snacks], [snacks, jars], [sacks, cartons, tins], [cartons, tins, jars]],
  } as Record<number, Kind[][][]>;

  for (const side of [-1, 1]) {
    box(0.06, 2.2, length, back, side * (AISLE + 0.56), 1.1, middle);
    box(0.02, 0.14, length, lambert({ color: "#3b352c" }), side * (AISLE + 0.03), 0.07, middle);
    SHELVES.forEach((y, level) => {
      const edge = AISLE + (level === 0 ? 0 : 0.035 * level); // higher shelves sit further back
      box(0.52, 0.025, length, steel, side * (edge + 0.26), y - 0.013, middle);
      panel(length, 0.065, railFace, side * (edge - 0.001), y - 0.033, middle, -side * Math.PI / 2);
      const above = SHELVES[level + 1];
      stock(side, y, above ? above - y - 0.075 : 0.36, plan[side][level], edge);
      if (level) panel(length, 0.17, shade, side * (edge + 0.012), y - 0.15, middle, -side * Math.PI / 2);
    });
    for (let z = -1.5; z > -FAR; z -= 1.3) box(0.04, 2.15, 0.035, steel, side * (AISLE + 0.52), 1.07, z);
  }
  // Extra stock stacked on a top shelf on the right, as in a real store.
  box(0.5, 0.03, length, steel, AISLE + 0.42, 2.145, middle);
  panel(length, 0.065, railFace, AISLE + 0.169, 2.13, middle, -Math.PI / 2);
  for (let z = -2.4; z > -FAR; z -= between(0.5, 0.75)) {
    const packs = choose([cartons, sacks, tins]);
    const k = choose(packs);
    for (let i = 0; i < 3; i++) for (let j = 0; j < 1 + Math.floor(random() * 3); j++)
      place(k, AISLE + 0.45, 2.16 + j * k.h, z - i * k.d * 1.1, 0.95);
  }
  // The display at the far end.
  const packs = boxKinds(cube, .34, .3, .3, [["#9cc7e8", "#1e63b0", "#ffffff", "WATER"], ["#cfe3f3", "#2a7fc4", "#ffffff", "SODA"]]);
  for (let x = -1.6; x <= 1.6; x += 0.36) for (let y = 0; y < 5; y++) place(choose(packs), x, y * 0.31, -30);

  // ---------- floor: polished concrete with a soft reflection ----------
  const floor = new Reflector(new THREE.PlaneGeometry(30, 50), {
    textureWidth: 1024, textureHeight: 1024, multisample: 4,
    shader: {
      name: "PolishedFloor",
      uniforms: { color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null } },
      vertexShader: `
        uniform mat4 textureMatrix; varying vec4 vUv; varying vec3 vAt;
        void main() {
          vUv = textureMatrix * vec4(position, 1.0);
          vAt = (modelMatrix * vec4(position, 1.0)).xyz;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }`,
      fragmentShader: `
        uniform sampler2D tDiffuse; varying vec4 vUv; varying vec3 vAt;
        float hash(vec2 p) { return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
        float noise(vec2 p) {
          vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f);
          return mix(mix(hash(i), hash(i + vec2(1,0)), f.x), mix(hash(i + vec2(0,1)), hash(i + 1.0), f.x), f.y);
        }
        void main() {
          vec3 mirror = vec3(0.0);
          vec2 uv = vUv.xy / vUv.w;
          for (int x = -2; x <= 2; x++) for (int y = -4; y <= 4; y++)
            mirror += texture2D(tDiffuse, uv + vec2(float(x) * 0.0022, float(y) * 0.0045)).rgb;
          mirror /= 45.0;
          float mottle = noise(vAt.xz * 1.7) * 0.6 + noise(vAt.xz * 7.0) * 0.4;
          vec3 concrete = vec3(0.345, 0.335, 0.310) * (0.9 + 0.2 * mottle);
          float edge = smoothstep(0.75, 1.3, abs(vAt.x));
          concrete *= 1.0 - 0.45 * edge;
          concrete *= 1.0 - 0.18 * (1.0 - smoothstep(0.0, 0.012, abs(vAt.x + 0.42)));
          gl_FragColor = vec4(mix(concrete, mirror, 0.27) + pow(mirror, vec3(5.0)) * 0.35, 1.0);
          #include <colorspace_fragment>
        }`,
    },
  });
  floor.rotation.x = -Math.PI / 2;
  floor.position.z = -20;
  scene.add(floor);

  // ---------- ceiling: deck, trusses, pipes, duct and light strips ----------
  const deck = canvasTexture(256, 256, (c, w, h) => {
    c.fillStyle = "#8a6a3c";
    c.fillRect(0, 0, w, h);
    for (let x = 0; x < w; x += 32) {
      c.fillStyle = "#a58349";
      c.fillRect(x, 0, 14, h);
      c.fillStyle = "#6d5130";
      c.fillRect(x + 28, 0, 4, h);
    }
  });
  deck.wrapS = deck.wrapT = THREE.RepeatWrapping;
  deck.repeat.set(24, 10);
  const roof = panel(40, 50, flat({ map: deck }), 0, 5.7, -20);
  roof.rotation.x = Math.PI / 2;

  const timber = lambert({ color: "#e0bd7a", emissive: "#4a3718" });
  const dark = lambert({ color: "#5a4528" });
  const bar = (a: THREE.Vector3, b: THREE.Vector3, t: number, m: THREE.Material) => {
    const mesh = box(t, t, a.distanceTo(b), m, 0, 0, 0);
    mesh.position.copy(a).add(b).multiplyScalar(0.5);
    mesh.lookAt(b);
  };
  const v = (x: number, y: number, z: number) => new THREE.Vector3(x, y, z);
  for (let z = -3; z > -34; z -= 3.2) { // cross trusses
    bar(v(-14, 4.95, z), v(14, 4.95, z), 0.11, timber);
    bar(v(-14, 5.55, z), v(14, 5.55, z), 0.08, timber);
    for (let x = -14; x < 14; x += 0.7) {
      bar(v(x, 4.95, z), v(x + 0.35, 5.55, z), 0.035, timber);
      bar(v(x + 0.35, 5.55, z), v(x + 0.7, 4.95, z), 0.035, timber);
    }
  }
  for (let x = -12; x <= 12; x += 1.6) bar(v(x, 5.62, 0), v(x, 5.62, -34), 0.06, timber);
  for (const x of [-6.4, -2.6, 2.9, 7]) bar(v(x, 5.3, 0), v(x, 5.3, -34), 0.05, dark);

  const duct = lambert({ color: "#f0d8a8", emissive: "#5b4522" });
  const path = new THREE.CatmullRomCurve3([v(-1.25, 4.95, 0), v(-1.2, 4.95, -5), v(-1.05, 4.95, -9), v(-0.2, 4.95, -10.8), v(1.4, 4.95, -11.3), v(4, 4.95, -11.4)]);
  scene.add(new THREE.Mesh(new THREE.TubeGeometry(path, 80, 0.46, 20), duct));
  for (let i = 1; i < 16; i++) {
    const ring = new THREE.Mesh(new THREE.TorusGeometry(0.47, 0.014, 6, 28), lambert({ color: "#c9ac78" }));
    ring.position.copy(path.getPointAt(i / 16));
    ring.lookAt(ring.position.clone().add(path.getTangentAt(i / 16)));
    scene.add(ring);
  }
  box(1.3, 0.55, 3.2, duct, 1.75, 5.15, -7.4);

  const lamp = flat({ color: "#ffffff", fog: false });
  const glow = flat({ color: "#fff1cf", transparent: true, opacity: 0.22, depthWrite: false, fog: false });
  for (const x of [-4, 0, 4]) {
    box(0.13, 0.06, 23, lamp, x, 4.6, -12.5);
    box(0.19, 0.07, 23, timber, x, 4.665, -12.5);
    box(0.3, 0.012, 23.2, glow, x, 4.575, -12.5);
    for (let z = -3; z > -23; z -= 3.2) bar(v(x, 4.7, z), v(x, 5.6, z), 0.012, dark);
  }
  for (const [x, z] of [[-3, -7], [-2.4, -10], [3, -10], [-3.6, -15], [3.4, -16]]) {
    const shade = new THREE.Mesh(new THREE.ConeGeometry(0.19, 0.3, 16), lambert({ color: "#1c1a17" }));
    shade.position.set(x, 3.85, z);
    scene.add(shade);
    bar(v(x, 4, z), v(x, 5.6, z), 0.012, dark);
  }

  // ---------- walls, side aisles and columns ----------
  const mustard = lambert({ color: "#d9ad55" });
  panel(40, 6, mustard, 0, 3, -33);
  for (const x of [-4.4, -2.8, -1.2, 1.2, 2.8, 4.4]) {
    box(1.2, 0.75, 0.06, lambert({ color: "#4a3a22" }), x, 3.5, -32.95);
    box(1.05, 0.6, 0.08, flat({ color: "#ffe9b4" }), x, 3.5, -32.94);
    box(0.05, 0.62, 0.1, lambert({ color: "#4a3a22" }), x, 3.5, -32.92);
  }
  for (const side of [-1, 1]) {
    panel(50, 6, mustard, side * 14, 3, -20, -side * Math.PI / 2);
    for (let z = -5; z > -30; z -= 8) box(0.3, 5.6, 0.3, timber, side * 4.9, 2.8, z);
    for (let z = -25.5; z > -29; z -= 1.2) { // shelves seen past the end of the aisle
      SHELVES.forEach(y => {
        box(0.5, 0.03, 1.1, steel, side * 2.3, y, z);
        for (let i = 0; i < 6; i++) place(choose(choose([cartons, tins, jars])), side * 2.05, y, z - 0.45 + i * 0.18);
      });
    }
  }
  const tint = new THREE.Color();
  for (const k of [darkBottles, oils, jugs, jars, tins, sprays, cartons, sacks, snacks, packs].flat()) {
    if (!k.places.length) continue;
    const mesh = new THREE.InstancedMesh(k.geometry, k.materials, k.places.length);
    k.places.forEach((m, i) => {
      mesh.setMatrixAt(i, m);
      mesh.setColorAt(i, tint.setScalar(k.shades[i]));
    });
    mesh.frustumCulled = false;
    scene.add(mesh);
  }

  // ---------- hanging signs ----------
  const hang = (w: number, h: number, map: THREE.Texture, x: number, y: number, z: number) => {
    panel(w, h, flat({ map }), x, y, z);
    for (const dx of [-w * 0.42, w * 0.42]) bar(v(x + dx, y + h / 2, z), v(x + dx, 5.6, z), 0.008, dark);
    box(w + 0.04, 0.03, 0.03, dark, x, y + h / 2, z);
  };
  const leaves = (color: string) => (c: CanvasRenderingContext2D) => {
    for (let i = 0; i < 26; i++) {
      c.fillStyle = color;
      c.beginPath();
      c.ellipse(i % 2 ? between(0, 90) : between(294, 384), between(20, 520), 16, between(50, 110), between(-0.5, 0.5), 0, Math.PI * 2);
      c.fill();
    }
  };
  const fruit = (c: CanvasRenderingContext2D) => {
    for (let i = 0; i < 16; i++) {
      const x = i % 2 ? between(0, 90) : between(294, 384), y = between(30, 500), r = between(28, 50);
      c.fillStyle = "#d8291b";
      c.beginPath(); c.arc(x, y, r, 0, Math.PI * 2); c.fill();
      c.fillStyle = "rgba(255,255,255,.35)";
      c.beginPath(); c.arc(x - r / 3, y - r / 3, r / 5, 0, Math.PI * 2); c.fill();
      c.fillStyle = "#2f7a2a";
      c.fillRect(x - 4, y - r - 10, 8, 18);
    }
  };
  hang(0.76, 1.52, banner("#5f9e2f", "#1d5a24", "Order by chat", leaves("#8fc53f")), -1.34, 3.25, -6.3);
  hang(0.76, 1.52, banner("#7c2416", "#3f120c", "In your language", fruit), 1.22, 3.35, -6.3);
  hang(0.8, 1.6, banner("#5b2245", "#2c1022", "Posters in minutes", leaves("#7a9a3c")), -4.2, 3.45, -6.5);

  const offer = canvasTexture(640, 320, (c, w, h) => {
    c.fillStyle = "#fff6dc"; c.fillRect(0, 0, w, h);
    c.fillStyle = "#d7232a"; c.fillRect(250, 35, 390, 135);
    c.fillStyle = "#ffd21f"; c.beginPath(); c.arc(155, 160, 138, 0, Math.PI * 2); c.fill();
    c.strokeStyle = "#d7232a"; c.lineWidth = 30; c.stroke();
    text(c, "Sang", 155, 132, 82, "#2b3a9b", 220);
    text(c, "AI", 155, 213, 82, "#2b3a9b", 220);
    text(c, "Sell more", 445, 103, 78, "#fff", 360);
    text(c, "every day", 445, 245, 72, "#17181c", 350);
  });
  hang(1.36, 0.68, offer, 2.45, 3.15, -4);

  const list = (title: string, items: string[]) => canvasTexture(256, 384, (c, w, h) => {
    c.fillStyle = "#f7efdc"; c.fillRect(0, 0, w, h);
    c.fillStyle = "#5a4528"; c.fillRect(0, 0, w, 72);
    text(c, title, w / 2, 38, 48, "#fff");
    items.forEach((item, i) => text(c, item, w / 2, 112 + i * 44, 30, "#3a2c18", w - 24, 600));
  });
  hang(0.6, 0.9, list("1", ["Rice", "Atta", "Dal", "Sugar", "Salt", "Spices"]), 0, 2.85, -13);
  hang(0.55, 0.82, list("2", ["Snacks", "Biscuits", "Tea", "Coffee", "Juice", "Soda"]), -2.5, 2.9, -12);
  hang(0.55, 0.82, list("3", ["Soap", "Cleaners", "Paper", "Baby care", "Pooja", "Pets"]), 2.5, 2.9, -12);

  // ---------- camera and drawing ----------
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const aim = new THREE.Vector2(), now = new THREE.Vector2();
  let frame = 0;
  function draw() {
    frame = 0;
    now.lerp(aim, 0.07);
    camera.position.set(now.x * 0.28, EYE - now.y * 0.14, 0);
    renderer.render(scene, camera);
    if (now.distanceTo(aim) > 0.001) redraw(); // draw only while something moves
  }
  function redraw() { frame ||= requestAnimationFrame(draw); }

  function resize() {
    const w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return;
    renderer.setSize(w, h);
    camera.aspect = w / h;
    // 80° across on wide screens; on tall screens keep 80° up and down and crop the sides.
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
