/** Signs and labels are drawn here on canvases: no image files. */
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

/** A printed paper label. It is drawn twice across, so a round pack shows its name from any side. */
export function label(name: string, detail: string) {
  return canvasTexture(512, 128, c => {
    c.fillStyle = "#eadfc4";
    c.fillRect(0, 0, 512, 128);
    c.fillStyle = "#4a2c1a";
    c.textAlign = "center";
    for (const x of [128, 384]) {
      c.fillRect(x - 100, 10, 200, 4);
      c.fillRect(x - 100, 114, 200, 4);
      c.font = `700 62px ${FONT}`;
      c.fillText(name, x, 74);
      c.font = `500 24px ${FONT}`;
      c.fillText(detail, x, 104);
    }
  });
}
