/** The shop entrance at the far end of the aisle, and the street seen through it. */
import * as THREE from "three";
import { RoundedBoxGeometry } from "three/addons/geometries/RoundedBoxGeometry.js";
import { canvasTexture } from "./textures";

export const DOOR = -15;       // where the front wall stands
const HALF = 1.5, TOP = 3.05;  // half the width and the height of the opening

/** Sky, neighbouring shops and trees, painted in soft colours. Ground level is near the bottom. */
function street() {
  return canvasTexture(1024, 512, c => {
    const sky = c.createLinearGradient(0, 0, 0, 420);
    sky.addColorStop(0, "#24405e");
    sky.addColorStop(1, "#e8a35c");
    c.fillStyle = sky;
    c.fillRect(0, 0, 1024, 512);
    const shops: [x: number, w: number, h: number, wall: string, awning: string][] = [
      [0, 190, 230, "#e9b9a0", "#3f6238"], [190, 150, 290, "#f2d48a", "#8e3142"], [340, 180, 220, "#a9c6c0", "#b9573a"],
      [520, 150, 300, "#e8a87c", "#3d5a80"], [670, 190, 240, "#f0ddb4", "#3f6238"], [860, 164, 280, "#c9b3cf", "#8e3142"],
    ];
    for (const [x, w, h, wall, awning] of shops) {
      const top = 430 - h;
      c.fillStyle = "#" + new THREE.Color(wall).multiplyScalar(0.45).getHexString();
      c.fillRect(x, top, w, h);
      c.fillStyle = "rgba(90,50,30,.25)";
      c.fillRect(x, top, w, 12);
      c.fillStyle = "#ffcf7a";
      for (let i = 0; i < 3; i++) c.fillRect(x + 20 + i * (w - 40) / 3, top + 40, (w - 40) / 3 - 14, 52);
      c.fillRect(x + w * 0.2, 340, w * 0.6, 90);
      for (let i = 0; i < 8; i++) {
        c.fillStyle = i % 2 ? "#f8edd3" : awning;
        c.fillRect(x + 8 + i * (w - 16) / 8, 312, (w - 16) / 8 + 1, 36);
      }
    }
    for (const [x, r] of [[175, 62], [850, 74]]) {
      c.fillStyle = "#6e4a34";
      c.fillRect(x - 7, 290, 14, 140);
      c.fillStyle = "#5e8a3c";
      for (const [dx, dy] of [[0, 0], [-0.7, 0.35], [0.7, 0.35], [0, -0.6]]) {
        c.beginPath();
        c.arc(x + dx * r, 260 + dy * r, r * 0.72, 0, Math.PI * 2);
        c.fill();
      }
    }
    c.fillStyle = "#6b5a47"; // footpath
    c.fillRect(0, 430, 1024, 82);
  });
}

function welcome() {
  return canvasTexture(1024, 192, c => {
    c.fillStyle = "#8e3142";
    c.fillRect(0, 0, 1024, 192);
    c.strokeStyle = "#e8b75a";
    c.lineWidth = 10;
    c.strokeRect(16, 16, 992, 160);
    c.fillStyle = "#fff6e3";
    c.font = "700 84px system-ui, -apple-system, sans-serif";
    c.textAlign = "center";
    c.textBaseline = "middle";
    c.fillText("स्वागत  •  స్వాగతం", 512, 100, 920);
  });
}

function rangoli() {
  return canvasTexture(512, 512, c => {
    c.translate(256, 256);
    const ring = (count: number, at: number, long: number, wide: number, color: string) => {
      c.fillStyle = color;
      for (let i = 0; i < count; i++) {
        c.save();
        c.rotate(i * Math.PI * 2 / count);
        c.beginPath();
        c.ellipse(at, 0, long, wide, 0, 0, Math.PI * 2);
        c.fill();
        c.restore();
      }
    };
    ring(16, 200, 46, 24, "#8e3142");
    ring(16, 196, 24, 11, "#f8edd3");
    ring(12, 130, 60, 30, "#e08a1e");
    ring(8, 72, 56, 30, "#3f6238");
    ring(8, 58, 30, 14, "#f7c52d");
    ring(1, 0, 34, 34, "#b9573a");
  });
}

