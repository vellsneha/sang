"""A 512x512 WhatsApp sticker for one offer. WhatsApp allows at most 100 KB."""

import io
from html import escape
from pathlib import Path

from PIL import Image
from playwright.sync_api import sync_playwright

from app.core.config import STORE_NAME, VAR_DIR
from app.marketing import render
from app.marketing.copy import TEXT

LIMIT = 100_000


def build_html(offer, style: str, language: str) -> str:
    accent, _ = render.THEMES[style]
    words = TEXT[language]
    photo = '<div class="gap"></div>'
    if offer.image_file and (path := VAR_DIR / "images" / offer.image_file).exists():
        photo = f'<img src="{render._data_uri(path, render.MIMES[path.suffix])}">'
    size = offer.pack_size or ("/ kg" if offer.sold_by == "weight" else "")
    name = f"{offer.product_name} {size}".strip()
    price = render.money(offer.selling_price)
    was = f'{words["mrp"]} <s>{render.money(offer.mrp)}</s>' if offer.selling_price < offer.mrp else ""
    return f"""<!doctype html><meta charset="utf-8"><style>{render._fonts()}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:512px;height:512px;padding:8px;font-family:Helvetica,Arial,te,hi,sans-serif}}
.c{{width:496px;height:496px;background:#fffdf5;border:8px solid #d4a017;border-radius:44px;display:flex;
 flex-direction:column;align-items:center;text-align:center;overflow:hidden}}
.s{{align-self:stretch;background:{accent};color:#fff;font-weight:700;font-size:23px;padding:10px 14px}}
img,.gap{{flex:1;min-height:0;width:90%;object-fit:contain;margin:6px 0}}
.n{{font-size:{44 if len(name) <= 18 else 32}px;font-weight:700;color:{accent};line-height:1.1;padding:0 14px}}
.r{{font-size:{124 if len(price) <= 4 else 92}px;font-weight:700;color:#dc2626;line-height:1}}
.m{{font-size:30px;color:#334155;padding-bottom:10px;min-height:44px}}</style>
<div class="c"><div class="s">{escape((getattr(offer, "store_name", "") or STORE_NAME).upper())}</div>{photo}
<div class="n">{escape(name)}</div><div class="r">{price}</div><div class="m">{was}</div></div>"""


def render_webp(html: str, target: Path) -> None:
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(channel="chrome")
        except Exception:
            browser = pw.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": 512, "height": 512}, java_script_enabled=False)
            page.route("**/*", lambda route: route.abort())  # nothing is fetched while drawing
            page.set_content(html, wait_until="load")
            png = page.screenshot(omit_background=True)
        finally:
            browser.close()
    image = Image.open(io.BytesIO(png)).convert("RGBA")
    for quality in (90, 80, 70, 60, 45, 30):
        out = io.BytesIO()
        image.save(out, "WEBP", quality=quality)
        if out.tell() <= LIMIT:
            target.write_bytes(out.getvalue())
            return
    raise ValueError("The sticker is over WhatsApp's 100 KB limit")
