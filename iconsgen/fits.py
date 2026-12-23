"""The fits: the tile shapes a themed pack actually ships, each one measured from a real launcher.

A fit is not decoration. It decides where the mark can sit, because the mark has to stay inside
the shape: a circle cuts a mark that was drawn for a rounded square, a teardrop cuts one corner
only, and a square never cuts anything. So a fit here is two things at once, the shape and the
bound the placement has to respect.

Every shape below is taken from a launcher's own definition, not drawn by eye:

- square, squircle, circle, rounded square and teardrop are the five adaptive icon masks Android
  itself ships. Launcher3 draws them in `IconShape.java` (Circle, RoundedSquare, TearDrop,
  Squircle), and AOSP documents the mask as an overlayable `config_icon_mask` path. The squircle
  is a cubic Bezier with control `r - r * ratio`, ratio 0.2; the teardrop is a rounded rectangle
  whose bottom-right corner is the only tight one (`radiusRatio` on the big corners); the rounded
  square takes a corner radius ratio.
  https://android.googlesource.com/platform/packages/apps/Launcher3/+/42a9ef0/src/com/android/launcher3/graphics/IconShape.java
  https://source.android.com/docs/core/display/adaptive-icons
- Nova Launcher offers twelve shapes: round, squircle, rounded square, square, teardrop, and then
  flower, pentagon, heptagon, octagon and the rest of the Android 11 Pixel Themes set.
  https://www.xda-developers.com/nova-launcher-6-2-13-beta-adds-adaptive-icon-shapes-inspired-android-11/
- Smart Launcher ships five basic shapes and twenty more behind its Feature Pack.
  https://docs.smartlauncher.net/products/faq/personalization/glossary
- Samsung's Good Lock Theme Park, which is what this pack is applied with, offers the shape as a
  per-theme choice and names squircle, circle and teardrop as the ones people pick.
  https://www.makeuseof.com/how-to-change-app-icon-shapes-samsung/
- Lawnchair models a fit as four corner arcs with individual scales, which is how one
  implementation produces both the squircle and the teardrop.
  https://github.com/LawnchairLauncher/lawnchair/blob/c868e32/src/app/lawnchair/icons/shape/IconShape.kt

Left out on purpose: flower, pentagon, heptagon, octagon and the other Pixel Themes shapes. They
are in Nova's list, but no themed pack ships them, and at 120 px a five- or eight-sided tile cuts
every mark's corners and reads as a sticker, not an icon. They are shapes for a phone's theme
picker, not for a pack.
"""
from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np
from PIL import Image, ImageDraw

SS = 4                       # supersample, the same convention as the pass
_CACHE: dict = {}


def _arc(cx, cy, r, a0, a1, n=40):
    return [(cx + r * math.cos(a), cy + r * math.sin(a))
            for a in np.linspace(a0, a1, n)]


def _fill(points, size):
    """A closed polygon in tile fractions -> a coverage mask at `size`."""
    S = size * SS
    m = Image.new('L', (S, S), 0)
    pts = [(x * (S - 1), y * (S - 1)) for x, y in points]
    ImageDraw.Draw(m).polygon(pts, fill=255)
    return np.asarray(m.resize((size, size), Image.BOX)).astype(np.float32) / 255.0


def round_rect(radii, size):
    """A rectangle with four corner radii, (top-left, top-right, bottom-right, bottom-left).

    A uniform radius goes through PIL's own rounded rectangle, so a shape that has been shipping
    keeps its exact pixels; only the mixed-radius shapes are built as a polygon.
    """
    tl, tr, br, bl = radii
    if len(set(radii)) == 1:
        S = size * SS
        m = Image.new('L', (S, S), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, S - 1, S - 1], radius=int(tl * S), fill=255)
        return np.asarray(m.resize((size, size), Image.BOX)).astype(np.float32) / 255.0
    p = [(tl, 0.0)]
    p += [(1.0 - tr, 0.0)]
    if tr:
        p += _arc(1.0 - tr, tr, tr, -math.pi / 2, 0.0)
    p += [(1.0, 1.0 - br)]
    if br:
        p += _arc(1.0 - br, 1.0 - br, br, 0.0, math.pi / 2)
    p += [(bl, 1.0)]
    if bl:
        p += _arc(bl, 1.0 - bl, bl, math.pi / 2, math.pi)
    p += [(0.0, tl)]
    if tl:
        p += _arc(tl, tl, tl, math.pi, 1.5 * math.pi)
    return _fill(p, size)


