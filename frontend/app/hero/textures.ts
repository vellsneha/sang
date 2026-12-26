/** The signs are drawn here on canvases: no image files. */
import * as THREE from "three";

const FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif";

export function canvasTexture(w: number, h: number, draw: (c: CanvasRenderingContext2D) => void) {
  const canvas = document.createElement("canvas");
  canvas.width = w;
  canvas.height = h;
  draw(canvas.getContext("2d")!);
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 8;
  return texture;
}

/** A cloth banner with a pointed temple-style arch, a gold border and a small flower. */
export function banner(ground: string, line: string) {
  return canvasTexture(384, 640, c => {
    const arch = (inset: number) => {
      c.beginPath();
      c.moveTo(inset, 640 - inset);
      c.lineTo(inset, 150);
      c.bezierCurveTo(inset, 60, 150, 90, 192, inset);
      c.bezierCurveTo(234, 90, 384 - inset, 60, 384 - inset, 150);
      c.lineTo(384 - inset, 640 - inset);
      c.closePath();
    };
    arch(0);
    c.fillStyle = ground;
    c.fill();
    c.strokeStyle = "#e8b75a";
    c.lineWidth = 7;
    arch(22);
    c.stroke();
    c.fillStyle = "#e8b75a";
    for (let i = 0; i < 8; i++) {
      c.beginPath();
      c.ellipse(192 + 24 * Math.cos(i * Math.PI / 4), 170 + 24 * Math.sin(i * Math.PI / 4), 18, 9, i * Math.PI / 4, 0, Math.PI * 2);
      c.fill();
    }
    c.fillStyle = "#fff6e3";
    c.textAlign = "center";
    c.textBaseline = "middle";
    c.font = `700 82px ${FONT}`;
    c.fillText("Sang AI", 192, 325);
    c.fillRect(150, 392, 84, 3);
    c.font = `500 46px ${FONT}`;
    c.fillText(line, 192, 462, 310);
  });
}
