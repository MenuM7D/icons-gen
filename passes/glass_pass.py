"""Shadow Glass: a translucent tile with the mark as a shadow under it.

A pack drawable has no wallpaper behind it, so what ships is the tile itself: a milky translucent
plate, a bright refracting rim on the light side, a dark lip inside the opposite rim, and the mark
as a dark shadow. The launcher composites that over whatever wallpaper is behind it, which is what
makes it read as glass on the phone. The frost blur of the previews cannot ship: it is a property
of what is behind the tile, and the launcher does not blur.
"""
from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageFilter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from iconsgen import fits  # noqa: E402
from passes import engrave_pass as E  # noqa: E402

VEIL = (0.40, 250, 250, 252)      # alpha, r, g, b: the milky body of the glass
RIM = (0.60, 0.12)               # alpha on the lit side, alpha on the dark side
LIP = 0.28                       # the dark inner shadow inside the opposite rim
MARK = (0.62, 10, 10, 14)        # alpha, r, g, b: the mark as a shadow
MARK_BLUR = 1.6
BUSY = 0.20                      # the mark may not cover more than this much of the plate
MIN_MARK = 0.50                  # below this the mark is a speck next to the pack, so it is lifted
TARGET_MARK = 0.632              # the pack's median mark, measured from the built pack
MAX_MARK = 0.85                  # a mark wider than this is as wrong as one that reads as empty


def erode(m, k):
    p = np.pad(m, k, constant_values=False)
    out = m.copy()
    for dy in range(2 * k + 1):
        for dx in range(2 * k + 1):
            out = out & p[dy:dy + m.shape[0], dx:dx + m.shape[1]]
    return out


FIT = 'squircle'


def _fit_mark(g, size):
    """Keep the mark inside the range the pack reads as a mark.

    A busy source - a dark tile with a bright logo - turns into a mark covering half the plate, and
    the tile goes grey instead of glass. Thinning it to its strongest quarter keeps the shape. A
    source whose mark is a speck next to the pack's median is lifted to that median, because a tile
    that reads as empty is the same defect from the other side.
    """
    if not g.any():
        return g
    cover = float((g > 0.15).mean())
    if cover > BUSY:
        # thin it to its strongest quarter; a solid plate of ink cannot be thinned, so if that
        # leaves nothing the whole field is scaled down instead - the shape survives, the area
        # comes into range, and nothing is cropped
        lo, hi = 0.0, 1.0
        for _ in range(24):
            t = (lo + hi) / 2.0
            if float((g > t).mean()) > BUSY:
                lo = t
            else:
                hi = t
        thin = np.clip((g - hi) / max(1e-6, 1.0 - hi), 0.0, 1.0)
        if float((thin > 0.15).mean()) < 0.02:
            f = (BUSY / cover) ** 0.5
            im = Image.fromarray((g * 255).astype(np.uint8))
            w = max(1, int(round(size * f)))
            im = im.resize((w, w), Image.LANCZOS)
            out = Image.new('L', (size, size), 0)
            out.paste(im, (int(round(cx * (1.0 - f))), int(round(cy * (1.0 - f)))))
            g = np.asarray(out, np.float32) / 255.0
        else:
            g = thin
    ys, xs = np.where(g > 0.15)
    if len(ys):
        span = max(xs.max() - xs.min() + 1, ys.max() - ys.min() + 1) / float(size)
        if span < MIN_MARK or span > MAX_MARK:
            g0 = g
            f = TARGET_MARK / span
            im = Image.fromarray((g * 255).astype(np.uint8))
            w = max(1, int(round(size * f)))
            im = im.resize((w, w), Image.LANCZOS)
            cx, cy = (xs.min() + xs.max()) / 2.0, (ys.min() + ys.max()) / 2.0
            out = Image.new('L', (size, size), 0)
            out.paste(im, (int(round(cx * (1.0 - f))), int(round(cy * (1.0 - f)))))
            g = np.asarray(out, np.float32) / 255.0
            ys2, xs2 = np.where(g > 0.15)
            if len(ys2):
                span2 = max(xs2.max() - xs2.min() + 1, ys2.max() - ys2.min() + 1) / float(size)
                if span2 > MAX_MARK:
                    # the blurred edge travelled with the resize; take the overshoot back out
                    f2 = f * (MAX_MARK / span2)
                    w2 = max(1, int(round(size * f2)))
                    im2 = Image.fromarray((np.asarray(Image.fromarray((np.asarray(im.resize((size, size), Image.LANCZOS)))).resize((w2, w2), Image.LANCZOS)), np.uint8))
                    out = Image.new('L', (size, size), 0)
                    out.paste(im2, (int(round(cx * (1.0 - f2))), int(round(cy * (1.0 - f2)))))
                    g = np.asarray(out, np.float32) / 255.0
            if float((g > 0.15).mean()) > BUSY:
                g = g0      # lifting it would overfill the plate, so it keeps its own scale
    return g


def render(src, size=144, fit=None):
    mask = fits.FITS[fit or FIT].coverage(size).astype(np.float32)
    hard = mask > 0.5
    yy, xx = np.mgrid[0:size, 0:size]
    light = np.clip(1.15 - (xx / size * 0.85 + yy / size * 1.05), 0.0, 1.0).astype(np.float32)

    # the body: a milky veil the wallpaper reads through
    out = np.zeros((size, size, 4), np.float32)
    out[..., 0], out[..., 1], out[..., 2] = VEIL[1], VEIL[2], VEIL[3]
    out[..., 3] = VEIL[0] * mask

    # the mark as a shadow under the glass, laid in before the rim
    g = E.art_field(src, size)
    if g is None:
        g = np.zeros((size, size), np.float32)     # a source with no art still gets its plate
    gm = Image.fromarray((g * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(MARK_BLUR))
    g = np.asarray(gm, np.float32) / 255.0
    g = _fit_mark(g, size)
    ma = (g * MARK[0])[..., None]
    out[..., :3] = out[..., :3] * (1 - ma) + np.array(MARK[1:], np.float32) * ma
    out[..., 3] = np.clip(out[..., 3] + ma[..., 0] * 0.35, 0, 1)

    # the dark lip inside the bottom-right rim, then the bright rim itself
    inner = np.asarray(Image.fromarray((hard * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(2.0)),
                       np.float32) / 255.0
    band = np.clip(inner - erode(hard, 4).astype(np.float32), 0, 1)
    dark = band * (1 - light) * LIP
    out[..., :3] = out[..., :3] * (1 - dark[..., None])

    ring = (hard & ~erode(hard, 2)).astype(np.float32)
    rim = ring * (RIM[1] + (RIM[0] - RIM[1]) * light)
    out[..., :3] = out[..., :3] * (1 - rim[..., None]) + 255.0 * rim[..., None]
    out[..., 3] = np.clip(np.maximum(out[..., 3], rim * mask), 0, 1)

    rgba = np.zeros((size, size, 4), np.uint8)
    rgba[..., :3] = np.clip(out[..., :3], 0, 255).astype(np.uint8)
    rgba[..., 3] = np.clip(out[..., 3] * mask, 0, 1).astype(np.float32).__mul__(255).astype(np.uint8)
    return Image.fromarray(rgba, 'RGBA')