def _bezier(p0, p1, p2, p3, n=40):
    return [((1 - t) ** 3 * p0[0] + 3 * (1 - t) ** 2 * t * p1[0]
             + 3 * (1 - t) * t * t * p2[0] + t ** 3 * p3[0],
             (1 - t) ** 3 * p0[1] + 3 * (1 - t) ** 2 * t * p1[1]
             + 3 * (1 - t) * t * t * p2[1] + t ** 3 * p3[1])
            for t in np.linspace(0, 1, n)]


def squircle(size, ratio=0.2):
    """Launcher3's Squircle: four cubic curves, control = r - r * ratio, r = half the tile."""
    r = 0.5
    c = r - r * ratio
    p = []
    p += _bezier((0.5, 0.0), (0.5 - c, 0.0), (0.0, 0.5 - c), (0.0, 0.5))
    p += _bezier((0.0, 0.5), (0.0, 0.5 + c), (0.5 - c, 1.0), (0.5, 1.0))
    p += _bezier((0.5, 1.0), (0.5 + c, 1.0), (1.0, 0.5 + c), (1.0, 0.5))
    p += _bezier((1.0, 0.5), (1.0, 0.5 - c), (0.5 + c, 0.0), (0.5, 0.0))
    return _fill(p, size)


def circle(size):
    return round_rect((0.5, 0.5, 0.5, 0.5), size)


def normalise(cov, size):
    """Scale a shape so its own box fills the tile, and centre that box.

    A polygon inscribed in the tile's circle leaves a gap along one axis: a pentagon with a
    vertex up is 0.95 wide and 0.91 tall, so it reads as sitting high. Launchers draw these
    shapes to fill the box, so the box is what gets normalised here, not the shape.
    """
    ys, xs = np.nonzero(cov > 0.5)
    if len(xs) == 0:
        return cov
    w = (xs.max() - xs.min() + 1) / float(size)
    h = (ys.max() - ys.min() + 1) / float(size)
    k = 1.0 / max(w, h)
    cx = (xs.min() + xs.max() + 1) / 2.0
    cy = (ys.min() + ys.max() + 1) / 2.0
    im = Image.fromarray((cov * 255).astype(np.uint8))
    nw = max(1, int(round(size * k)))
    im = im.resize((nw, nw), Image.LANCZOS)
    out = Image.new('L', (size, size), 0)
    out.paste(im, (int(round(size / 2.0 - nw / 2.0)), int(round(size / 2.0 - nw / 2.0))))
    # the shape inside the pasted square is not itself centred, so the box is moved, not the image
    a = np.asarray(out) > 127
    ys, xs = np.nonzero(a)
    dx = int(round(size / 2.0 - (xs.min() + xs.max() + 1) / 2.0))
    dy = int(round(size / 2.0 - (ys.min() + ys.max() + 1) / 2.0))
    if dx or dy:
        out = Image.fromarray(np.roll(np.roll(np.asarray(out), dy, axis=0), dx, axis=1))
    return np.asarray(out, np.float32) / 255.0


def polar(size, radius_of, n=720):
    """A shape given as a radius per angle, measured from the centre, in tile fractions."""
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        r = radius_of(t)
        pts.append((0.5 + r * math.cos(t), 0.5 + r * math.sin(t)))
    return _fill(pts, size)


def superellipse(n, size, steps=1440):
    """|x/a|^n + |y/b|^n = 1, sampled as a polar curve: Apple's icon shape, per its analysts.

    At n = 2 this is a circle, at n = 4 the shape designers call a squircle, and iOS 7's icons are
    the case n is around 5. It is sampled rather than approximated by Bezier, which is the
    difference between this fit and the Launcher3 squircle above.
    """
    def radius(t):
        c, s2 = abs(math.cos(t)), abs(math.sin(t))
        return 0.5 / ((c ** n + s2 ** n) ** (1.0 / n))
    return polar(size, radius, steps)


def polygon(sides, size):
    """A regular polygon whose vertices touch the tile edge, which is how a launcher fits one."""
    pts = [(0.5 + 0.5 * math.cos(2 * math.pi * i / sides - math.pi / 2),
            0.5 + 0.5 * math.sin(2 * math.pi * i / sides - math.pi / 2)) for i in range(sides)]
    return _fill(pts, size)


