"""Salinas Environmental Crew logo.

Run:  python3 logo/make_logo.py
Out:  logo/salinas_logo.svg  +  logo/salinas_logo.png  (and a 3x PNG)

All text is converted to vector outlines, so the SVG looks the same
everywhere, even on machines without the font installed.

Requires: pip install drawsvg cairosvg fonttools
"""
from pathlib import Path

import drawsvg as dw
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

# ---------------------------------------------------------------- settings
OUT_DIR = Path(__file__).parent

TITLE = "SALINAS"
SUBTITLE = "ENVIRONMENTAL CREW"

# Inter weights available: Bold, ExtraBold, Black (heaviest)
TITLE_FONT = "/usr/share/fonts/opentype/inter/Inter-ExtraBold.otf"
SUBTITLE_FONT = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"

TITLE_CAP_HEIGHT = 120      # px height of the big letters
LETTER_GAP = -5             # px between big letters (negative = overlap)
PAIR_ADJUST = {             # extra px for specific letter pairs (+ looser, - tighter)
    "SA": -14,              # S + pointed A: pull in to fill the open space
    "LI": 9,                # straight stems need more air than diagonals
    "IN": 9,
}
KNOCKOUT = 2.5             # px white outline around each letter, so overlaps
                           # read as a clean cut (0 = letters merge)
SUBTITLE_CAP_HEIGHT = 26
SUBTITLE_TRACKING = "auto"  # "auto" = stretch to the title's width, or a px number
GAP_BETWEEN_LINES = 34

CUSTOM_A = "first"          # which A gets the V + triangle: "first", "all" or None
A_TRIANGLE_GAP = 7          # px gap between the V's legs and the triangle

A2_STYLE = "point"          # the other A(s): "point" (sharp, like the first A),
                            # "flat" (flat top, like S L I N) or "font" (Inter's own)
A2_FLAT_TOP = 14            # px width of the flat top when A2_STYLE = "flat"
A2_WIDTH = 124              # px width of the drawn A
A2_LEG_WEIGHT = 0.88        # diagonal thickness relative to the stems
A2_BAR = (0.17, 0.78)       # crossbar: bottom height (x cap height), thickness (x stem)

CUSTOM_S = True             # geometric S with flat top and bottom
S_WIDTH = 100               # px width of the custom S

INK = "#1f2d27"             # letters
ACCENT = "#d4a537"          # gold triangle inside the A
BACKGROUND = "#ffffff"      # set to None for a transparent background
PADDING = 50
KNOCK_COLOR = BACKGROUND or "#ffffff"

# ---------------------------------------------------------------- helpers


class Font:
    def __init__(self, path, cap_px):
        self.tt = TTFont(path)
        self.glyphs = self.tt.getGlyphSet()
        self.cmap = self.tt.getBestCmap()
        self.scale = cap_px / self.tt["OS/2"].sCapHeight

    def _glyph(self, ch):
        return self.glyphs[self.cmap[ord(ch)]]

    def advance(self, ch):
        return self._glyph(ch).width * self.scale

    def ink(self, ch):
        """(left, right) edges of the visible shape, relative to the origin."""
        bp = BoundsPen(self.glyphs)
        self._glyph(ch).draw(bp)
        if bp.bounds is None:  # space
            return 0, 0
        return bp.bounds[0] * self.scale, bp.bounds[2] * self.scale

    def path(self, ch, x, baseline):
        """SVG path data for one glyph, placed with its origin at (x, baseline)."""
        pen = SVGPathPen(self.glyphs)
        s = self.scale  # font units are y-up; SVG is y-down, so flip y
        self._glyph(ch).draw(TransformPen(pen, (s, 0, 0, -s, x, baseline)))
        return pen.getCommands()

    def stem(self):
        """Thickness of the vertical stroke of 'I', used to match custom letters."""
        left, right = self.ink("I")
        return right - left


def custom_a(x, baseline, width, height, stem, gap, halo=0):
    """Upside-down V (no crossbar) with a filled triangle tucked inside.

    With halo > 0, returns just the white knockout outline instead."""
    half = width / 2
    slope = height / half
    # horizontal leg thickness that gives the same visual weight as the stem
    k = (1 + 1 / slope ** 2) ** 0.5
    leg = stem * k
    apex_x = x + half
    top = baseline - height
    v = [x, baseline, apex_x, top, x + width, baseline,
         x + width - leg, baseline, apex_x, top + leg * slope, x + leg, baseline]
    inset = leg + gap * k
    tri = [x + inset, baseline, apex_x, top + inset * slope,
           x + width - inset, baseline]
    if halo:
        return [dw.Lines(*v, close=True, fill=KNOCK_COLOR, stroke=KNOCK_COLOR,
                         stroke_width=2 * halo, stroke_linejoin="miter")]
    return [dw.Lines(*v, close=True, fill=INK), dw.Lines(*tri, close=True, fill=ACCENT)]


def geometric_a(x, baseline, width, height, stem, flat_top, halo=0):
    """Straight-sided A with a crossbar; flat_top=0 gives a sharp point."""
    run = (width - flat_top) / 2
    slope = height / run
    leg = stem * A2_LEG_WEIGHT * (1 + 1 / slope ** 2) ** 0.5
    top = baseline - height

    def inner(h):  # x of the left/right inner edge at height h above baseline
        return x + leg + h / slope, x + width - leg - h / slope

    apex_h = (width / 2 - leg) * slope
    bar_lo = height * A2_BAR[0]
    bar_hi = bar_lo + stem * A2_BAR[1]
    lo_l, lo_r = inner(bar_lo)
    hi_l, hi_r = inner(bar_hi)
    p = dw.Path(fill=KNOCK_COLOR if halo else INK, fill_rule="evenodd",
                stroke=KNOCK_COLOR if halo else "none", stroke_width=2 * halo)
    p.M(x, baseline).L(x + run, top).H(x + run + flat_top).L(x + width, baseline)
    p.H(x + width - leg).L(lo_r, baseline - bar_lo).H(lo_l).L(x + leg, baseline).Z()
    if apex_h > bar_hi:  # the triangular hole above the crossbar
        p.M(hi_l, baseline - bar_hi).L(x + width / 2, baseline - apex_h)
        p.L(hi_r, baseline - bar_hi).Z()
    return [p]