/** Returns a function that puts the traffic where it is after so many seconds. */
export function addEntrance(scene: THREE.Scene) {
  const lambert = (color: string, emissive = "#000000") => new THREE.MeshLambertMaterial({ color, emissive });
  // Outdoors is lit by the sun, so it ignores the shop's lights and haze.
  const sun = (p: THREE.MeshBasicMaterialParameters) => new THREE.MeshBasicMaterial({ ...p, fog: false });
  const add = (g: THREE.BufferGeometry, m: THREE.Material, x: number, y: number, z: number) => {
    const mesh = new THREE.Mesh(g, m);
    mesh.position.set(x, y, z);
    scene.add(mesh);
    return mesh;
  };
  const box = (w: number, h: number, d: number, m: THREE.Material, x: number, y: number, z: number) =>
    add(new THREE.BoxGeometry(w, h, d), m, x, y, z);
  const flatOnFloor = (w: number, h: number, m: THREE.Material, y: number, z: number) =>
    add(new THREE.PlaneGeometry(w, h), m, 0, y, z).rotation.x = -Math.PI / 2;

  const wall = lambert("#1d5a60", "#07181a"), teak = lambert("#4a2f1e"), steel = lambert("#a9a196");
  for (const side of [-1, 1]) {
    box(8, 4.6, 0.2, wall, side * (HALF + 4), 2.3, DOOR);
    box(0.16, TOP, 0.3, teak, side * (HALF + 0.08), TOP / 2, DOOR);
    // a glass door slid open
    box(0.75, TOP - 0.1, 0.04, new THREE.MeshBasicMaterial({ color: "#d6f0f4", transparent: true, opacity: 0.22, depthWrite: false }),
      side * (HALF - 0.37), TOP / 2, DOOR + 0.12);
    for (const x of [HALF - 0.01, HALF - 0.74]) box(0.045, TOP, 0.06, teak, side * x, TOP / 2, DOOR + 0.12);
    box(0.75, 0.09, 0.06, teak, side * (HALF - 0.37), 1.0, DOOR + 0.12);
  }
  box(HALF * 2, 4.6 - TOP, 0.2, wall, 0, (4.6 + TOP) / 2, DOOR);
  box(HALF * 2 + 0.32, 0.16, 0.32, teak, 0, TOP + 0.08, DOOR);
  for (let i = 0; i < 4; i++) box(HALF * 2, 0.06, 0.08, steel, 0, TOP - 0.03 - i * 0.07, DOOR - 0.05); // rolled shutter
  add(new THREE.PlaneGeometry(3.2, 0.6), new THREE.MeshBasicMaterial({ map: welcome() }), 0, TOP + 0.55, DOOR + 0.11);

  // ---------- the street ----------
  add(new THREE.PlaneGeometry(20, 10), sun({ map: street() }), 0, 3.5, DOOR - 11);
  flatOnFloor(20, 11, sun({ color: "#6e6150" }), 0.004, DOOR - 5.6);
  flatOnFloor(20, 3.4, sun({ color: "#46423d" }), 0.006, DOOR - 4.2);
  box(HALF * 2, 0.04, 0.5, sun({ color: "#b4a68d" }), 0, 0.02, DOOR - 0.15); // threshold

  // traffic: two autos and a scooter, each built facing left
  const block = (to: THREE.Group, w: number, h: number, d: number, color: string, x: number, y: number, z = 0, round = 0.1) => {
    const mesh = new THREE.Mesh(new RoundedBoxGeometry(w, h, d, 3, round), sun({ color }));
    mesh.position.set(x, y, z);
    to.add(mesh);
  };
  const wheel = (to: THREE.Group, x: number, radius: number, width: number) => {
    for (const [r, w, color] of [[radius, width, "#1f1c1a"], [radius * 0.37, width + 0.02, "#b9b4aa"]] as const) {
      const mesh = new THREE.Mesh(new THREE.CylinderGeometry(r, r, w, 20).rotateX(Math.PI / 2), sun({ color }));
      mesh.position.set(x, radius + 0.01, 0);
      to.add(mesh);
    }
  };
  const rickshaw = (body: string, roof: string) => {
    const g = new THREE.Group();
    block(g, 2.1, 0.62, 1.1, body, 0, 0.62);
    block(g, 1.75, 0.26, 1.12, roof, 0.12, 1.77);
    block(g, 0.55, 0.3, 1.0, body, -0.95, 0.98);
    block(g, 0.09, 0.75, 1.05, roof, 0.95, 1.28, 0, 0.03);
    block(g, 0.07, 0.75, 1.05, "#24201c", -0.62, 1.28, 0, 0.02);
    block(g, 0.65, 0.4, 0.95, "#3a2c22", 0.45, 1.08);
    for (const x of [-0.78, 0.65]) wheel(g, x, 0.27, 1.16);
    return g;
  };
  const scooter = () => {
    const g = new THREE.Group();
    block(g, 0.75, 0.32, 0.3, "#b9573a", 0.18, 0.52);   // body
    block(g, 0.14, 0.7, 0.3, "#b9573a", -0.45, 0.66);   // front shield
    block(g, 0.5, 0.1, 0.26, "#24201c", 0.24, 0.73, 0, 0.04); // seat
    block(g, 0.34, 0.6, 0.34, "#3d5a80", 0.12, 1.08);   // rider
    block(g, 0.4, 0.14, 0.3, "#2b2f3a", -0.08, 0.8, 0, 0.05);
    block(g, 0.3, 0.3, 0.3, "#f2bd22", 0.08, 1.54, 0, 0.14); // helmet
    for (const x of [-0.48, 0.48]) wheel(g, x, 0.2, 0.14);
    return g;
  };
  // how fast each goes (negative: leftwards) and which lane it keeps to
  const traffic = [
    { model: rickshaw("#2f7d46", "#f2bd22"), speed: -1.1, z: DOOR - 3.3 },
    { model: scooter(), speed: 1.6, z: DOOR - 4.9 },
    { model: rickshaw("#3d5a80", "#f0ddb4"), speed: 1.2, z: DOOR - 5.0 },
  ];
  for (const v of traffic) {
    if (v.speed > 0) v.model.rotation.y = Math.PI;
    v.model.position.set(0.75, 0, v.z);
    scene.add(v.model);
  }
  // Where the traffic does not move, one auto waits outside.
  for (const v of traffic.slice(1)) v.model.visible = false;

  // Now and then one passes, never two at once, so the street doesn't compete with the words and the chat.
  const FIRST = 6, EVERY = 16; // seconds
  const REACH = 3.4;           // out of sight this far either side of the middle
  let passing = false;
  /** Returns whether the picture changed. */
  const drive = (seconds: number) => {
    const since = seconds - FIRST, turn = Math.floor(since / EVERY);
    let seen = false;
    traffic.forEach((v, i) => {
      const along = (since - turn * EVERY) * Math.abs(v.speed) - REACH;
      v.model.visible = turn >= 0 && i === turn % traffic.length && along < REACH;
      if (!v.model.visible) return;
      v.model.position.x = Math.sign(v.speed) * along;
      seen = true;
    });
    const changed = seen || passing;
    passing = seen;
    return changed;
  };

  // rangoli inside the door, and daylight falling on the floor
  flatOnFloor(2, 2, new THREE.MeshBasicMaterial({ map: rangoli(), transparent: true, depthWrite: false }), 0.008, DOOR + 1.5);
  const spill = canvasTexture(8, 128, c => {
    const g = c.createLinearGradient(0, 0, 0, 128);
    g.addColorStop(0, "rgba(255,246,220,.55)");
    g.addColorStop(1, "rgba(255,246,220,0)");
    c.fillStyle = g;
    c.fillRect(0, 0, 8, 128);
  });
  flatOnFloor(HALF * 2, 4, new THREE.MeshBasicMaterial({ map: spill, transparent: true, depthWrite: false }), 0.01, DOOR + 2);
  return drive;
}
