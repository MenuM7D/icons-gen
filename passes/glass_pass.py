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


def erode(m, k):
    p = np.pad(m, k, constant_values=False)
    out = m.copy()
    for dy in range(2 * k + 1):
        for dx in range(2 * k + 1):
            out = out & p[dy:dy + m.shape[0], dx:dx + m.shape[1]]
    return out


FIT = 'squircle'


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
        return None
    gm = Image.fromarray((g * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(MARK_BLUR))
    g = np.asarray(gm, np.float32) / 255.0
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
