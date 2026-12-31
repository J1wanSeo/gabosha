"""Draw the logo: a plane taking off over the main gate of the university, beside the name.
The gate follows the real one. Its proportions were measured on a photo after undoing the perspective (width of the inverted V : its height = 2 : 1, right angle at the peak, post 1.69 times as high,
top turned to the left, two short bars on the right); only the strokes are thicker and the bars a little longer. This is not an official mark of the university. The name is set in the page's own font (Wanted Sans ExtraBold, OFL).
Usage: python scripts/make_logo.py     (needs fonttools) -> app/logo/lockup.svg, lockup-dark.svg, symbol.svg, symbol-light.svg, plane.txt (the plane alone, in a 100 x 100 box, also used on the globe)"""
import math, pathlib
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.ttLib import TTFont

NAVY, CORAL, WHITE = "#1F4B63", "#FF5C3E", "#fff"
root = pathlib.Path(__file__).resolve().parent.parent; out = root / "app/logo"

TOP, T = 1.694, .185                         # height of the post and thickness of the strokes; the V is 1 high and 2 wide, y points up
K = T * math.sqrt(2); IN = 2 - T             # height of a slanted stroke cut upright; left side of the post
GATE = [(0, 0), (1, 1), (IN, T), (IN, TOP - .16), (1.6, TOP - .16), (1.6, TOP), (2, TOP), (2, 1.475), (2.2, 1.475), (2.2, 1.35), (2, 1.35), (2, 1.215), (2.2, 1.215), (2.2, 1.09), (2, 1.09), (2, 0), (2 - K, 0), (1, 1 - K), (K, 0)]
U = 100 / TOP                                # the post fills a height of 100
GATE, WIDE = [(x * U, 100 - y * U) for x, y in GATE], 2.2 * U

# the plane seen from above, nose up, length about 1; then turned to fly along the left stroke of the gate
HALF = [(0, -.52), (.085, -.39), (.085, -.10), (.50, .17), (.50, .32), (.085, .18), (.085, .34), (.22, .44), (.22, .54), (0, .48)]
JET = HALF + [(-x, y) for x, y in HALF[-2:0:-1]]
turn = lambda size, cx, cy: [(cx + (x - y) * size * math.sqrt(.5), cy + (x + y) * size * math.sqrt(.5)) for x, y in JET]
OVER = turn(.86 * U, .55 * U, 100 - 1.24 * U)            # its place in the logo
_x, _y = zip(*turn(1, 0, 0)); _k = 100 / max(max(_x) - min(_x), max(_y) - min(_y))
PLANE = turn(_k, 50 - _k * (max(_x) + min(_x)) / 2, 50 - _k * (max(_y) + min(_y)) / 2)      # alone, centred in a 100 x 100 box
num = lambda v: f"{v:.1f}".rstrip("0").rstrip(".")


def lines(P):
    """Closed outline with the shortest commands."""
    d, (px, py) = f"M{num(P[0][0])} {num(P[0][1])}", P[0]
    for x, y in P[1:]: d += f"V{num(y)}" if x == px else f"H{num(x)}" if y == py else f"L{num(x)} {num(y)}"; px, py = x, y
    return d + "Z"


def name(x0, height=100, tight=30):
    """Outline of 가보샤, scaled so that the long vertical strokes fill the height."""
    f = TTFont(root / "app/vendor/font/WantedSans-ExtraBold.otf"); gs, cmap = f.getGlyphSet(), f.getBestCmap(); top, bottom = 1646, -192; k = height / (top - bottom); d, pen_x, right = "", x0 - 20 * k, 0
    for ch in "가보샤":
        p = DecomposingRecordingPen(gs); gs[cmap[ord(ch)]].draw(p)
        for op, pts in p.value:
            q = [(pen_x + x * k, (top - y) * k) for x, y in pts]; right = max([right] + [x for x, _ in q])
            d += {"moveTo": "M", "lineTo": "L", "curveTo": "C"}.get(op, "Z") + " ".join(f"{num(x)} {num(y)}" for x, y in q)
        pen_x += (gs[cmap[ord(ch)]].width - tight) * k
    return d, right


svg = lambda w, h, body: f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {num(w)} {num(h)}" role="img" aria-label="가보샤">{body}</svg>'
fill = lambda d, c, extra="": f'<path fill="{c}"{extra} d="{d}"/>'

if __name__ == "__main__":
    out.mkdir(parents=True, exist_ok=True); gate, over, plane = lines(GATE), lines(OVER), lines(PLANE); word, right = name(WIDE + 16)
    for tone, ink in (("", NAVY), ("-dark", WHITE)): (out / f"lockup{tone}.svg").write_text(svg(right, 100, fill(over, CORAL) + fill(gate, ink) + fill(word, ink)))
    for tone, tile, ink in (("", NAVY, WHITE), ("-light", WHITE, NAVY)): (out / f"symbol{tone}.svg").write_text(svg(100, 100, f'<rect width="100" height="100" rx="23" fill="{tile}"/><g transform="translate({num(50 - WIDE * .3)} 20) scale(.6)">' + fill(over, CORAL) + fill(gate, ink) + "</g>"))
    (out / "plane.txt").write_text(plane + "\n"); print(plane, "lockup", num(right), "x 100", {f.name: f.stat().st_size for f in sorted(out.glob("*.*"))})
