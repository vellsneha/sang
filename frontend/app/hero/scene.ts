/**
 * A simplified Indian grocery aisle, in metres. The camera stands at x=0, level, looking down -z,
 * so the shelf lines meet at one point near the middle of the screen.
 */
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { Reflector } from "three/addons/objects/Reflector.js";
import { addEntrance, DOOR } from "./entrance";
import { addLighting } from "./lighting";
import { banner, canvasTexture } from "./textures";

const EYE = 1.75;
const AISLE = 1.45;          // half the width of the floor between shelves
const NEAR = 0.8, FAR = 12.5;  // how deep the shelving runs
const SHELVES = [0.14, 0.64, 1.14, 1.64];
const MIST = "#eef1e8";

/** Pack colours: mehendi green, terracotta, turmeric, indigo, maroon, oat. */
const TONES = ["#7d9470", "#c1816a", "#d9ae66", "#6f86a3", "#a4626d", "#e2d5b8"];

/** Repeatable randomness, so the store looks the same on every visit. */
let seed = 7;
const random = () => ((seed = (seed * 16807) % 2147483647) - 1) / 2147483646;
const between = (a: number, b: number) => a + random() * (b - a);
const choose = <T,>(list: T[]) => list[Math.floor(random() * list.length)];

/** onReady: the first picture is drawn. onSettled: the opening camera move has finished. */
export function createAisle(host: HTMLElement, onReady: () => void, onSettled: () => void) {
  seed = 7;
  const renderer = new THREE.WebGLRenderer({ antialias: true, powerPreference: "high-performance" });
  renderer.domElement.style.display = "block";
  host.appendChild(renderer.domElement);

  const scene = new THREE.Scene();
  scene.background = new THREE.Color(MIST);
  scene.fog = new THREE.Fog(MIST, 10, 44); // the far end fades softly
  const camera = new THREE.PerspectiveCamera(60, 1, 0.1, 80);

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
  function stock(side: number, y: number, edge: number, shade = 1) {
    let z = -NEAR;
    while (z > -FAR) {
      const shape = choose([bottle, jar, pack, pack]);
      const color = "#" + new THREE.Color(choose(TONES)).multiplyScalar(shade).getHexString();
      const count = 3 + Math.floor(random() * 4);
      const tall = between(0.92, 1.06);
      for (let i = 0; i < count && z > -FAR; i++, z -= shape.d + 0.025) {
        dummy.position.set(side * (edge + shape.w / 2 + 0.03), y, z - shape.d / 2);
        dummy.scale.set(shape.w, shape.h * tall, shape.d);
        dummy.updateMatrix();
        places.get(shape)!.push({ matrix: dummy.matrix.clone(), color });
      }
      z -= between(0.12, 0.34); // gaps to look through to the rows behind
    }
  }

  // ---------- shelving: pale wood boards on a light back ----------
  const wood = lambert({ color: "#b28a66" });
  const back = lambert({ color: "#8fb8b0", emissive: "#16211f" }); // peacock teal
  const length = FAR - NEAR, middle = -(NEAR + FAR) / 2;
  for (const side of [-1, 1]) {
    box(0.4, 0.12, length, lambert({ color: "#96705a" }), side * (AISLE + 0.23), 0.06, middle);
    for (const y of SHELVES) {
      box(0.44, 0.04, length, wood, side * (AISLE + 0.22), y - 0.02, middle);
      stock(side, y, AISLE);
    }
    box(0.5, 0.06, length, wood, side * (AISLE + 0.22), 2.15, middle);
    for (let z = -NEAR; z >= -FAR; z -= 2.65) box(0.46, 2.15, 0.045, wood, side * (AISLE + 0.22), 1.075, z);
  }

  // Two more rows behind each side. The shelving is open-backed, so they show through the gaps,
  // each a little darker than the one in front.
  for (const side of [-1, 1]) {
    for (const [at, shade] of [[4, 0.72], [6.2, 0.55]]) {
      for (const y of [...SHELVES, 2.15]) box(0.44, 0.04, length, wood, side * (at + 0.22), y - 0.02, middle);
      for (const y of SHELVES) stock(side, y, at, shade);
      for (let z = -NEAR; z >= -FAR; z -= 2.65) box(0.46, 2.15, 0.045, wood, side * (at + 0.22), 1.075, z);
    }
  }

  const white = new THREE.Color("#f8edd3");
  // A little print on every label: a leaf over a line. Round labels carry it on both sides,
  // so one always faces the aisle; boxes carry it once.
  const printed = (spots: number[]) => canvasTexture(256, 64, c => {
    c.fillStyle = "#fff";
    c.fillRect(0, 0, 256, 64);
    c.fillStyle = "#8a6a4c";
    for (const x of spots) {
      c.beginPath();
      c.ellipse(x, 24, 6, 14, 0.7, 0, Math.PI * 2);
      c.fill();
      c.fillRect(x - 20, 46, 40, 3);
    }
  });
  const round = printed([64, 192]), single = printed([128]);
  for (const [shape, list] of places) {
    const finish = shape === pack ? lambert({}) : new THREE.MeshPhongMaterial({ specular: "#5a5148", shininess: 45 });
    const body = new THREE.InstancedMesh(shape.body, finish, list.length);
    const band = new THREE.InstancedMesh(shape.band, lambert({ color: white, map: shape === pack ? single : round }), list.length);
    list.forEach(({ matrix, color }, i) => {
      body.setMatrixAt(i, matrix);
      body.setColorAt(i, new THREE.Color(color));
      band.setMatrixAt(i, matrix);
    });
    body.frustumCulled = band.frustumCulled = false;
    scene.add(body, band);
  }

  // ---------- floor: pale, with a faint soft reflection ----------
  const floor = new Reflector(new THREE.PlaneGeometry(19, 44), {
    textureWidth: 512, textureHeight: 512,
    shader: {
      name: "SoftFloor",
      uniforms: {
        color: { value: null }, tDiffuse: { value: null }, textureMatrix: { value: null },
        base: { value: new THREE.Color("#e3d8c3") }, mist: { value: new THREE.Color(MIST) },
        red: { value: new THREE.Color("#ad6e58") }, cream: { value: new THREE.Color("#ead9b4") },
      },
      vertexShader: `
        uniform mat4 textureMatrix; varying vec4 vUv; varying vec3 vAt;
        void main() {
          vUv = textureMatrix * vec4(position, 1.0);
          vAt = (modelMatrix * vec4(position, 1.0)).xyz;
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }`,
      fragmentShader: `
        uniform sampler2D tDiffuse; uniform vec3 base, mist, red, cream; varying vec4 vUv; varying vec3 vAt;
        void main() {
          vec3 mirror = vec3(0.0);
          vec2 uv = vUv.xy / vUv.w;
          for (int x = -1; x <= 1; x++) for (int y = -2; y <= 2; y++)
            mirror += texture2D(tDiffuse, uv + vec2(float(x) * 0.008, float(y) * 0.012)).rgb;
          mirror /= 15.0;
          float side = abs(vAt.x);
          vec3 ground = base;
          vec2 tile = abs(fract(vAt.xz / 0.7 + vec2(0.5, 0.0)) - 0.5);
          ground *= 1.0 - 0.09 * step(0.488, max(tile.x, tile.y));       // grout
          ground = mix(ground, cream, step(tile.x + tile.y, 0.11) * 0.8); // small diamond in each tile
          // a red border down both sides, with a row of cream diamonds in it
          float border = step(0.98, side) * step(side, 1.24);
          float diamond = step(abs(side - 1.11) / 0.09 + abs(fract(vAt.z / 0.26) - 0.5) / 0.38, 1.0);
          ground = mix(ground, mix(red, cream, diamond), border);
          ground = mix(ground, red, step(0.9, side) * step(side, 0.93));
          ground *= 1.0 - 0.16 * smoothstep(1.2, 1.5, side);
          gl_FragColor = vec4(mix(mix(ground, mirror, 0.12), mist, smoothstep(10.0, 44.0, -vAt.z)), 1.0);
          #include <colorspace_fragment>
        }`,
    },
  });
  floor.rotation.x = -Math.PI / 2;
  floor.position.z = -20;
  scene.add(floor);

  // ---------- a plain ceiling and three soft light strips, ending at the entrance ----------
  const plane = (w: number, h: number) => new THREE.PlaneGeometry(w, h);
  add(plane(19, 2 - DOOR), flat({ color: "#d8cdb6" }), 0, 4.6, (2 + DOOR) / 2).rotation.x = Math.PI / 2;
  const beam = flat({ color: "#dcc6a6" });
  for (let z = -4; z > DOOR; z -= 4) box(19, 0.16, 0.12, beam, 0, 4.52, z);
  const lamp = flat({ color: "#fffaf0", fog: false, transparent: true, opacity: 0.95 });
  for (const x of [-4.8, 4.8]) box(0.09, 0.04, -DOOR - 1.5, lamp, x, 4.3, (DOOR - 1.5) / 2);
  for (const side of [-1, 1]) {
    const wall = add(plane(2 - DOOR, 5), back, side * 9, 2.3, (2 + DOOR) / 2);
    wall.rotation.y = -side * Math.PI / 2;
    wall.userData.wall = true;
  }

  const cord = lambert({ color: "#8a6a4c" });
  // ---------- warm lights on both sides: a glow along each strip and hanging lamps over the side rows ----------
  const halo = new THREE.SpriteMaterial({
    depthWrite: false, fog: false,
    map: canvasTexture(128, 128, c => {
      const g = c.createRadialGradient(64, 64, 0, 64, 64, 64);
      g.addColorStop(0, "rgba(255,240,190,.95)");
      g.addColorStop(0.3, "rgba(255,214,130,.55)");
      g.addColorStop(1, "rgba(255,200,110,0)");
      c.fillStyle = g;
      c.fillRect(0, 0, 128, 128);
    }),
  });
  const glow = flat({ color: "#ffd98c", transparent: true, opacity: 0.45, depthWrite: false, fog: false });
  for (const x of [-4.8, 4.8]) box(0.3, 0.008, -DOOR - 1.5, glow, x, 4.325, (DOOR - 1.5) / 2);
  const shade = lambert({ color: "#9a6a3a" });
  const bulb = flat({ color: "#fff3cf", fog: false });
  const dome = new THREE.CylinderGeometry(0.07, 0.24, 0.2, 24, 1, true);
  shade.side = THREE.DoubleSide;
  const lamps: [number, number][] = [];
  for (const x of [-3.8, 3.8]) {
    for (const z of [-6.2, -11.4]) {
      lamps.push([x, z]);
      box(0.008, 1.0, 0.008, cord, x, 4.1, z);
      add(dome, shade, x, 3.54, z).scale.setScalar(1.35);
      add(new THREE.SphereGeometry(0.11, 16, 12), bulb, x, 3.44, z);
      const light = new THREE.Sprite(halo);
      light.position.set(x, 3.38, z + 0.18);
      light.scale.setScalar(1.3);
      scene.add(light);
    }
  }

  // ---------- two hanging banners ----------
  const hang = (ground: string, line: string, x: number, y: number, z: number) => {
    add(plane(0.72, 1.2), flat({ map: banner(ground, line), transparent: true, alphaTest: 0.5 }), x, y, z);
    box(0.82, 0.03, 0.03, cord, x, y - 0.61, z);
    for (const dx of [-0.3, 0.3]) box(0.006, 4.6 - y - 0.4, 0.006, cord, x + dx, (4.6 + y + 0.4) / 2, z - 0.01);
  };
  hang("#3f6238", "ऑर्डर चैट पर", -1.35, 3.0, -6.5);
  hang("#8e3142", "మీ భాషలో", 1.35, 3.0, -6.5);

  // ---------- toran: marigold swags with mango leaves ----------
  const flowers: { at: THREE.Vector3; color: string }[] = [];
  const leaves: THREE.Vector3[] = [];
  for (const z of [-5, -10, DOOR + 0.3]) {
    // a short hanging string where two swags meet, and at both ends
    const hangString = (x: number) => {
      for (let i = 1; i < 6; i++)
        flowers.push({ at: new THREE.Vector3(x, (z < -12 ? 3.12 : 3.62) - i * 0.075, z), color: i % 2 ? "#f7bd1d" : "#f08a12" });
    };
    for (let span = -2; span < 2; span++) {
      for (let i = 0; i <= 18; i++) {
        const t = i / 18, x = (span + t) * 0.95;
        const top = z < -12 ? 3.12 : 3.62; // the last one hangs over the door
        const y = top - Math.sin(t * Math.PI) * 0.22;
        flowers.push({ at: new THREE.Vector3(x, y, z), color: i % 6 < 3 ? "#f08a12" : "#f7bd1d" });
        if (i % 3 === 1) leaves.push(new THREE.Vector3(x, y - 0.13, z));
      }
      hangString(span * 0.95);
    }
    hangString(2 * 0.95);
  }
  const bloom = new THREE.InstancedMesh(new THREE.IcosahedronGeometry(0.048, 1), lambert({ emissive: "#3a1c00" }), flowers.length);
  flowers.forEach(({ at, color }, i) => {
    bloom.setMatrixAt(i, dummy.matrix.makeTranslation(at));
    bloom.setColorAt(i, new THREE.Color(color));
  });
  const leaf = new THREE.SphereGeometry(1, 8, 8).scale(0.038, 0.115, 0.008);
  const green = new THREE.InstancedMesh(leaf, lambert({ color: "#3f7a2c" }), leaves.length);
  leaves.forEach((at, i) => green.setMatrixAt(i, dummy.matrix.makeTranslation(at)));
  bloom.frustumCulled = green.frustumCulled = false;
  scene.add(bloom, green);

  // ---------- open jute sacks of rice, spices and dal ----------
  const jute = lambert({
    side: THREE.DoubleSide,
    map: canvasTexture(128, 128, c => {
      c.fillStyle = "#b8935c";
      c.fillRect(0, 0, 128, 128);
      c.fillStyle = "rgba(80,52,22,.28)";
      for (let i = 0; i < 128; i += 6) { c.fillRect(i, 0, 2, 128); c.fillRect(0, i, 128, 2); }
    }),
  });
  const bag = turned([[0, 0], [.19, 0], [.235, .08], [.23, .24], [.2, .34], [.215, .38]]);
  const rim = new THREE.TorusGeometry(0.215, 0.032, 8, 28);
  const heap = new THREE.SphereGeometry(0.2, 24, 12, 0, Math.PI * 2, 0, Math.PI / 2).scale(1, 0.55, 1);
  [["#f3ead2", "#e0a012"], ["#b52d17", "#d9a441"], ["#7a8b3a", "#f3ead2"]].forEach((pair, row) => {
    pair.forEach((color, i) => {
      const x = (i ? 1 : -1) * 1.16, z = -4.5 - row * 0.52;
      add(bag, jute, x, 0, z);
      add(rim, jute, x, 0.38, z).rotation.x = Math.PI / 2;
      add(heap, lambert({ color }), x, 0.34, z);
    });
  });

  addEntrance(scene);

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

  addLighting(renderer, scene, lamps);

  // ---------- camera and drawing ----------
  const still = matchMedia("(prefers-reduced-motion: reduce)");
  const aim = new THREE.Vector2(), now = new THREE.Vector2();
  // The opening move: start among the marigold garlands, then drop slowly to the aisle.
  const HOLD = 400, GLIDE = 3200;
  let frame = 0, shown = false, settled = false, started = 0;
  function draw() {
    frame = 0;
    if (shown && settled && scrollY >= host.clientHeight) return; // the page covers the store
    now.lerp(aim, 0.06);
    const t = still.matches ? 1 : shown ? THREE.MathUtils.clamp((performance.now() - started - HOLD) / GLIDE, 0, 1) : 0;
    const up = (1 + Math.cos(Math.PI * t)) / 2; // 1 at the start, 0 once there, eased
    // Level with the flowers and a couple of steps closer to them, then down and back.
    camera.position.set(now.x * 0.25, EYE - now.y * 0.12 + up * 1.7, -up * 2.2);
    renderer.render(scene, camera);
    if (!shown) { shown = true; started = performance.now(); onReady(); }
    if (t < 1) redraw();
    else if (!settled) { settled = true; onSettled(); }
    if (now.distanceTo(aim) > 0.001) redraw(); // draw only while something moves
  }
  function redraw() { frame ||= requestAnimationFrame(draw); }

  function resize() {
    const w = host.clientWidth, h = host.clientHeight;
    if (!w || !h) return;
    // sharp on small screens, but never more than about two million pixels to light
    renderer.setPixelRatio(Math.min(devicePixelRatio, 1.5, Math.sqrt(2e6 / (w * h))));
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
  addEventListener("pointermove", move); // on the window, so the chat doesn’t block it
  resize();

  return () => {
    observer.disconnect();
    removeEventListener("pointermove", move);
    cancelAnimationFrame(frame);
    scene.traverse(o => {
      const mesh = o as THREE.Mesh;
      mesh.geometry?.dispose();
      (o as THREE.DirectionalLight).shadow?.dispose();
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
