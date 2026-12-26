"""Remove a product photo's background, on this machine.

Needs the ISNet model in var/models/ (from the rembg project's releases). The
product's own pixels are not redrawn; only transparency is added.
"""

import io
from functools import lru_cache

import numpy as np
from PIL import Image, ImageOps

from app.core.config import ROOT

MODEL = ROOT / "var" / "models" / "isnet-general-use.onnx"
SIDE = 1024


@lru_cache(maxsize=1)
def _session():
    import onnxruntime

    return onnxruntime.InferenceSession(str(MODEL), providers=["CPUExecutionProvider"])


def available() -> bool:
    return MODEL.exists()


def remove_background(data: bytes) -> bytes:
    """Return a cropped, transparent PNG."""
    with Image.open(io.BytesIO(data)) as source:
        image = ImageOps.exif_transpose(source).convert("RGB")
    image.thumbnail((1600, 1600))
    pixels = np.asarray(image.resize((SIDE, SIDE), Image.Resampling.BILINEAR), dtype=np.float32) / 255 - 0.5
    session = _session()
    mask = session.run(None, {session.get_inputs()[0].name: pixels.transpose(2, 0, 1)[None]})[0][0, 0]
    mask = (mask - mask.min()) / max(float(mask.max() - mask.min()), 1e-6)
    alpha = Image.fromarray((mask * 255).astype(np.uint8)).resize(image.size, Image.Resampling.BILINEAR)
    box = alpha.point(lambda v: 255 if v > 32 else 0).getbbox()
    if not box:
        raise ValueError("No product found in the photo")
    image.putalpha(alpha)
    out = io.BytesIO()
    image.crop(box).save(out, "PNG")
    return out.getvalue()
