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
from iconsgen import engrave as _engrave  # noqa: E402
from passes import engrave_pass as E  # noqa: E402

VEIL = (0.40, 250, 250, 252)      # alpha, r, g, b: the milky body of the glass
RIM = (0.60, 0.12)               # alpha on the lit side, alpha on the dark side
LIP = 0.28                       # the dark inner shadow inside the opposite rim
MARK = (0.62, 10, 10, 14)        # alpha, r, g, b: the mark as a shadow
MARK_BLUR = 1.6
BUSY = 0.20                      # the mark may not cover more than this much of the plate
BADGE_MIN = 0.05                 # a flat tone this large, between field and mark, is a badge
BADGE_LEVEL = (0.08, 0.50)       # how much of the mark's ink a badge's fill may carry
MIN_MARK = 0.50                  # below this the mark is a speck next to the pack, so it is lifted
TARGET_MARK = 0.632              # the pack's median mark, measured from the built pack
MAX_MARK = 0.85                  # a mark wider than this is as wrong as one that reads as empty


def dilate(m, k):
    p = np.pad(m, k, constant_values=False)
    out = m.copy()
    for dy in range(2 * k + 1):
        for dx in range(2 * k + 1):
            out = out | p[dy:dy + m.shape[0], dx:dx + m.shape[1]]
    return out


def holes_of(art):
    """What the art closes in: flood the outside in, and whatever stays dark is enclosed."""
    from PIL import ImageDraw
    a = np.asarray(art) > 0
    h, w = a.shape
    im = Image.new('L', (w + 2, h + 2), 0)
    im.paste(Image.fromarray(np.where(a, 255, 0).astype(np.uint8)), (1, 1))
    ImageDraw.floodfill(im, (0, 0), 128)
    return np.asarray(im)[1:-1, 1:-1] == 0


def _bare_frame(ring):
    """Two long thin edges facing each other: the shape a badge's lost fill leaves behind."""
    from iconsgen import deviation as dev
    runs = []
    for comp in dev._components(ring):
        cy = [q[0] for q in comp]
        cx = [q[1] for q in comp]
        y0, y1, x0, x1 = min(cy), max(cy), min(cx), max(cx)
        w, h = x1 - x0 + 1, y1 - y0 + 1
        long_side, thick = max(w, h), min(w, h)
        if long_side < dev.FRAME_MIN or thick > dev.FRAME_THICK \
                or long_side / float(thick) < dev.FRAME_ASPECT:
            continue
        runs.append((w >= h, x0, y0, x1, y1, long_side))
    for a in runs:
        for b in runs:
            if a is b or a[0] != b[0]:
                continue
            if a[0]:
                if abs(a[1] - b[1]) <= dev.FRAME_ALIGN and abs(a[3] - b[3]) <= dev.FRAME_ALIGN \
                        and abs(a[4] - b[4]) >= dev.FRAME_SEP:
                    return True
            else:
                if abs(a[2] - b[2]) <= dev.FRAME_ALIGN and abs(a[4] - b[4]) <= dev.FRAME_ALIGN \
                        and abs(a[3] - b[3]) >= dev.FRAME_SEP:
                    return True
    return False


def with_badge_fill(art, src, force=False):
    """Put back the fill of a badge the source carries behind its mark.

    Some sources draw a filled badge and set the mark on it (MyDSLv, Fujifilm, the McDonald's M).
    The mark mask is the bright artwork, so it kept the badge's closing edge and lost the fill, and
    the tile shipped a bare frame round the mark - the defect the deviation gate now refuses (V4's
    andcode, and ten tiles in V5). The fill goes back at the tone it has in the source against the
    mark's own tone, so the tile reads as a badge with a mark on it, and the edge that used to
    stand alone at full ink becomes the fill's own edge.
    """
    a = np.asarray(art) > 0
    px = np.asarray(src.convert('RGBA')).astype(np.float32)
    lum = px[:, :, :3].mean(2)
    al = px[:, :, 3]
    op = al > 40
    if op.sum() < 500:
        return art
    hist = np.bincount(np.round(lum[op]).astype(int), minlength=256)
    field = int(hist.argmax())
    band = hist[field + 24:131]
    if band.size == 0 or band.max() < BADGE_MIN * lum.size:
        return art                       # no large flat tone between the field and the mark
    tone = float(field + 24 + int(band.argmax()))
    badge = (np.abs(lum - tone) <= 5) & op
    if badge.sum() < BADGE_MIN * lum.size:
        return art
    # only a badge whose closing edge the mark mask kept as a bare frame is repaired: the defect
    # is two long thin edges facing each other, and where the mask does not carry that the tile
    # has nothing wrong with it and is left exactly as it was
    if not force and not _bare_frame(dilate(badge, 2) & a):
        return art
    bright = a & ~dilate(badge, 2)
    tone_mark = float(np.percentile(lum[bright], 90)) if bright.any() else 255.0
    span = max(1.0, tone_mark - float(field))
    level = min(BADGE_LEVEL[1], max(BADGE_LEVEL[0], (tone - float(field)) / span))
    fill = badge | (dilate(badge, 2) & a)
    out = np.where(bright, 255, 0).astype(np.uint8)
    out[fill] = int(round(255 * level))
    return Image.fromarray(out)


def erode(m, k):
    p = np.pad(m, k, constant_values=False)
    out = m.copy()
    for dy in range(2 * k + 1):
        for dx in range(2 * k + 1):
            out = out & p[dy:dy + m.shape[0], dx:dx + m.shape[1]]
    return out


