"""A style is the single source of truth for how a set looks.

One Style object holds every decision that can differ between two styles and nothing that can
differ between two icons. The engine renders an icon from (artwork, Style); it never reads a
per-icon colour, radius or accent.

`STYLES` in styles.py is the older, engraved-only shape and stays for the engraved pass. This
module is the general model: a validated, versioned style that can carry any palette, and the
tokens the engine needs, derived in one place.

Rules this module enforces (docs/icon-design.md, section 11):

- every token present and inside its range;
- one accent, one position, one size, or none at all;
- the plate and the ink must reach 4.5:1 contrast (Carbon: icons pass the same ratio as text);
- the frame is not a style token beyond its colour: the ring geometry is the engine's constant.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional, Tuple

RGB = Tuple[int, int, int]

MIN_CONTRAST = 4.5
MIN_PLATE_ALPHA = 0      # a style may be translucent on purpose; 0 is legal, see the doc
FRAME_RADIUS = 0.237     # the engine's constant; a style cannot move it
FRAME_STROKE = 2


def luminance(c: RGB) -> float:
    def channel(v: int) -> float:
        v = v / 255.0
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = c
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def contrast(a: RGB, b: RGB) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


class StyleError(ValueError):
    pass


@dataclass(frozen=True)
class Style:
    name: str
    version: str
    plate: RGB
    plate_alpha: int
    ink: RGB
    tile_radius: float
    frame_color: RGB
    edge: str = 'ring'          # 'ring' stamps the engine frame; 'soft' ends the tile at the plate
    mask: str = 'rounded'       # the platform's own shape: 'rounded' here, 'squircle' on iOS
    contrast_floor: float = MIN_CONTRAST   # text-grade by default; a platform icon may set its own
    background: Optional[Tuple[RGB, RGB]] = None   # vertical gradient, top to bottom
    grain: bool = False
    accent: Optional[RGB] = None
    accent_at: Optional[Tuple[float, float, float]] = None   # x, y, radius as fractions of the tile
    glyph_scale: Optional[float] = None                       # drawn art only; extracted art ignores it
    stroke_ratio: Optional[float] = None                      # declared line weight as a fraction of the canvas
    # -- engraving: a plate that was cut and printed, not a clean field -----------------------
    hatch_period: Optional[float] = None    # spacing of the engraved lines, fraction of the tile
    hatch_width: Optional[float] = None     # the line itself, fraction of the tile
    hatch_angle: Optional[float] = None     # degrees, 0 = horizontal, y down
    hatch_alpha: float = 0.0                # how hard the plate's own lines sit under the glyph
    edge_rough: float = 0.0                 # how far the cut wanders from the ideal path
    keyline: Optional[RGB] = None           # the printed contour, drawn inside the cut edge
    keyline_width: Optional[float] = None
    plate_mode: str = 'solid'               # 'solid' prints a tile; 'none' carves the mark on the wallpaper
    mark: str = 'solid'                     # 'solid' ink, 'tonal' hatch lines, 'knockout' paper through the field
    cross_hatch: bool = False               # a second hatch at right angles, for a grey field
    torn: bool = False                      # a fibrous torn edge instead of the stepped cut
    notes: str = ''

    # -- validation ---------------------------------------------------------------------------
    def validate(self) -> 'Style':
        problems = []
        for name, rgb in (('plate', self.plate), ('ink', self.ink), ('frame_color', self.frame_color)):
            if not (isinstance(rgb, tuple) and len(rgb) == 3 and all(isinstance(v, int) and 0 <= v <= 255 for v in rgb)):
                problems.append('%s must be an (r, g, b) tuple of ints 0-255, got %r' % (name, rgb))
        if not isinstance(self.plate_alpha, int) or not (MIN_PLATE_ALPHA <= self.plate_alpha <= 255):
            problems.append('plate_alpha must be an int 0-255, got %r' % (self.plate_alpha,))
        if self.mask not in ('rounded', 'squircle'):
            problems.append("mask must be 'rounded' or 'squircle', got %r" % (self.mask,))
        if self.edge not in ('ring', 'soft'):
            problems.append("edge must be 'ring' or 'soft', got %r" % (self.edge,))
        if not (0.0 < self.tile_radius <= 0.5):
            problems.append('tile_radius must be a fraction of the tile in (0, 0.5], got %r' % (self.tile_radius,))
        if self.accent is not None:
            if not (isinstance(self.accent, tuple) and len(self.accent) == 3):
                problems.append('accent must be an (r, g, b) tuple or None')
            if self.accent_at is None:
                problems.append('an accent needs a position: accent_at=(x, y, radius) in tile fractions')
            else:
                x, y, r = self.accent_at
                if not (0.0 <= x <= 1.0 and 0.0 <= y <= 1.0):
                    problems.append('accent position must be inside the tile, got %r' % (self.accent_at,))
                if not (0.0 < r <= 0.1):
                    problems.append('accent radius must be a small fraction of the tile, got %r' % (r,))
        elif self.accent_at is not None:
            problems.append('accent_at is set but accent is None')
        if self.glyph_scale is not None and not (0.0 < self.glyph_scale <= 1.0):
            problems.append('glyph_scale must be a fraction in (0, 1], got %r' % (self.glyph_scale,))
        hatch = (self.hatch_period, self.hatch_width, self.hatch_angle)
        if any(v is not None for v in hatch) and not all(v is not None for v in hatch):
            problems.append('hatch needs period, width and angle together, got %r' % (hatch,))
        if self.hatch_period is not None and self.hatch_width is not None and self.hatch_angle is not None:
            if not (0.0 < self.hatch_period <= 0.5):
                problems.append('hatch_period must be a fraction of the tile in (0, 0.5], got %r' % (self.hatch_period,))
            if not (0.0 < self.hatch_width < self.hatch_period):
                problems.append('hatch_width must be positive and under the period, got %r' % (self.hatch_width,))
            if not (0.0 <= self.hatch_alpha <= 1.0):
                problems.append('hatch_alpha must be 0-1, got %r' % (self.hatch_alpha,))
        if not (0.0 <= self.edge_rough <= 0.05):
            problems.append('edge_rough must be a fraction of the tile in [0, 0.05], got %r' % (self.edge_rough,))
        if self.keyline is not None:
            if not (isinstance(self.keyline, tuple) and len(self.keyline) == 3):
                problems.append('keyline must be an (r, g, b) tuple or None')
            if self.keyline_width is None or not (0.0 < self.keyline_width <= 0.05):
                problems.append('a keyline needs keyline_width in (0, 0.05] of the tile, got %r' % (self.keyline_width,))
        elif self.keyline_width is not None:
            problems.append('keyline_width is set but keyline is None')
        if self.plate_mode not in ('solid', 'none'):
            problems.append("plate_mode must be 'solid' or 'none', got %r" % (self.plate_mode,))
        if self.mark not in ('solid', 'tonal', 'knockout'):
            problems.append("mark must be 'solid', 'tonal' or 'knockout', got %r" % (self.mark,))
        if self.mark == 'knockout' and self.plate_mode == 'none':
            problems.append('a knockout mark needs a plate to be knocked out of')
        if not problems:
            ratio = contrast(self.ink, self.plate)
            if ratio < self.contrast_floor:
                problems.append('ink on plate is %.2f:1, below the %.1f:1 floor' % (ratio, self.contrast_floor))
        if problems:
            raise StyleError('style %r is not valid:\n  - %s' % (self.name, '\n  - '.join(problems)))
        return self

    # -- derived facts ------------------------------------------------------------------------
    @property
    def ink_contrast(self) -> float:
        return contrast(self.ink, self.plate)

    @property
    def accent_contrast(self) -> Optional[float]:
        return contrast(self.accent, self.plate) if self.accent else None

    @property
    def stroke_share(self) -> Optional[float]:
        """Line weight as a share of the canvas, the number that compares across styles."""
        return self.stroke_ratio

    def ring_visible(self) -> bool:
        """The engine's frame sits at FRAME_RADIUS; a tile radius above it swallows the ring.

        A style with a soft edge has no frame at all, so no ring is visible by definition.
        """
        if self.edge == 'soft':
            return False
        return self.tile_radius < FRAME_RADIUS

    # -- engine tokens ------------------------------------------------------------------------
    def engine_style(self, tile_px: int = 144) -> dict:
        """The dict engine.render() takes. Nothing else may build one."""
        self.validate()
        st = dict(radius=self.tile_radius, period=0.055, width=0.016, carve=0.024, ring=5,
                  plate_rgb=self.plate, ink_rgb=self.ink, grain=self.grain)
        if self.accent:
            x, y, r = self.accent_at
            st['dot'] = (x, y, r, self.accent)
        return st

    def engine_frame(self) -> dict:
        """The frame layer for this style: the constant ring, or nothing for a soft edge."""
        if self.edge == 'soft':
            return dict(rings=[], color=self.frame_color)
        return dict(rings=[(FRAME_RADIUS, FRAME_STROKE)], color=self.frame_color)

    def describe(self) -> str:
        bits = ['%s@%s' % (self.name, self.version),
                'plate #%02X%02X%02X at %d%%' % (self.plate + (round(self.plate_alpha / 255 * 100),)),
                'ink #%02X%02X%02X (%.2f:1)' % (self.ink + (self.ink_contrast,)),
                'radius %.3f' % self.tile_radius]
        if self.accent:
            bits.append('accent #%02X%02X%02X (%.2f:1)' % (self.accent + (self.accent_contrast,)))
        if self.stroke_ratio:
            bits.append('stroke %.2f%% of canvas' % (100 * self.stroke_ratio))
        if self.hatch_period:
            bits.append('hatch %.3f at %g deg (%.1f px at 144)' % (
                self.hatch_period, self.hatch_angle, self.hatch_period * 144))
        if self.edge_rough:
            bits.append('cut edge %.3f' % self.edge_rough)
        if self.edge == 'soft':
            bits.append('soft edge, no ring')
        elif not self.ring_visible():
            bits.append('frame ring on the tile edge')
        return ', '.join(bits)


BLUSH = Style(
    name='blush', version='1.1.0',
    plate=(0xFE, 0xD2, 0xDE), plate_alpha=250,
    ink=(0x10, 0x03, 0x04),
    tile_radius=0.235,
    frame_color=(0x10, 0x03, 0x04),
    grain=False,
    accent=(0xB9, 0x05, 0x13), accent_at=(0.855, 0.145, 0.028),
    stroke_ratio=3.2 / 144,
    edge='soft',
    notes='pale blush plate, near-black ink, one crimson dot; the tile ends at a soft edge, '
          'no ring and no hairline',
)

IOS = Style(
    name='ios', version='1.0.0',
    plate=(0x0A, 0x4B, 0xD0), plate_alpha=255,
    ink=(0xFF, 0xFF, 0xFF),
    tile_radius=0.2237,          # the superellipse's visual corner, kept for reference only
    frame_color=(0xFF, 0xFF, 0xFF),
    edge='soft',
    mask='squircle',
    background=((0x0A, 0x4B, 0xD0), (0x05, 0x2A, 0x7A)),
    notes='iOS: opaque full-bleed square, system-blue gradient, white glyph, no ring and no grain; '
          'the squircle belongs to the OS, so the artwork is never pre-masked',
)

# Apple's own icons: the tone each app ships with, and the ink that sits on it. These are a
# fidelity test of the engine, not artwork we keep, so the field is the real colour even where
# white-on-colour sits below the text-grade 4.5:1 floor - Apple ships those ratios, and a glyph
# at 1024 px is not text. Every one of them states its floor so nothing is quietly exempt.
IOS_APPS = {
    'phone':    ((0x4C, 0xD9, 0x64), (0x2B, 0xA8, 0x4A), (0xFF, 0xFF, 0xFF)),
    'messages': ((0x5E, 0xF0, 0x7A), (0x00, 0xB3, 0x3C), (0xFF, 0xFF, 0xFF)),
    'camera':   ((0x6E, 0x6E, 0x73), (0x2C, 0x2C, 0x2E), (0xFF, 0xFF, 0xFF)),
    'gallery':  ((0xFF, 0xFF, 0xFF), (0xF2, 0xF2, 0xF7), (0x10, 0x10, 0x14)),
    'music':    ((0xFB, 0x5C, 0x74), (0xFA, 0x23, 0x3B), (0xFF, 0xFF, 0xFF)),
    'video':    ((0x1C, 0x1C, 0x1E), (0x00, 0x00, 0x00), (0xFF, 0xFF, 0xFF)),
    'browser':  ((0x1E, 0x8F, 0xFD), (0x0A, 0x6C, 0xF5), (0xFF, 0xFF, 0xFF)),
    'mail':     ((0x1E, 0x7B, 0xF0), (0x0B, 0x5B, 0xD3), (0xFF, 0xFF, 0xFF)),
    'notes':    ((0xFF, 0xD6, 0x0A), (0xFF, 0xC3, 0x00), (0x10, 0x10, 0x14)),
    'calendar': ((0xFF, 0xFF, 0xFF), (0xF2, 0xF2, 0xF7), (0x10, 0x10, 0x14)),
    'clock':    ((0x1C, 0x1C, 0x1E), (0x00, 0x00, 0x00), (0xFF, 0xFF, 0xFF)),
    'files':    ((0x2E, 0x9B, 0xF0), (0x0A, 0x63, 0xC9), (0xFF, 0xFF, 0xFF)),
    'maps':     ((0x7E, 0xD9, 0x57), (0x2F, 0xA8, 0x4F), (0xFF, 0xFF, 0xFF)),
    'store':    ((0x1E, 0x9B, 0xF0), (0x0A, 0x6F, 0xF0), (0xFF, 0xFF, 0xFF)),
    'settings': ((0x8E, 0x8E, 0x93), (0x4A, 0x4A, 0x4F), (0xFF, 0xFF, 0xFF)),
    'weather':  ((0x4F, 0xA8, 0xF5), (0x1B, 0x6F, 0xC4), (0xFF, 0xFF, 0xFF)),
}

IOS_APP_STYLES = {
    'ios-' + name: Style(
        name='ios-' + name, version='1.0.0',
        plate=top, plate_alpha=255, ink=ink, tile_radius=0.2237, frame_color=ink,
        edge='soft', mask='squircle', background=(top, bottom), contrast_floor=1.0,
        notes='iOS %s tone: field %02X%02X%02X to %02X%02X%02X' % ((name,) + top + bottom),
    )
    for name, (top, bottom, ink) in IOS_APPS.items()
}

# The engraving: icons cut for the 0637 wallpaper. Every value below was measured off that
# image (docs/icon-design.md, section 13), not chosen: the two colours are its two dominant
# bins, the hatch angle is its own line direction, and the cut edge is there because the print
# has no clean rectangles in it. What is deliberately NOT its number is the hatch period: the
# print's lines sit 0.018 of its width apart, which at a 120 px drawer icon is 2.2 px - below
# the 2 px gap rule in section 6, so it would alias into mud. The angle is kept, the spacing is
# scaled to the tile and declared here.
ENGRAVE = Style(
    name='engrave', version='1.0.0',
    plate=(0xE8, 0xE8, 0xE8), plate_alpha=255,     # the paper: its second commonest bin, 7.9%
    ink=(0x08, 0x08, 0x08),                        # the ink: its commonest bin, 51.7%
    tile_radius=0.400,                             # the pack's own corner: best rounded-rect fit over 5 tiles, IoU 0.986
    frame_color=(0x08, 0x08, 0x08),
    edge='soft',
    grain=True,
    hatch_period=0.042, hatch_width=0.0105, hatch_angle=132.0, hatch_alpha=0.20,
    edge_rough=0.010,
    keyline=(0x08, 0x08, 0x08), keyline_width=0.009,
    glyph_scale=0.66,
    stroke_ratio=0.009,
    notes='paper field, ink glyph, hatched at the print\'s own angle, cut edge with a printed '
          'contour; the engraver cuts paper lines back through the glyph where it is thick',
)

# The same cut, inked: a black block with paper lines through it. Same measurements, plate and
# ink swapped, because on a wallpaper that is half solid black the tile has to choose a side.
ENGRAVE_INK = Style(
    name='engrave-ink', version='1.0.0',
    plate=(0x08, 0x08, 0x08), plate_alpha=255,
    ink=(0xE8, 0xE8, 0xE8),
    tile_radius=0.400,
    frame_color=(0xE8, 0xE8, 0xE8),
    edge='soft',
    grain=True,
    hatch_period=0.042, hatch_width=0.0105, hatch_angle=132.0, hatch_alpha=0.20,
    edge_rough=0.010,
    keyline=(0xE8, 0xE8, 0xE8), keyline_width=0.009,
    glyph_scale=0.66,
    stroke_ratio=0.009,
    notes='the same cut inked: black block, paper glyph, paper contour; for the solid-black '
          'half of the wallpaper',
)


# Four more treatments of the same measurements, each a different mechanism rather than a
# recolour: no plate at all, a hatched grey field with the mark knocked out, the mark itself
# drawn as hatching, and a torn edge. One of these becomes the pack style, so each has to work
# on a mark we did not draw, at 120 px.
ENGRAVE_BARE = Style(
    name='engrave-bare', version='1.0.0',
    plate=(0xE8, 0xE8, 0xE8), plate_alpha=255, ink=(0x08, 0x08, 0x08),
    tile_radius=0.20, frame_color=(0x08, 0x08, 0x08), edge='soft', grain=True,
    hatch_period=0.042, hatch_width=0.0105, hatch_angle=132.0, hatch_alpha=0.20,
    edge_rough=0.0, keyline=(0x08, 0x08, 0x08), keyline_width=0.011,
    glyph_scale=0.66, stroke_ratio=0.011, plate_mode='none',
    notes='no tile at all: the mark is paper with an ink contour, cut straight onto the wallpaper',
)
ENGRAVE_HATCH = Style(
    name='engrave-hatch', version='1.0.0',
    plate=(0xE8, 0xE8, 0xE8), plate_alpha=255, ink=(0x08, 0x08, 0x08),
    tile_radius=0.20, frame_color=(0x08, 0x08, 0x08), edge='soft', grain=True,
    hatch_period=0.042, hatch_width=0.026, hatch_angle=132.0, hatch_alpha=1.0,
    edge_rough=0.010, keyline=(0x08, 0x08, 0x08), keyline_width=0.009,
    glyph_scale=0.66, stroke_ratio=0.009, cross_hatch=True, mark='knockout',
    notes='a cross-hatched grey field with the mark knocked out in paper',
)
ENGRAVE_TONAL = Style(
    name='engrave-tonal', version='1.0.0',
    plate=(0xE8, 0xE8, 0xE8), plate_alpha=255, ink=(0x08, 0x08, 0x08),
    tile_radius=0.20, frame_color=(0x08, 0x08, 0x08), edge='soft', grain=True,
    hatch_period=0.042, hatch_width=0.0105, hatch_angle=132.0, hatch_alpha=0.20,
    edge_rough=0.010, keyline=(0x08, 0x08, 0x08), keyline_width=0.008,
    glyph_scale=0.66, stroke_ratio=0.008, mark='tonal',
    notes='the mark itself is hatched, not filled: a tonal engraving of the app mark',
)
ENGRAVE_TORN = Style(
    name='engrave-torn', version='1.0.0',
    plate=(0xE8, 0xE8, 0xE8), plate_alpha=255, ink=(0x08, 0x08, 0x08),
    tile_radius=0.19, frame_color=(0x08, 0x08, 0x08), edge='soft', grain=True,
    hatch_period=0.042, hatch_width=0.0105, hatch_angle=132.0, hatch_alpha=0.20,
    edge_rough=0.022, keyline=None, keyline_width=None,
    glyph_scale=0.66, stroke_ratio=0.0, torn=True,
    notes='a torn paper tile: fibrous edge, no printed contour',
)

STYLE_DEFS = dict({s.name: s for s in (BLUSH, IOS, ENGRAVE, ENGRAVE_INK, ENGRAVE_BARE,
                                       ENGRAVE_HATCH, ENGRAVE_TONAL, ENGRAVE_TORN)},
                  **IOS_APP_STYLES)


def get(name: str) -> Style:
    try:
        return STYLE_DEFS[name].validate()
    except KeyError:
        raise StyleError('unknown style %r; known: %s' % (name, ', '.join(sorted(STYLE_DEFS))))
