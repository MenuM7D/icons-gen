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

from collections.abc import Mapping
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
    fit: Optional[str] = None   # a shape from iconsgen.fits; None keeps the pack's own tile
    fit_obj: Optional[object] = None   # a shape object, for a preview the engine does not ship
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
    edge_rough_curved: Optional[float] = None   # the same, for a fit whose boundary is mostly curve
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
        if self.fit is not None:
            from . import fits as _fits
            if self.fit not in _fits.FITS:
                problems.append('fit must be one of %s, got %r'
                                % (', '.join(_fits.names()), self.fit))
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
        if self.edge_rough_curved is not None and not (0.0 <= self.edge_rough_curved <= 0.05):
            problems.append('edge_rough_curved must be 0-0.05, got %r' % (self.edge_rough_curved,))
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
    def edge_rough_at(self, fit):
        """The cut's amplitude for this shape.

        A cut reads as a cut on a straight run and as a torn rim on a curve, because the same
        wander is a small step along an edge and a scallop along an arc. So a shape whose boundary
        is mostly curve gets the declared `edge_rough_curved`. The pack's own tile keeps
        `edge_rough` whatever it measures, because that is the shape the shipped icons were cut
        in and changing it would change the pack.
        """
        if self.edge_rough_curved is None or fit.name == 'pack':
            return self.edge_rough
        return (self.edge_rough if fit.straight_fraction() >= 0.5 else self.edge_rough_curved)

    @property
    def fit_def(self):
        """The shape this style's tile is drawn in; None means the pack's own measured tile."""
        from . import fits as _fits
        if self.fit_obj is not None:
            return self.fit_obj
        return _fits.get(self.fit or 'pack')

    @property
    def fit_is_own(self):
        """True when the tile is the pack's own, the shape its sources were drawn in."""
        return self.fit is None and self.fit_obj is None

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


class _Registry(Mapping):
    """The styles, loaded from `styles/` on first use.

    The registry reads the folders rather than a list, so a style that exists is registered and a
    style that does not cannot be referenced. Loaded lazily because each style module imports
    `Style` from this one.
    """

    def __init__(self):
        self._d = None

    def _load(self):
        if self._d is None:
            import styles as _styles
            self._d = dict(_styles.all())
        return self._d

    def __getitem__(self, key):
        return self._load()[key]

    def __iter__(self):
        return iter(self._load())

    def __len__(self):
        return len(self._load())

    def __contains__(self, key):
        return key in self._load()


STYLE_DEFS = _Registry()

_LEGACY = {'BLUSH': 'blush', 'IOS': 'ios', 'ENGRAVE': 'engrave', 'ENGRAVE_INK': 'engrave-ink',
           'ENGRAVE_BARE': 'engrave-bare', 'ENGRAVE_HATCH': 'engrave-hatch',
           'ENGRAVE_TONAL': 'engrave-tonal', 'ENGRAVE_TORN': 'engrave-torn'}


def __getattr__(name):
    if name in _LEGACY:
        return STYLE_DEFS[_LEGACY[name]]
    if name in ('IOS_APPS', 'IOS_APP_STYLES'):
        import styles as _styles
        return getattr(_styles.module('ios'), name)
    raise AttributeError('module %r has no attribute %r' % (__name__, name))


def get(name: str) -> Style:
    try:
        return STYLE_DEFS[name].validate()
    except KeyError:
        raise StyleError('unknown style %r; known: %s' % (name, ', '.join(sorted(STYLE_DEFS))))