def capsule(width, size):
    """A vertical capsule: a rectangle with semicircular ends, width as a fraction of the tile."""
    S = size * SS
    m = Image.new('L', (S, S), 0)
    x0 = int(round((0.5 - width / 2) * (S - 1)))
    x1 = int(round((0.5 + width / 2) * (S - 1)))
    ImageDraw.Draw(m).rounded_rectangle([x0, 0, x1, S - 1], radius=int((x1 - x0) / 2), fill=255)
    return np.asarray(m.resize((size, size), Image.BOX)).astype(np.float32) / 255.0


@dataclass(frozen=True)
class Fit:
    name: str
    kind: str                                  # square | rounded | squircle | teardrop
    radii: tuple = (0.0, 0.0, 0.0, 0.0)
    ratio: float = 0.2                         # squircle, capsule
    sides: int = 5                             # polygon, flower
    exponent: float = 5.0                      # superellipse
    used_by: str = ''
    why: str = ''
    source: str = ''

    def coverage(self, size):
        key = (self.name, size, self.radii, self.ratio)
        hit = _CACHE.get(key)
        if hit is not None:
            return hit
        if self.kind == 'square':
            cov = round_rect((0.0, 0.0, 0.0, 0.0), size)
        elif self.kind == 'rounded':
            cov = round_rect(self.radii, size)
        elif self.kind == 'teardrop':
            cov = round_rect(self.radii, size)
        elif self.kind == 'squircle':
            cov = squircle(size, self.ratio)
        elif self.kind == 'superellipse':
            cov = superellipse(self.exponent, size)
        elif self.kind == 'circle':
            cov = circle(size)
        elif self.kind == 'polygon':
            cov = normalise(polygon(self.sides, size), size)
        elif self.kind == 'flower':
            cov = normalise(polar(size, lambda t: 0.5 * (0.80 + 0.20 * math.cos(self.sides * t))),
                            size)
        elif self.kind == 'arch':
            cov = polar(size, lambda t: 0.5 if math.sin(t) < 0 else
                        0.5 / max(abs(math.cos(t)), 1e-6) if abs(math.cos(t)) > 1e-6 else 0.5)
        elif self.kind == 'capsule':
            cov = capsule(self.ratio, size)
        elif self.kind == 'blob':
            cov = normalise(polar(size, lambda t: 0.5 * (0.94 + 0.06 * math.cos(3 * t + 0.7))),
                            size)
        else:
            raise ValueError('unknown fit kind %r' % (self.kind,))
        _CACHE[key] = cov
        return cov

    def bound(self, size):
        """The interior a mark has to stay inside: the shape, without the cut edge."""
        return self.coverage(size) > 0.5

    def straight_fraction(self, n=256):
        """How much of the boundary is a straight run along an axis, measured on the mask.

        A square is about 1.0, a circle a few percent, the pack's own tile about a quarter. The
        engraving's cut edge uses it: a cut reads as a cut on a straight run and as a torn rim on
        a curve. Measured from the gradient of the shape, so the number is the shape's own.
        """
        key = ('straight', self.name, self.radii, self.ratio, self.exponent)
        hit = _CACHE.get(key)
        if hit is not None:
            return hit
        # padded, so a shape that fills the tile still has a boundary to measure
        m = np.pad(self.coverage(n).astype(np.float32), 1)
        gy = np.zeros_like(m)
        gx = np.zeros_like(m)
        gy[1:-1, :] = m[2:, :] - m[:-2, :]
        gx[:, 1:-1] = m[:, 2:] - m[:, :-2]
        edge = (np.abs(gx) + np.abs(gy)) > 0.3
        if edge.sum() < 16:
            _CACHE[key] = 0.0
            return 0.0
        ax, ay = np.abs(gx)[edge], np.abs(gy)[edge]
        lo = np.minimum(ax, ay)
        hi = np.maximum(ax, ay) + 1e-6
        frac = float(((lo / hi) < 0.25).mean())
        _CACHE[key] = frac
        return frac

    def safe_box(self, n=256):
        """The largest centred square that fits inside the shape, measured, not asserted."""
        key = ('safe', self.name, self.radii, self.ratio)
        hit = _CACHE.get(key)
        if hit is not None:
            return hit
        m = self.coverage(n) > 0.5
        lo, hi = 0.0, 1.0
        for _ in range(24):
            mid = (lo + hi) / 2
            k = int(round((0.5 - mid / 2) * n))
            e = int(round((0.5 + mid / 2) * n))
            if m[k:e, k:e].all():
                lo = mid
            else:
                hi = mid
        _CACHE[key] = lo
        return lo