def custom_s(x, baseline, width, height, stem, halo=0):
    """S built from flat bars joined by half-round turns (drawn as a thick stroke).

    With halo > 0, returns just the white knockout outline instead."""
    t = stem
    r = (height - t) / 4          # radius of each turn's centerline
    R = r + t / 2                 # outer radius
    top = baseline - height
    yt, ym, yb = top + t / 2, top + height / 2, baseline - t / 2
    p = dw.Path(stroke=KNOCK_COLOR if halo else INK, stroke_width=t + 2 * halo,
                fill="none")
    p.M(x + width + halo, yt).H(x + R)
    p.A(r, r, 0, 0, 0, x + R, ym)            # left turn
    p.H(x + width - R)
    p.A(r, r, 0, 0, 1, x + width - R, yb)    # right turn
    p.H(x - halo)
    return [p]


# ---------------------------------------------------------------- layout

tf = Font(TITLE_FONT, TITLE_CAP_HEIGHT)
sf = Font(SUBTITLE_FONT, SUBTITLE_CAP_HEIGHT)
stem = tf.stem()


def title_ink_width(ch):
    if ch == "S" and CUSTOM_S:
        return S_WIDTH
    if ch == "A" and A2_STYLE != "font":
        return A2_WIDTH
    left, right = tf.ink(ch)
    return right - left


if CUSTOM_A == "all":
    custom_a_at = {i for i, c in enumerate(TITLE) if c == "A"}
elif CUSTOM_A == "first" and "A" in TITLE:
    custom_a_at = {TITLE.index("A")}
else:
    custom_a_at = set()

def gap_after(i):
    return LETTER_GAP + PAIR_ADJUST.get(TITLE[i:i + 2], 0)


title_w = sum(title_ink_width(c) for c in TITLE) \
    + sum(gap_after(i) for i in range(len(TITLE) - 1))

# subtitle: measure ink edge to ink edge
sub_adv = sum(sf.advance(c) for c in SUBTITLE[:-1])
sub_first_l = sf.ink(SUBTITLE[0])[0]
sub_last_r = sf.ink(SUBTITLE[-1])[1]
sub_base_w = sub_adv + sub_last_r - sub_first_l
if SUBTITLE_TRACKING == "auto":
    track = (title_w - sub_base_w) / (len(SUBTITLE) - 1)
else:
    track = SUBTITLE_TRACKING
sub_w = sub_base_w + track * (len(SUBTITLE) - 1)

content_w = max(title_w, sub_w)
W = content_w + 2 * PADDING
H = TITLE_CAP_HEIGHT + GAP_BETWEEN_LINES + SUBTITLE_CAP_HEIGHT + 2 * PADDING

d = dw.Drawing(W, H)
if BACKGROUND:
    d.append(dw.Rectangle(0, 0, W, H, fill=BACKGROUND))

# title: place each letter by its visible edges so gaps are even.
# Each letter is drawn on top of a white outline of itself, so where letters
# overlap, the later one cuts a thin white line into the one before it.
baseline = PADDING + TITLE_CAP_HEIGHT
x = PADDING + (content_w - title_w) / 2
for i, c in enumerate(TITLE):
    w = title_ink_width(c)
    for halo in ([KNOCKOUT] if KNOCKOUT else []) + [0]:
        if i in custom_a_at:
            d.extend(custom_a(x, baseline, w, TITLE_CAP_HEIGHT, stem,
                              A_TRIANGLE_GAP, halo))
        elif c == "A" and A2_STYLE != "font":
            d.extend(geometric_a(x, baseline, w, TITLE_CAP_HEIGHT, stem,
                                 A2_FLAT_TOP if A2_STYLE == "flat" else 0, halo))
        elif c == "S" and CUSTOM_S:
            d.extend(custom_s(x, baseline, w, TITLE_CAP_HEIGHT, stem, halo))
        elif halo:
            d.append(dw.Path(tf.path(c, x - tf.ink(c)[0], baseline),
                             fill=KNOCK_COLOR, stroke=KNOCK_COLOR,
                             stroke_width=2 * halo))
        else:
            d.append(dw.Path(tf.path(c, x - tf.ink(c)[0], baseline), fill=INK))
    x += w + (gap_after(i) if i < len(TITLE) - 1 else 0)

# subtitle
baseline2 = baseline + GAP_BETWEEN_LINES + SUBTITLE_CAP_HEIGHT
x = PADDING + (content_w - sub_w) / 2 - sub_first_l
for c in SUBTITLE:
    if c != " ":
        d.append(dw.Path(sf.path(c, x, baseline2), fill=INK))
    x += sf.advance(c) + track

# ---------------------------------------------------------------- export
d.save_svg(str(OUT_DIR / "salinas_logo.svg"))
d.save_png(str(OUT_DIR / "salinas_logo.png"))
d.set_pixel_scale(3)
d.save_png(str(OUT_DIR / "salinas_logo@3x.png"))
print(f"wrote {OUT_DIR}/salinas_logo.svg  ({W:.0f} x {H:.0f})")
