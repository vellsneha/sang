"""Draw posters locally. All text comes from approved offers and is escaped."""

import base64
import math
from html import escape
from math import cos, pi, sin
from pathlib import Path

from playwright.sync_api import sync_playwright

from app.core.config import STORE_NAME, VAR_DIR
from app.marketing.copy import TEXT
from app.marketing.frame import content_box

SIZES = {"status": (1080, 1920), "square": (1080, 1080), "landscape": (1200, 628)}
MAX_OFFERS = {"status": 6, "square": 4, "landscape": 3}
# style -> (accent colour, plain background used until an AI one is approved)
THEMES = {
    "clean": ("#14532d", "linear-gradient(160deg,#fefce8,#fef3c7)"),
    "festive": ("#9a3412", "linear-gradient(160deg,#fff7ed,#fed7aa 60%,#fecaca)"),
    "fresh": ("#166534", "linear-gradient(160deg,#f0fdf4,#bbf7d0)"),
    "sankranti": ("#9a3412", "linear-gradient(160deg,#fffbeb,#fde68a)"),
    "ramadan": ("#134e4a", "linear-gradient(160deg,#f0fdfa,#fde68a)"),
    "diwali": ("#7f1d1d", "linear-gradient(160deg,#fff7ed,#fdba74)"),
}
FONTS = Path(__file__).parent / "fonts"
MIMES = {".png": "image/png", ".jpg": "image/jpeg"}
HEADERS = ("banner", "band", "classic")  # heading designs; the first is the default


def _border(items: int) -> tuple[float, float]:
    """How much of the frame stays showing. A few items sit inside its empty box, so the
    artwork is seen; many spread over more of it, so that they can still be read."""
    if items <= 2:
        return 0.5, 0.5  # never wider than the box itself
    return (0.14, 0.11) if items <= 4 else (0.09, 0.06)
# A 20-point starburst as CSS polygon points.
_STAR = ",".join(f"{50 + r * cos(i * pi / 20):.1f}% {50 + r * sin(i * pi / 20):.1f}%"
                 for i in range(40) for r in (50 if i % 2 == 0 else 42,))


def _data_uri(path: Path, mime: str) -> str:
    return f"data:{mime};base64,{base64.b64encode(path.read_bytes()).decode()}"


def _fonts() -> str:
    return "".join(
        f"@font-face{{font-family:{family};font-weight:{weight};src:url({_data_uri(path, 'font/woff2')})}}"
        for family, script in (("te", "telugu"), ("hi", "devanagari"))
        for weight in (400, 700)
        if (path := FONTS / f"{script}-{weight}.woff2").exists())


def money(value) -> str:
    return f"₹{value:,.2f}".removesuffix(".00")


