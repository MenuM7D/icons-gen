"""Styles: a glyph mask + a style = an icon.

The engraved style is the pack's C treatment: one shared plate (wood face,
coarse diagonal grain, carved border ring), the glyph in ink, and the glyph
carved back to the wood where it is thick enough for the grain to show.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from . import glyphlib, glyphs

WOOD = (5, 5, 6)
INK = (237, 233, 224)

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
    return Image.fromarray(out, 'RGBA')


def render(name, style='engraved', size=144):
    if name not in glyphs.GLYPHS:
        raise KeyError(name)
    mask = glyphlib.draw(glyphs.GLYPHS[name], size)
    return render_mask(mask, style)