PACK = Fit('pack', 'rounded', (0.400,) * 4,
           used_by='this pack, measured',
           why='the tile the Glassify pack already ships, so a rebuilt icon keeps the pack it '
               'replaces: best rounded-rect fit over five of its tiles, IoU 0.986',
           source='measured from Glassify-Dark-v3.1.0.apk, docs/icon-design.md section 13')

SQUARE = Fit('square', 'square',
             used_by='AOSP config_icon_mask default path; Nova "Square"; Lawnchair',
             why='the mask Android itself uses when a device ships no overlay, and the base every '
                 'other shape is a rounding of; nothing is cut, so a mark keeps its own corners',
             source='Launcher3 IconShape.Square, config_icon_mask "M50,0L100,0 100,100 0,100 0,0z"')

ROUNDED_SQUARE = Fit('rounded-square', 'rounded', (0.15,) * 4,
                     used_by='AOSP RoundedSquare; Nova "Rounded square"; Lawnchair; most themed packs',
                     why='the shape most packs settle on: enough rounding to look drawn, not enough '
                         'to eat a mark that reaches its corners',
                     source='Launcher3 IconShape.RoundedSquare(radiusRatio 0.15)')

SQUIRCLE = Fit('squircle', 'squircle', ratio=0.2,
               used_by='Samsung One UI default; AOSP Squircle; Nova; Lawnchair',
               why='the shape a Galaxy phone shows by default, which is the device this pack runs '
                   'on: a square whose sides bow outward instead of a rectangle with arcs',
               source='Launcher3 IconShape.Squircle, control = r - r*0.2')

CIRCLE_FIT = Fit('circle', 'circle',
                 used_by='AOSP Circle; Nova "Round"; Smart Launcher; Lawnchair; ThemePark',
                 why='the strictest common fit: its inscribed square is 0.707 of the tile, so a '
                     'mark drawn for a rounded square has to come down to stay whole',
                 source='Launcher3 IconShape.Circle')

TEARDROP = Fit('teardrop', 'teardrop', (0.5, 0.5, 0.15, 0.5),
               used_by='AOSP TearDrop; Samsung ThemePark; Nova; Lawnchair',
               why='three corners at the full radius and one tight, bottom-right; the only '
                   'asymmetric shape any of these launchers ships, and the one a mark has to be '
                   're-centred for rather than merely shrunk into',
               source='Launcher3 IconShape.TearDrop(radiusRatio 0.3 -> 0.15 of the tile)')

# The Pixel Themes set. Android 11 DP4 added a hexagon and a quatrefoil; Nova 6.2.13 brought
# Flower, Pebble, Pentagon, two Hexagon orientations, Heptagon and Octagon across, and 6.2.14
# added Vessel and Cropped. They are shapes for a phone's theme picker rather than for a pack,
# which is why they were left out first. They ship now because the owner looked at them rendered
# and asked for all eight, so they are here with what each one costs.
#   https://www.androidpolice.com/2020/09/03/nova-launcher-beta-adds-android-11s-quirky-flower-and-hexagon-icon-shapes-apk-download/
#   https://9to5google.com/2020/05/06/android-11-dp4-icon-shapes-launcher/
FLOWER = Fit('flower', 'flower', sides=5,
             used_by='Pixel Themes / Nova "Flower"',
             why='five lobes; the newest shape any launcher ships, and the one that cuts a mark '
                 'hardest: its safe box is the smallest in the set',
             source='Nova 6.2.13, Android 11 DP4')

PENTAGON = Fit('pentagon', 'polygon', sides=5,
               used_by='Pixel Themes / Nova "Pentagon"',
               why='an odd number of sides, so the tile has no left-right symmetry to sit a mark '
                   'against; the mark keeps its own centre and the shape takes the corners',
               source='Nova 6.2.13, Android 11 DP4')

HEXAGON = Fit('hexagon', 'polygon', sides=6,
              used_by='Pixel Themes / Nova "Hexagon"',
              why='six sides, vertices top and bottom; the flat sides take the left and right of '
                  'a wide mark',
              source='Nova 6.2.13, Android 11 DP4')

