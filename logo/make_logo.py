"""Salinas Environmental Crew logo.

Run:  python3 logo/make_logo.py
Out:  logo/salinas_logo.svg  +  logo/salinas_logo.png  (and a 2x PNG)

All text is converted to vector outlines, so the SVG looks the same
everywhere, even on machines without the font installed.

Requires: pip install drawsvg cairosvg fonttools
"""
from pathlib import Path

import drawsvg as dw
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont

# ---------------------------------------------------------------- settings
OUT_DIR = Path(__file__).parent

TITLE = "SALINAS"
SUBTITLE = "ENVIRONMENTAL CREW"

TITLE_FONT = "/usr/share/fonts/opentype/inter/Inter-Black.otf"
SUBTITLE_FONT = "/usr/share/fonts/opentype/inter/Inter-SemiBold.otf"

TITLE_CAP_HEIGHT = 120      # px height of the big letters
TITLE_TRACKING = 10         # extra px between big letters
SUBTITLE_CAP_HEIGHT = 26
SUBTITLE_TRACKING = 9.5     # wide spacing so it spans the title
GAP_BETWEEN_LINES = 34

CUSTOM_A = True             # draw every "A" as an upside-down V + triangle
A_WIDTH_FACTOR = 1.0        # 1.0 = same width as the font's own A
A_TRIANGLE_GAP = 7          # px gap between the V's legs and the triangle

INK = "#1f2d27"             # letters
ACCENT = "#3f9b4a"          # the triangle inside the A
BACKGROUND = "#ffffff"      # set to None for a transparent background
PADDING = 50

# ---------------------------------------------------------------- helpers


class Font:
    def __init__(self, path):
        self.tt = TTFont(path)
        self.glyphs = self.tt.getGlyphSet()
        self.cmap = self.tt.getBestCmap()
        self.cap = self.tt["OS/2"].sCapHeight

    def scale_for(self, cap_px):
        return cap_px / self.cap

    def advance(self, ch, scale):
        return self.glyphs[self.cmap[ord(ch)]].width * scale

    def path(self, ch, x, baseline, scale):
        """SVG path data for one glyph, placed with its origin at (x, baseline)."""
        pen = SVGPathPen(self.glyphs)
        # font units are y-up; SVG is y-down, so flip y
        self.glyphs[self.cmap[ord(ch)]].draw(
            TransformPen(pen, (scale, 0, 0, -scale, x, baseline)))
        return pen.getCommands()

    def stem_width(self, scale):
        """Width of the vertical stroke of 'I', used to match the custom A."""
        from fontTools.pens.boundsPen import BoundsPen
        bp = BoundsPen(self.glyphs)
        self.glyphs[self.cmap[ord("I")]].draw(bp)
        return (bp.bounds[2] - bp.bounds[0]) * scale


def custom_a(x, baseline, width, height, stem, gap):
    """Upside-down V (no crossbar) with a filled triangle tucked inside.

    Returns (v_polygon_points, triangle_points).
    """
    half = width / 2
    slope = height / half                  # rise per px of run along a leg
    # horizontal leg thickness that gives the same visual weight as the stem
    leg = stem * (1 + 1 / slope ** 2) ** 0.5
    apex_x = x + half
    top = baseline - height

    v = [
        x, baseline,                                   # outer left foot
        apex_x, top,                                   # outer apex
        x + width, baseline,                           # outer right foot
        x + width - leg, baseline,                     # inner right foot
        apex_x, top + leg * slope,                     # inner apex
        x + leg, baseline,                             # inner left foot
    ]

    inset = leg + gap * (1 + 1 / slope ** 2) ** 0.5    # keep gap even along legs
    tri = [
        x + inset, baseline,
        apex_x, top + inset * slope,
        x + width - inset, baseline,
    ]
    return v, tri


# ---------------------------------------------------------------- layout

title_font = Font(TITLE_FONT)
sub_font = Font(SUBTITLE_FONT)
ts = title_font.scale_for(TITLE_CAP_HEIGHT)
ss = sub_font.scale_for(SUBTITLE_CAP_HEIGHT)
stem = title_font.stem_width(ts)

# measure the title
def a_width():
    return title_font.advance("A", ts) * A_WIDTH_FACTOR

title_w = sum((a_width() if (c == "A" and CUSTOM_A) else title_font.advance(c, ts))
              for c in TITLE) + TITLE_TRACKING * (len(TITLE) - 1)
sub_w = sum(sub_font.advance(c, ss) for c in SUBTITLE) \
    + SUBTITLE_TRACKING * (len(SUBTITLE) - 1)

content_w = max(title_w, sub_w)
W = content_w + 2 * PADDING
H = TITLE_CAP_HEIGHT + GAP_BETWEEN_LINES + SUBTITLE_CAP_HEIGHT + 2 * PADDING

d = dw.Drawing(W, H)
if BACKGROUND:
    d.append(dw.Rectangle(0, 0, W, H, fill=BACKGROUND))

# title
baseline = PADDING + TITLE_CAP_HEIGHT
x = PADDING + (content_w - title_w) / 2
for c in TITLE:
    if c == "A" and CUSTOM_A:
        w = a_width()
        # Inter's own A has ~3% side bearing; trim it so spacing matches
        sb = w * 0.03
        v, tri = custom_a(x + sb, baseline, w - 2 * sb, TITLE_CAP_HEIGHT,
                          stem, A_TRIANGLE_GAP)
        d.append(dw.Lines(*v, close=True, fill=INK))
        d.append(dw.Lines(*tri, close=True, fill=ACCENT))
        x += w
    else:
        d.append(dw.Path(title_font.path(c, x, baseline, ts), fill=INK))
        x += title_font.advance(c, ts)
    x += TITLE_TRACKING

# subtitle
baseline2 = baseline + GAP_BETWEEN_LINES + SUBTITLE_CAP_HEIGHT
x = PADDING + (content_w - sub_w) / 2
for c in SUBTITLE:
    if c != " ":
        d.append(dw.Path(sub_font.path(c, x, baseline2, ss), fill=INK))
    x += sub_font.advance(c, ss) + SUBTITLE_TRACKING

# ---------------------------------------------------------------- export
d.save_svg(str(OUT_DIR / "salinas_logo.svg"))
d.save_png(str(OUT_DIR / "salinas_logo.png"))
d.set_pixel_scale(3)
d.save_png(str(OUT_DIR / "salinas_logo@3x.png"))
print(f"wrote {OUT_DIR}/salinas_logo.svg  ({W:.0f} x {H:.0f})")