FIT = 'squircle'
MARGIN = 4.0 / 144.0     # the mark never comes closer than this to the plate's edge


def ink_mask(src, mode=None, force=False):
    """The source's mark, at source resolution.

    `art_mask` takes anything bright as the mark, which inverts a light tile carrying a dark
    figure: the whole field becomes the mark and the tile greys. `mode='dark'` takes the dark
    figure instead, measured against the tile's own field.
    """
    if mode != 'dark':
        art = _engrave.art_mask(src)
        # a source's own bright edge - the halo round its tile - is not part of the mark; left in,
        # it becomes a rounded-rectangle frame around a mark that has none
        a = np.asarray(Image.fromarray(art)).copy()
        # a source's own halo hugs its tile edge; eight percent of the canvas is the band that
        # holds it, and a mark that lives there is one the boundary check rejects anyway
        k = max(2, int(round(0.08 * max(a.shape))))
        a[:k, :] = a[-k:, :] = 0
        a[:, :k] = a[:, -k:] = 0
        return np.asarray(with_badge_fill(Image.fromarray(a), src, force))
    a = np.asarray(src.convert('RGBA')).astype(np.int16)
    lum = a[:, :, :3].mean(2)
    al = a[:, :, 3]
    h, w = lum.shape
    ring = np.concatenate([lum[:4].ravel(), lum[-4:].ravel(), lum[:, :4].ravel(), lum[:, -4:].ravel()])
    field = float(np.median(ring))
    ink = ((field - lum) > 40) & (al > 40)
    ink &= ~_engrave.rim_band(src.size)
    # the tile's own edge is dark on a light icon; it is a border, not a mark
    edge = np.zeros_like(ink)
    k = max(2, int(round(0.09 * max(w, h))))
    edge[:k, :] = edge[-k:, :] = True
    edge[:, :k] = edge[:, -k:] = True
    ink &= ~edge
    return (ink.astype(np.uint8) * 255)


def _place(art, size, scale=1.0):
    """The mark, scaled about its own centre and kept inside the plate. Scaling happens on the
    source mask, never on a rendered tile: resampling a placed tile blurs the mark and leaves the
    rectangle it was cut from."""
    A = Image.fromarray(art)
    box = A.getbbox()
    if box is None:
        return None
    crop = A.crop(box)
    span = float(max(A.size))
    tw = max(1, int(round(crop.size[0] * scale * size / span)))
    th = max(1, int(round(crop.size[1] * scale * size / span)))
    img = crop.resize((tw, th), Image.LANCZOS)
    cx = (box[0] + box[2]) / 2.0 / span * size
    cy = (box[1] + box[3]) / 2.0 / span * size
    m = MARGIN * size
    half_w, half_h = tw / 2.0, th / 2.0
    lo_x, hi_x = m + half_w, size - m - half_w
    lo_y, hi_y = m + half_h, size - m - half_h
    ox = min(max(cx, lo_x), max(lo_x, hi_x))
    oy = min(max(cy, lo_y), max(lo_y, hi_y))
    out = Image.new('L', (size, size), 0)
    out.paste(img, (int(round(ox - half_w)), int(round(oy - half_h))))
    return out


def mark_field(src, size, mode=None, force=False):
    """The mark as a field in the tile: its own scale, held inside the range the pack reads as a
    mark, and inside the plate."""
    art = ink_mask(src, mode, force)
    A = Image.fromarray(art)
    box = A.getbbox()
    if box is None:
        return np.zeros((size, size), np.float32)
    # the mark's own size, not the size of a badge drawn behind it: a fill must not decide how
    # big the mark is placed
    ink_box = Image.fromarray(np.where(np.asarray(A) >= 128, 255, 0).astype(np.uint8)).getbbox()
    if ink_box is not None:
        box = ink_box
    span = max(box[2] - box[0], box[3] - box[1]) / float(max(A.size))
    scale = 1.0
    if span < MIN_MARK or span > MAX_MARK:
        scale = TARGET_MARK / span
    f = _place(art, size, scale)
    g = np.asarray(f, np.float32) / 255.0
    # coverage counts what reads as ink: a badge's fill is a fraction of the mark's ink, and
    # counting it would shrink the whole mark to make room for a shadow
    ink_only = np.where(np.asarray(A) >= 128, 255, 0).astype(np.uint8)
    gb = np.asarray(_place(ink_only, size, scale), np.float32) / 255.0
    for _ in range(8):
        cov = float((gb > 0.15).mean())
        if cov <= BUSY:
            break
        scale *= (BUSY / cov) ** 0.5
        g = np.asarray(_place(art, size, scale), np.float32) / 255.0
        gb = np.asarray(_place(ink_only, size, scale), np.float32) / 255.0
    return g


def render(src, size=144, fit=None, mode=None, force=False):
    mask = fits.FITS[fit or FIT].coverage(size).astype(np.float32)
    hard = mask > 0.5
    yy, xx = np.mgrid[0:size, 0:size]
    light = np.clip(1.15 - (xx / size * 0.85 + yy / size * 1.05), 0.0, 1.0).astype(np.float32)

    # the body: a milky veil the wallpaper reads through
    out = np.zeros((size, size, 4), np.float32)
    out[..., 0], out[..., 1], out[..., 2] = VEIL[1], VEIL[2], VEIL[3]
    out[..., 3] = VEIL[0] * mask

    # the mark as a shadow under the glass, laid in before the rim
    g = mark_field(src, size, mode, force)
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
