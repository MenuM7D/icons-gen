"""Re-engrave existing artwork through the same plate, for packs that already
have their own glyphs (the Glassify Dark rebuild).

This is the treatment that ran over 48,106 icons: take the source image's art
mask, drop it on the shared plate, and carve the grain back through wherever the
art is thick enough. The glyph is never redrawn, so the icon stays recognisable.
"""
import numpy as np
from PIL import Image, ImageFilter

from .styles import WOOD, INK, _hatch_rect, STYLES, rim_band, stamp_frame


def art_mask(im, dilate=0):
    """Art = bright pixels plus anything that stands out from its own blur."""
    a = np.asarray(im.convert('RGBA')).astype(np.int16)
    rgb, al = a[:, :, :3], a[:, :, 3]
    lum = rgb.mean(2)
    bg = np.asarray(Image.fromarray(lum.astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(5))).astype(np.float32)
    art = (((lum - bg) > 22) | (lum > 130)) & (al > 40)
    # a source that has a tile rim of its own must not leave a second ring behind
    art &= ~rim_band(im.size)
    art = art.astype(np.uint8) * 255
    if dilate:
        art = np.asarray(Image.fromarray(art).filter(ImageFilter.MaxFilter(2 * dilate + 1)))
    return art


def engrave(im, style='engraved'):
    """Source icon in, engraved icon out, same size as the source."""
    st = STYLES[style]
    w, h = im.size
    size = max(w, h)
    art = art_mask(im)
    A = Image.fromarray(art)

    # plate
    from PIL import ImageDraw
    p = Image.new('L', (w, h), 0)
    ImageDraw.Draw(p).rounded_rectangle([0, 0, w - 1, h - 1],
                                        radius=int(st['radius'] * size), fill=255)
    P = np.asarray(p) > 0
    grain = _hatch_rect(w, h, st['period'], st['width'])
    out = np.zeros((h, w, 4), np.uint8)
    out[:, :, :3] = WOOD
    out[:, :, 3] = (P * 255).astype(np.uint8)
    out[P & grain] = (17, 17, 19, 255)
    ring = np.asarray(Image.fromarray((P * 255).astype(np.uint8)).filter(
        ImageFilter.MinFilter(st['ring']))) == 0
    ring &= P
    out[ring & grain] = (58, 57, 54, 255)
    out[ring & ~grain] = (26, 26, 28, 255)

    # glyph, carved where it is thick
    d = max(2, int(round(size * st['carve'])))
    thick = np.asarray(A.filter(ImageFilter.MinFilter(2 * d + 1))) > 0
    g = (art > 0) & P
    out[g] = INK + (255,)
    out[g & grain & thick] = WOOD + (255,)
    return stamp_frame(Image.fromarray(out, 'RGBA'))
