"""Find the empty box inside a decorated background, so content can sit in it."""

from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageFilter

STEP = 4
WIDTH = 768  # frames are measured at this width
MARGIN = (0.09, 0.06)  # widest border left showing: sides, top and bottom
BUSY = 0.04  # a strip with more edge pixels than this is decoration or a frame line


@lru_cache(maxsize=32)
def _find(path: str) -> tuple[int, int, tuple[int, int, int, int] | None]:
    with Image.open(path) as image:
        full = image.size
        # One size, lightly smoothed, so that paper grain and fine detail do not look like decoration.
        small = image.convert("L").resize((WIDTH, round(full[1] * WIDTH / full[0]))).filter(ImageFilter.MedianFilter(3))
    edges = small.filter(ImageFilter.FIND_EDGES).point(lambda v: 255 if v > 24 else 0)
    width, height = edges.size

    def clear(box):
        strip = edges.crop(box)
        return strip.histogram()[255] <= BUSY * strip.width * strip.height

    # Grow a rectangle outwards from the middle while each new strip stays plain.
    left, top, right, bottom = width * 2 // 5, height * 2 // 5, width * 3 // 5, height * 3 // 5
    grown = True
    while grown:
        grown = False
        if left - STEP >= 0 and clear((left - STEP, top, left, bottom)):
            left, grown = left - STEP, True
        if right + STEP <= width and clear((right, top, right + STEP, bottom)):
            right, grown = right + STEP, True
        if top - STEP >= 0 and clear((left, top - STEP, right, top)):
            top, grown = top - STEP, True
        if bottom + STEP <= height and clear((left, bottom, right, bottom + STEP)):
            bottom, grown = bottom + STEP, True
    usable = right - left >= width * 0.5 and bottom - top >= height * 0.4
    scale = full[0] / width
    box = tuple(round(v * scale) for v in (left, top, right, bottom))
    return *full, box if usable else None


def content_box(path: Path, canvas: tuple[int, int],
                margin: tuple[float, float] = MARGIN) -> tuple[int, int, int, int]:
    """(left, top, width, height) on the poster, after the image is scaled to cover it."""
    width, height, box = _find(str(path))
    if box is None:  # no clear box: keep a plain margin
        return (round(canvas[0] * 0.07), round(canvas[1] * 0.07), round(canvas[0] * 0.86), round(canvas[1] * 0.86))
    scale = max(canvas[0] / width, canvas[1] / height)
    dx, dy = (canvas[0] - width * scale) / 2, (canvas[1] - height * scale) / 2
    left, top = max(0, box[0] * scale + dx), max(0, box[1] * scale + dy)
    right, bottom = min(canvas[0], box[2] * scale + dx), min(canvas[1], box[3] * scale + dy)
    # Many frames have a very wide border; content may overlap it down to a medium margin.
    mx, my = canvas[0] * margin[0], canvas[1] * margin[1]
    left, top = min(left, mx), min(top, my)
    right, bottom = max(right, canvas[0] - mx), max(bottom, canvas[1] - my)
    return round(left), round(top), round(right - left), round(bottom - top)
