/** Everything painted in the store is drawn here on canvases: no image files. */
import * as THREE from "three";

export function canvasTexture(w: number, h: number, draw: (c: CanvasRenderingContext2D, w: number, h: number) => void) {
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  draw(canvas.getContext("2d")!, w, h);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}

const FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif";

export function text(c: CanvasRenderingContext2D, words: string, x: number, y: number, size: number,
  color: string, maxWidth?: number, weight = 800) {
  c.fillStyle = color;
  c.font = `${weight} ${size}px ${FONT}`;
  c.textAlign = "center";
  c.textBaseline = "middle";
  c.fillText(words, x, y, maxWidth);
}

/** One product design: pack colour, label colour, ink, name. */
export type Design = [body: string, label: string, ink: string, name: string];

/** A label wrapped round a bottle, jar or tin. It repeats twice so a name always faces the aisle. */
export function wrap([body, label, ink, name]: Design, from: number, to: number, cap: string) {
  return canvasTexture(256, 256, (c, w, h) => {
    c.fillStyle = body;
    c.fillRect(0, 0, w, h);
    const top = h * (1 - to), tall = h * (to - from);
    c.fillStyle = label;
    c.fillRect(0, top, w, tall);
    c.fillStyle = ink;
    c.fillRect(0, top + tall * 0.08, w, tall * 0.07);
    for (const x of [w * 0.25, w * 0.75]) {
      text(c, name, x, top + tall * 0.45, 30, ink, w * 0.42);
      c.fillStyle = ink;
      c.beginPath();
      c.ellipse(x, top + tall * 0.75, 22, tall * 0.11, 0, 0, Math.PI * 2);
      c.fill();
    }
    c.fillStyle = "rgba(255,255,255,.35)"; // highlight down the side
    for (const x of [w * 0.12, w * 0.62]) c.fillRect(x, 0, 7, h);
    c.fillStyle = cap;
    c.fillRect(0, 0, w, h * 0.09);
  });
}

/** The front of a box or sack. */
export function front([body, label, ink, name]: Design) {
  return canvasTexture(192, 256, (c, w, h) => {
    c.fillStyle = body;
    c.fillRect(0, 0, w, h);
    c.fillStyle = label;
    c.beginPath();
    c.roundRect(w * 0.08, h * 0.1, w * 0.84, h * 0.4, 14);
    c.fill();
    text(c, name, w / 2, h * 0.3, 44, ink, w * 0.76);
    c.beginPath();
    c.arc(w / 2, h * 0.73, w * 0.24, 0, Math.PI * 2);
    c.fill();
    c.fillStyle = ink;
    c.beginPath();
    c.arc(w / 2, h * 0.73, w * 0.13, 0, Math.PI * 2);
    c.fill();
    c.strokeStyle = "rgba(0,0,0,.25)";
    c.lineWidth = 6;
    c.strokeRect(0, 0, w, h);
  });
}

/** The white rail on a shelf edge with its price tickets. */
export function priceRail() {
  const t = canvasTexture(1024, 64, (c, w, h) => {
    c.fillStyle = "#f6f3ea";
    c.fillRect(0, 0, w, h);
    c.fillStyle = "#c9c4b6";
    c.fillRect(0, h - 7, w, 7);
    for (let x = 20, i = 0; x < w - 90; x += 128, i++) {
      const offer = i % 4 === 2;
      c.fillStyle = offer ? "#ffd21f" : "#ffffff";
      c.fillRect(x, 8, 76, 46);
      c.fillStyle = "#d32f24";
      c.fillRect(x + 4, 12, 20, 12);
      text(c, `₹${[46, 99, 160, 28, 75, 210, 55, 120][i]}`, x + 45, 36, 24, "#1b1b1b");
    }
  });
  t.wrapS = THREE.RepeatWrapping;
  return t;
}

export function banner(ground: string, deep: string, headline: string, art: (c: CanvasRenderingContext2D) => void) {
  return canvasTexture(384, 768, (c, w, h) => {
    const g = c.createLinearGradient(0, 0, 0, h);
    g.addColorStop(0, ground);
    g.addColorStop(1, deep);
    c.fillStyle = g;
    c.fillRect(0, 0, w, h);
    art(c);
    c.fillStyle = "#14213d"; // phone
    c.beginPath();
    c.roundRect(92, 130, 200, 360, 30);
    c.fill();
    c.fillStyle = "#fbf7ee";
    c.fillRect(106, 168, 172, 284);
    c.fillStyle = "#c9efb9";
    c.beginPath();
    c.roundRect(140, 195, 126, 62, 14);
    c.fill();
    text(c, "2 kg sugar", 203, 226, 24, "#14213d", 110, 600);
    c.fillStyle = "#e6e9ef";
    c.beginPath();
    c.roundRect(118, 278, 132, 62, 14);
    c.fill();
    text(c, "Added ✓", 184, 309, 24, "#14213d", 110, 600);
    c.fillStyle = "#17784a";
    c.beginPath();
    c.roundRect(130, 388, 124, 40, 20);
    c.fill();
    text(c, "Order", 192, 409, 22, "#fff");
    text(c, headline, w / 2, 575, 38, "#fff", w - 40);
    text(c, "Sang AI", w / 2, 670, 68, "#fff");
  });
}
