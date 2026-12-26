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

export function banner(ground: string, line: string) {
  return canvasTexture(384, 640, c => {
    c.fillStyle = ground;
    c.fillRect(0, 0, 384, 640);
    c.fillStyle = "#fbfaf7";
    c.textAlign = "center";
    c.textBaseline = "middle";
    c.font = `700 84px ${FONT}`;
    c.fillText("Sang AI", 192, 285);
    c.fillRect(160, 350, 64, 3);
    c.font = `400 44px ${FONT}`;
    c.fillText(line, 192, 405, 340);
  });
}
