"""Styles: a glyph mask + a style = an icon.

The engraved style is the pack's C treatment: one shared plate (wood face,
coarse diagonal grain, carved border ring), the glyph in ink, and the glyph
carved back to the wood where it is thick enough for the grain to show.

The frame is not part of the style. It is one constant layer the engine stamps
on every icon after the glyph pass, so nothing about the frame can be read from
the artwork: see FRAME, stamp_frame() and rim_band() below.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import glyphlib, glyphs

WOOD = (5, 5, 6)
INK = (237, 233, 224)

# The frame: one rounded-square path, one stroke width, one colour, stamped on
# every icon after the glyph pass. Calibrated on 283 icons of the Glassify Dark
# pack, where the stroke is exactly 2 px at diagonal distance 10 from the corner,
# i.e. radius 0.237 of the tile drawn at the tile bounds. It is deliberately a
# single ring: the pack's own tile carries one stroke, and a second, inset ring
# was tried and rejected.
FRAME = dict(rings=[(0.237, 2)], color=INK)

# Artwork that already carries a tile rim of its own (the glass originals do, at
# this radius) would otherwise come through the art mask as a second ring, so the
# art pass ignores a thin band along that path.
RIM_PATH = 0.379
RIM_BAND_WIDTH = 5


STYLES = {
    # name: plate radius, grain period, grain width, carve threshold (fraction of size)
    'engraved':        dict(radius=0.225, period=0.055, width=0.016, carve=0.024, ring=5),
    'engraved-coarse': dict(radius=0.225, period=0.078, width=0.026, carve=0.030, ring=7),
}


def _hatch_rect(w, h, period_f, width_f):
    per = max(4, int(round(max(w, h) * period_f)))
    wid = max(1, int(round(max(w, h) * width_f)))
    t = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(t)
    for i in range(-h, w + h, per):
        d.line([(i, 0), (i + h, h)], fill=255, width=wid)
    return np.asarray(t) > 0


def _hatch(size, period_f, width_f):
    return _hatch_rect(size, size, period_f, width_f)


def rim_band(size, radius=RIM_PATH, width=RIM_BAND_WIDTH):
    """Pixels along a rounded-square path at `radius`, used to ignore a source
    image's own tile rim so the icon ends up with the engine's single ring."""
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1],
                                        radius=int(radius * max(size)),
                                        outline=255, width=width)
    return np.asarray(m) > 0


def stamp_frame(im, frame=FRAME):
    """Draw the constant frame on top. Nothing here depends on the artwork."""
    w, h = im.size
    d = ImageDraw.Draw(im)
    for radius, stroke in frame['rings']:
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(radius * max(w, h)),
                            outline=frame['color'] + (255,), width=stroke)
    return im


def plate(size, st):
    p = Image.new('L', (size, size), 0)
    ImageDraw.Draw(p).rounded_rectangle([0, 0, size - 1, size - 1],
                                        radius=int(st['radius'] * size), fill=255)
    P = np.asarray(p) > 0
    grain = _hatch(size, st['period'], st['width'])
    out = np.zeros((size, size, 4), np.uint8)
    out[:, :, :3] = WOOD
    out[:, :, 3] = (P * 255).astype(np.uint8)
    out[P & grain] = (17, 17, 19, 255)
    k = st['ring']
    ring = np.asarray(Image.fromarray((P * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(k))) == 0
    ring &= P
    out[ring & grain] = (58, 57, 54, 255)
    out[ring & ~grain] = (26, 26, 28, 255)
    return out, P, grain


def render_mask(mask, style='engraved'):
    st = STYLES[style]
    size = mask.size[0]
    art = np.asarray(mask) > 96
    out, P, grain = plate(size, st)
    d = max(2, int(round(size * st['carve'])))
    thick = np.asarray(mask.filter(ImageFilter.MinFilter(2 * d + 1))) > 96
    g = art & P
    out[g] = INK + (255,)
    out[g & grain & thick] = WOOD + (255,)
    return stamp_frame(Image.fromarray(out, 'RGBA'))


def render(name, style='engraved', size=144):
    if name not in glyphs.GLYPHS:
        raise KeyError(name)
    mask = glyphlib.draw(glyphs.GLYPHS[name], size)
    return render_mask(mask, style)
