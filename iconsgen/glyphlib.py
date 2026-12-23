"""icons-gen: original glyphs drawn by code, composed with a plate style.

Unit space: everything is drawn on a 0..1 square, y down, then rasterised at
size*SS and downsampled. A glyph is data: a list of primitives.
"""
from PIL import Image, ImageDraw

SS = 4          # supersample factor


class Canvas:
    """Draws primitives into a supersampled L mask."""

    def __init__(self, size):
        self.size = size
        self.px = size * SS
        self.im = Image.new('L', (self.px, self.px), 0)
        self.d = ImageDraw.Draw(self.im)

    # --- helpers -----------------------------------------------------
    def _p(self, pt):
        return (pt[0] * self.px, pt[1] * self.px)

    def _w(self, w):
        return max(1, int(round(w * self.px)))

    # --- primitives --------------------------------------------------
    def line(self, pts, w=0.055):
        pts = [self._p(p) for p in pts]
        self.d.line(pts, fill=255, width=self._w(w), joint='curve')
        r = self._w(w) / 2
        for p in (pts[0], pts[-1]):
            self.d.ellipse([p[0] - r, p[1] - r, p[0] + r, p[1] + r], fill=255)

    def poly(self, pts):
        self.d.polygon([self._p(p) for p in pts], fill=255)

    def circle(self, c, r):
        x, y = self._p(c)
        rr = r * self.px
        self.d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=255)

    def ring(self, c, r, w=0.055):
        x, y = self._p(c)
        rr = r * self.px
        self.d.ellipse([x - rr, y - rr, x + rr, y + rr], outline=255, width=self._w(w))

    def rrect(self, box, rad, w=None):
        x0, y0 = self._p(box[0:2])
        x1, y1 = self._p(box[2:4])
        rr = rad * self.px
        if w is None:
            self.d.rounded_rectangle([x0, y0, x1, y1], radius=rr, fill=255)
        else:
            self.d.rounded_rectangle([x0, y0, x1, y1], radius=rr, outline=255, width=self._w(w))

    def arc(self, c, r, a0, a1, w=0.055):
        x, y = self._p(c)
        rr = r * self.px
        self.d.arc([x - rr, y - rr, x + rr, y + rr], a0, a1, fill=255, width=self._w(w))

    def pie(self, c, r, a0, a1):
        x, y = self._p(c)
        rr = r * self.px
        self.d.pieslice([x - rr, y - rr, x + rr, y + rr], a0, a1, fill=255)

    def erase_circle(self, c, r):
        x, y = self._p(c)
        rr = r * self.px
        self.d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=0)

    def erase_poly(self, pts):
        self.d.polygon([self._p(p) for p in pts], fill=0)

    def band(self, center, radius, a0, a1, thickness, ears=0.0, steps=64):
        """A curved band (a stroke that follows an arc), as a filled polygon."""
        import math
        cx, cy = center
        inner, outer = [], []
        for i in range(steps + 1):
            a = math.radians(a0 + (a1 - a0) * i / steps)
            r0 = radius - thickness / 2
            r1 = radius + thickness / 2
            inner.append((cx + r0 * math.cos(a), cy + r0 * math.sin(a)))
            outer.append((cx + r1 * math.cos(a), cy + r1 * math.sin(a)))
        self.poly(inner + outer[::-1])
        if ears:
            for a in (a0, a1):
                ar = math.radians(a)
                self.circle((cx + radius * math.cos(ar), cy + radius * math.sin(ar)), ears)

    def mask(self, size):
        return self.im.resize((size, size), Image.LANCZOS)


def draw(glyph_fn, size):
    c = Canvas(size)
    glyph_fn(c)
    return c.mask(size)