HEPTAGON = Fit('heptagon', 'polygon', sides=7,
               used_by='Pixel Themes / Nova "Heptagon"',
               why='seven sides: the least symmetric polygon in the set, and the one where the '
                   'angles land nearest a mark stroke',
               source='Nova 6.2.13, Android 11 DP4')

OCTAGON = Fit('octagon', 'polygon', sides=8,
              used_by='Pixel Themes / Nova "Octagon"',
              why='eight sides, four of them cutting the corners a square mark would have used',
              source='Nova 6.2.13, Android 11 DP4')

ARCH = Fit('arch', 'arch',
           used_by='the engine\'s own; nearest launcher relative is Nova "Vessel"',
           why='a round top on straight sides. No launcher ships this exact shape under this '
               'name; it is here because the owner picked it off the sheet, and its cost is a '
               'mark that has to sit lower to stay inside the dome',
           source='engine, chosen by the owner from the rendered sheet')

CAPSULE = Fit('capsule', 'capsule', ratio=0.60,
              used_by='the engine\'s own; the idea a few novelty packs sell as a capsule tile',
              why='a vertical capsule, narrower than the tile: it takes width from every mark, '
                  'which is why it needs the largest correction of the set',
              source='engine, chosen by the owner from the rendered sheet')

BLOB = Fit('blob', 'blob',
           used_by='the engine\'s own; nearest launcher relative is Nova "Pebble"',
           why='an organic outline, not a polygon: no straight run anywhere, so a mark is cut '
               'wherever it reaches the edge',
           source='engine, chosen by the owner from the rendered sheet')

IOS_SUPERELLIPSE = Fit('ios-superellipse', 'superellipse', exponent=5.0,
                       used_by='Apple, iOS 7 and later',
                       why='the superellipse, sampled from |x/a|^n + |y/b|^n = 1 at n = 5, which is '
                           'the exponent designers converged on for the iOS 7 icon. It is a '
                           'different curve from the Launcher3 squircle: the sides bow, the '
                           'corners turn more gradually, and its safe box is larger',
                       source='Marc Edwards\' formula, as analysed by Apply Pixels and Figma; '
                              'see styles/engrave-ink/fits.md')

ROUNDED_020 = Fit('rounded-square-020', 'rounded', (0.20,) * 4,
                  used_by='packs that round a little harder than AOSP',
                  why='the same mechanism as the shipped rounded square with a bigger radius: '
                      'worth having as a name when a specific pack is the target',
                  source='the engine, on the rounded-square mechanism')

ROUNDED_025 = Fit('rounded-square-025', 'rounded', (0.25,) * 4,
                  used_by='packs that round a lot harder',
                  why='the last radius before a rounded square starts reading as a squircle: at '
                      '0.25 the corner is a quarter of the tile',
                  source='the engine, on the rounded-square mechanism')

FITS = {f.name: f for f in (PACK, SQUARE, ROUNDED_SQUARE, SQUIRCLE, CIRCLE_FIT, TEARDROP,
                            FLOWER, PENTAGON, HEXAGON, HEPTAGON, OCTAGON, ARCH, CAPSULE, BLOB,
                            IOS_SUPERELLIPSE, ROUNDED_020, ROUNDED_025)}

LEFT_OUT = {
    'flower': 'Nova and Pixel Themes ship it; no themed pack does, and five petals cut every '
              'mark corner at drawer size',
    'pentagon': 'Nova ships it; an odd number of sides breaks the left-right symmetry every '
                'mark is drawn with',
    'heptagon': 'Nova ships it; same symmetry problem, worse at 120 px',
    'octagon': 'Nova ships it; eight sides read as a stop sign, and it clips marks at 8 points',
}


LATER = {
    'ios-superellipse': Fit('ios-superellipse', 'squircle', ratio=0.33,
                            used_by='iOS, if the curve is Apple\'s own'),
    'rounded-square-020': Fit('rounded-square-020', 'rounded', (0.20,) * 4,
                              used_by='packs that round a little harder'),
    'rounded-square-025': Fit('rounded-square-025', 'rounded', (0.25,) * 4,
                              used_by='packs that round a lot harder'),
}


def get(name):
    try:
        return FITS[name]
    except KeyError:
        raise KeyError('no fit %r; known: %s' % (name, ', '.join(sorted(FITS))))


def names():
    return sorted(FITS)