def percent_off(mrp, price) -> int:
    """Rounded down, so the saving is never overstated."""
    return int((mrp - price) * 100 // mrp)


def _card(offer, words) -> str:
    off = percent_off(offer.mrp, offer.selling_price)
    ribbon = f'<div class="ribbon">{off}% <br>{words["off"]}</div>' if off >= 1 else ""
    was = f'<div class="was">{words["mrp"]} <s>{money(offer.mrp)}</s></div>' if offer.selling_price < offer.mrp else ""
    size = offer.pack_size or ("/ kg" if offer.sold_by == "weight" else "")
    long = " long" if len(money(offer.selling_price)) > 4 else ""
    burst = (f'<div class="burst"><div class="star"></div><div class="tag{long}">{money(offer.selling_price)}</div>'
             f'{was}</div>')
    photo = ""
    if offer.image_file and (path := VAR_DIR / "images" / offer.image_file).exists():
        # The price sits inside the photo's area, so it can never cover the name.
        photo = f'<div class="photo"><img src="{_data_uri(path, MIMES[path.suffix])}">{burst}</div>'
    return (f'<div class="card{"" if photo else " nophoto"}">{ribbon}{photo or burst}'
            f'<div class="label"><span class="name">{escape(offer.product_name)}</span> '
            f'<span class="pack">{escape(size)}</span></div></div>')


def _credits(offers) -> str:
    """Licences such as CC BY require the photographer to be named."""
    notes = [VAR_DIR / "images" / f"{o.image_file}.credit" for o in offers if o.image_file]
    text = "; ".join(dict.fromkeys(n.read_text(encoding="utf-8").strip() for n in notes if n.exists()))
    return f'<br><small>{escape(text)}</small>' if text else ""


def build_html(campaign, offers, fmt: str, background: Path | None = None) -> str:
    width, height = SIZES[fmt]
    store = getattr(offers[0], "store_name", "") or STORE_NAME
    words = TEXT[campaign.language]
    accent, fill = THEMES[campaign.style]
    if background:
        fill = f"url({_data_uri(background, MIMES[background.suffix])}) center/cover"
    columns = {"status": 1 if len(offers) <= 2 else 2, "square": 1 if len(offers) == 1 else 2,
               "landscape": len(offers)}[fmt]
    rows = -(-len(offers) // columns)
    big = {"status": 1.0, "square": 0.72, "landscape": 0.56}[fmt]
    # Scale card contents to the room each card gets.
    card = min(1.25, max(0.6, 3 / (rows + 0.6))) * {"status": 1.0, "square": 0.62, "landscape": 0.55}[fmt]
    pad = {"status": "90px 70px 80px", "square": "44px 60px 40px", "landscape": "24px 60px 20px"}[fmt]

    def px(value, scale=big):
        return f"{round(value * scale)}px"

    room = content_box(background, (width, height))[2] if background else width - 140
    headline_px = round(min(78 * big, max(52 * big, (room - 90 * big) / (max(len(campaign.headline), 1) * 0.62))))
    # With an AI background the products go inside its empty box; the heading and
    # dates go above and below it when there is room, otherwise inside it too.
    layout = ""
    if background:
        left, top, inner_w, inner_h = content_box(background, (width, height), _border(len(offers)))
        # The heading and dates may be wider than the items, so the store's name stays on one line.
        wide_left, _, wide, _ = content_box(background, (width, height))
        # A long headline or store name wraps, so estimate the heading's height.

        def lines(text, size):
            return math.ceil(len(text) * size * big / max(wide - 90 * big, 1)) or 1

        head_h = round(big * (48 + 46 * lines(store, 27) + 94 * lines(campaign.headline, 43)
                              + 41 * lines(campaign.body, 15)))
        foot_h = round(115 * big)
        # Use the box, plus the space above and below it for the heading and dates.
        edge, gap = round(40 * big), round(14 * big)
        stack_top = max(edge, top - head_h - gap)
        stack_bottom = min(height - edge, top + inner_h + foot_h + gap)
        cell_w = (inner_w - gap * (columns + 1)) / columns
        cell_h = (stack_bottom - stack_top - head_h - foot_h - gap * (rows + 1)) / rows
        card = max(0.3, min(1.8 if len(offers) == 1 else 1.5, cell_w / 295, cell_h / 430))
        # One column, so the three parts can never overlap or run off the poster.
        layout = (f".stack{{position:absolute;left:{wide_left}px;top:{stack_top}px;width:{wide}px;"
                  f"height:{stack_bottom - stack_top}px;display:flex;flex-direction:column;align-items:center;"
                  f"gap:{gap}px}}.head,.foot{{flex:none;width:100%}}"
                  f".grid{{align-self:center;width:{inner_w}px;margin:0;padding:0 {gap}px;gap:{gap}px}}")
    # The window in which every listed price holds.
    start, end = max(o.valid_from for o in offers), min(o.valid_until for o in offers)
    return f"""<!doctype html><meta charset="utf-8"><style>{_fonts()}
*{{margin:0;padding:0;box-sizing:border-box}}
body{{width:{width}px;height:{height}px;overflow:hidden;background:{fill};color:#0f172a;
 font-family:Helvetica,Arial,te,hi,sans-serif;display:flex;flex-direction:column;align-items:center;
 text-align:center;padding:{pad}}}
.panel{{background:#fffaebf2;border:{px(4)} solid #d4a017;border-radius:{px(40)};padding:{px(16)} {px(40)};
 box-shadow:0 8px 24px #0000002e;max-width:100%}}
.store{{font-size:{px(40)};font-weight:700;color:{accent};text-transform:uppercase;letter-spacing:1px}}
h1{{font-size:{headline_px}px;line-height:1.2;color:#facc15;-webkit-text-stroke:{px(14)} {accent};paint-order:stroke fill;
 text-shadow:0 {px(8)} 0 #00000040}}
p{{font-size:{px(30)};line-height:1.35}}
.grid{{flex:1;align-self:stretch;min-height:0;display:grid;grid-template-columns:repeat({columns},minmax(0,1fr));
 grid-auto-rows:minmax(0,1fr);gap:{px(26)};margin:{px(30)} 0}}
.card{{position:relative;background:#fff;border:{px(3)} solid #d4a017;border-radius:{px(30)};display:flex;
 flex-direction:column;align-items:center;justify-content:center;min-height:0;box-shadow:0 8px 20px #00000026}}
.photo{{flex:1;min-height:0;align-self:stretch;position:relative}}
.photo img{{position:absolute;inset:{px(14, card)};width:calc(100% - {px(28, card)});height:calc(100% - {px(28, card)});
 object-fit:contain}}
.ribbon{{position:absolute;top:-4px;left:{px(22, card)};z-index:2;background:#b91c1c;color:#fff;font-weight:700;
 font-size:{px(32, card)};line-height:1.1;padding:{px(12, card)} {px(12, card)} {px(30, card)};
 clip-path:polygon(0 0,100% 0,100% 100%,50% 78%,0 100%)}}
.nophoto .ribbon{{position:static;flex:none;clip-path:none;border-radius:{px(14, card)};
 padding:{px(6, card)} {px(22, card)};margin-bottom:{px(8, card)}}}
.nophoto .ribbon br{{display:none}}
.burst{{position:relative;width:{px(250, card)};height:{px(250, card)};flex:none;display:flex;flex-direction:column;
 align-items:center;justify-content:center}}
.photo .burst{{position:absolute;right:{px(-8, card)};bottom:0;transform:scale(.65);
 transform-origin:bottom right}}
.star{{position:absolute;inset:0;background:#d4a017;clip-path:polygon({_STAR});}}
.star::after{{content:"";position:absolute;inset:4%;background:#fffdf5;clip-path:polygon({_STAR})}}
.tag{{position:relative;background:#fde047;color:#dc2626;font-weight:700;font-size:{px(92, card)};line-height:1.05;
 padding:0 {px(8, card)};transform:rotate(-3deg);box-shadow:4px 4px 0 #dc2626}}
.tag.long{{font-size:{px(70, card)}}}
.was{{position:relative;font-size:{px(34, card)};color:#334155;margin-top:{px(12, card)}}}
.label{{flex:none;align-self:stretch;padding:{px(10, card)} {px(14, card)} {px(16, card)};line-height:1.2;
 overflow-wrap:anywhere}}
.name{{font-size:{px(36, card)};font-weight:700;color:{accent}}}
.pack{{font-size:{px(26, card)};color:#475569;white-space:nowrap}}
.foot{{font-size:{px(24)};line-height:1.45;padding:{px(10)} {px(30)}}}
{".card:last-child:nth-child(odd){grid-column:1/-1}" if columns == 2 else ""}
.plain{{display:contents}}
.head.banner{{background:{accent};border:{px(6)} solid #facc15;outline:{px(5)} solid {accent};padding:{px(14)} {px(24)} {px(18)}}}
.head.banner .store{{display:inline-block;background:#fffdf5;border-radius:99px;padding:{px(6)} {px(26)};
 font-size:{px(27)};letter-spacing:0;margin-bottom:{px(6)}}}
.head.banner h1{{color:#fde047;-webkit-text-stroke:0;text-transform:uppercase;text-shadow:{px(5)} {px(5)} 0 #00000055}}
.head.banner p{{color:#fffdf5}}
.head.band{{background:none;border:0;box-shadow:none;padding:0}}
.head.band .store{{background:#fffdf5;border-radius:{px(18)} {px(18)} 0 0;display:inline-block;
 padding:{px(8)} {px(30)};font-size:{px(33)}}}
.head.band h1{{background:#fde047;color:{accent};-webkit-text-stroke:0;text-shadow:none;text-transform:uppercase;
 padding:{px(8)} {px(20)};transform:rotate(-2deg);box-shadow:{px(10)} {px(10)} 0 {accent}}}
.head.band p{{display:inline-block;background:{accent};color:#fffdf5;border-radius:99px;margin-top:{px(14)};
 padding:{px(4)} {px(24)};font-size:{px(26)}}}
{".photo{display:flex;flex-direction:column;align-items:center}.photo img{position:static;flex:1;min-height:0}"
 ".photo .burst{position:relative;right:0;transform:none}" if len(offers) == 1 and fmt != "landscape" else ""}
{layout}
</style>
<div class="{"stack" if background else "plain"}">
<div class="panel head {getattr(campaign, "header", HEADERS[0])}"><div class="store">{escape(store)}</div><h1>{escape(campaign.headline)}</h1><p>{escape(campaign.body)}</p></div>
<div class="grid">{''.join(_card(o, words) for o in offers)}</div>
<div class="panel foot">{words['valid']}: {start:%d/%m/%Y} – {end:%d/%m/%Y}<br>{escape(campaign.terms)}{_credits(offers)}</div>
</div>"""


def render_png(html: str, fmt: str, target: Path) -> None:
    width, height = SIZES[fmt]
    with sync_playwright() as pw:
        try:
            browser = pw.chromium.launch(channel="chrome")
        except Exception:
            browser = pw.chromium.launch()
        try:
            page = browser.new_page(viewport={"width": width, "height": height}, java_script_enabled=False)
            page.route("**/*", lambda route: route.abort())  # nothing is fetched while drawing
            page.set_content(html, wait_until="load")
            page.screenshot(path=str(target))
        finally:
            browser.close()
