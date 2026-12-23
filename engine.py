"""The frame is the engine's constant, not something read from the artwork.

Every icon gets the same stamped frame after the glyph pass: one rounded-square
path, one corner radius, one ring stroke at one position, in ink. The calibration
below came from measuring the pack, not from any single icon.
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

WOOD = (5, 5, 6)
INK = (237, 233, 224)

# measured on 283 pack icons: one 2 px arc at diagonal distance 10 from the corner,
# i.e. radius 0.237 of the tile, drawn at the tile bounds. The pack also has a
# second, inset arc at 0.379; the owner rejected it, so the constant is the single
# outer ring. (C11 shipped both and was reverted.)
FRAME = dict(rings=[(0.237, 2)], color=INK)

# The glass originals carry a bright rim on their own tile edge at this radius.
# In the woodcut render that rim came through as a second ink arc, so the art
# mask ignores a thin band along it: the template has one ring, the engine's.
RIM_PATH = 0.379


def rim_band(size, radius=RIM_PATH, width=5):
    m = Image.new('L', size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1],
                                        radius=int(radius * max(size)), outline=255, width=width)
    return np.asarray(m) > 0


def plate_layer(size, s, st):
    plate = Image.new('L', size, 0)
    ImageDraw.Draw(plate).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1],
                                            radius=int(st['radius'] * s), fill=255)
    P = np.asarray(plate) > 0
    per = max(4, int(round(s * st['period'])))
    wid = max(1, int(round(s * st['width'])))
    t = Image.new('L', size, 0)
    d = ImageDraw.Draw(t)
    for i in range(-size[1], size[0] + size[1], per):
        d.line([(i, 0), (i + size[1], size[1])], fill=255, width=wid)
    grain = np.asarray(t) > 0
    out = np.zeros((size[1], size[0], 4), np.uint8)
    out[:, :, :3] = WOOD
    out[:, :, 3] = (P * 255).astype(np.uint8)
    out[P & grain] = (17, 17, 19, 255)
    ring = np.asarray(Image.fromarray((P * 255).astype(np.uint8)).filter(
        ImageFilter.MinFilter(5))) == 0
    ring &= P
    out[ring & grain] = (58, 57, 54, 255)
    out[ring & ~grain] = (26, 26, 28, 255)
    return out, P, grain


SS = 4   # geometry is rasterised at 4x and box-downsampled, so tile edges are
         # antialiased; a hard 0/255 edge shows as a staircase on a busy wallpaper


_COV = {}
_PLATE = {}


def coverage(size, radius, width=None, ss=SS):
    """Antialiased coverage of a rounded square (fill) or its outline (width)."""
    key = (size, radius, width)
    hit = _COV.get(key)
    if hit is not None:
        return hit
    S = (size[0] * ss, size[1] * ss)
    m = Image.new('L', S, 0)
    d = ImageDraw.Draw(m)
    if width is None:
        d.rounded_rectangle([0, 0, S[0] - 1, S[1] - 1], radius=int(radius * max(S)), fill=255)
    else:
        d.rounded_rectangle([0, 0, S[0] - 1, S[1] - 1], radius=int(radius * max(S)),
                            outline=255, width=max(1, width * ss))
    out = np.asarray(m.resize(size, Image.BOX)).astype(np.float32) / 255.0
    _COV[key] = out
    return out


def stamp_frame(im, frame=FRAME, tile=None):
    """Draw the constant frame on top. Nothing here depends on the artwork."""
    w, h = im.size
    d = ImageDraw.Draw(im)
    for radius, stroke in frame['rings']:
        d.rounded_rectangle([0, 0, w - 1, h - 1], radius=int(radius * max(w, h)),
                            outline=frame['color'] + (255,), width=stroke)
    return im


def render(im, st, frame=FRAME, with_frame=True):
    """art -> plate -> ink -> carve -> constant frame, with antialiased edges."""
    size = im.size
    w, h = size
    s = max(size)
    a = np.asarray(im.convert('RGBA')).astype(np.int16)
    rgb, al = a[:, :, :3], a[:, :, 3]
    lum = rgb.mean(2)
    bg = np.asarray(Image.fromarray(lum.astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(5))).astype(np.float32)
    art = (((lum - bg) > 22) | (lum > 130)) & (al > 40)
    art &= ~rim_band(size)
    art_cov = np.asarray(Image.fromarray((art * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(0.6))).astype(np.float32) / 255.0
    art_cov = np.clip(art_cov * 1.4, 0, 1)

    plate_key = (size, tuple(sorted(st.items())))
    cached = _PLATE.get(plate_key)
    if cached is None:
        Pcov = coverage(size, st['radius'])
        per = max(4, int(round(s * st['period'])))
        wid = max(1, int(round(s * st['width'])))
        t = Image.new('L', size, 0)
        d = ImageDraw.Draw(t)
        for i in range(-h, w + h, per):
            d.line([(i, 0), (i + h, h)], fill=255, width=wid)
        grain = np.asarray(t) > 0
        col0 = np.zeros((h, w, 3), np.float32)
        col0[:] = np.array(st.get('plate_rgb', WOOD), np.float32)
        inside0 = Pcov > 0.02
        if not st.get('grain', True):
            grain = np.zeros_like(grain)
        col0[grain & inside0] = (17, 17, 19)
        er = np.asarray(Image.fromarray((Pcov * 255).astype(np.uint8)).filter(
            ImageFilter.MinFilter(st['ring']))) == 0
        ring = er & inside0
        col0[ring & grain] = (58, 57, 54)
        col0[ring & ~grain] = (26, 26, 28)
        cached = (Pcov, grain, col0)
        _PLATE[plate_key] = cached
    Pcov, grain, plate_col = cached
    ink_rgb = np.array(st.get('ink_rgb', INK), np.float32)
    col = plate_col.copy()
    alpha = Pcov.copy()
    inside = Pcov > 0.02

    carve_d = max(2, int(round(s * st['carve'])))
    thick = np.asarray(Image.fromarray(((art_cov > 0.5) * 255).astype(np.uint8)).filter(
        ImageFilter.MinFilter(2 * carve_d + 1))) > 0
    gc = (art_cov * Pcov)[..., None]
    col = col * (1 - gc) + ink_rgb * gc
    alpha = np.maximum(alpha, art_cov * Pcov)
    carve = (art_cov > 0.5) & grain & thick & inside
    col[carve] = WOOD

    if st.get('dot'):
        fx, fy, fr, dcol = st['dot']
        S = 4
        m = Image.new('L', (w * S, h * S), 0)
        ImageDraw.Draw(m).ellipse([(fx - fr) * w * S, (fy - fr) * h * S,
                                   (fx + fr) * w * S, (fy + fr) * h * S], fill=255)
        dc = np.asarray(m.resize((w, h), Image.BOX)).astype(np.float32) / 255.0
        dcv = dc[..., None]
        col = col * (1 - dcv) + np.array(dcol, np.float32) * dcv
        alpha = np.maximum(alpha, dc)

    if with_frame:
        for radius, stroke in frame['rings']:
            Rc = coverage(size, radius, width=stroke) * Pcov
            rc = Rc[..., None]
            col = col * (1 - rc) + np.array(frame['color'], np.float32) * rc
            alpha = np.maximum(alpha, Rc)

    out = np.zeros((h, w, 4), np.uint8)
    out[:, :, :3] = np.clip(col, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')


# --- iOS -------------------------------------------------------------------------------------
# Apple's mask is a superellipse, not a rounded rectangle, and an App Store asset is a
# full-bleed square with no alpha: the OS applies the mask, the artwork must not. So this
# path renders an opaque square and the preview masks it.

def squircle_coverage(size, n=5.0, ss=4):
    """Coverage of the Apple superellipse |x|^n + |y|^n <= 1, antialiased."""
    S = (size[0] * ss, size[1] * ss)
    ys, xs = np.mgrid[0:S[1], 0:S[0]].astype(np.float32)
    a, b = (S[0] - 1) / 2.0, (S[1] - 1) / 2.0
    x, y = (xs - a) / a, (ys - b) / b
    inside = (np.abs(x) ** n + np.abs(y) ** n) <= 1.0
    m = Image.fromarray((inside * 255).astype(np.uint8))
    return np.asarray(m.resize(size, Image.BOX)).astype(np.float32) / 255.0


def render_ios(mask, st, size=1024):
    """Glyph mask -> opaque full-bleed iOS artwork: gradient field, ink glyph, nothing else."""
    top, bottom = st.get('bg') or (st.get('plate_rgb'), st.get('plate_rgb'))
    ink = np.array(st.get('ink_rgb', (11, 11, 15)), np.float32)
    w = h = size
    ramp = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    col = (np.array(top, np.float32)[None, None, :] * (1 - ramp[..., None])
           + np.array(bottom, np.float32)[None, None, :] * ramp[..., None])
    col = np.repeat(col, w, axis=1)
    g = np.asarray(mask.resize((w, h), Image.LANCZOS)).astype(np.float32) / 255.0
    gc = g[..., None]
    col = col * (1 - gc) + ink * gc
    return Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), 'RGB')
