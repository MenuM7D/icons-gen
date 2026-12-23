"""The engrave pass: icons cut for the 0637 wallpaper.

The wallpaper is a black-and-white engraving - heavy cross-hatching, fine line work, distressed
carved type, hard black on paper, no colour anywhere. An icon that belongs in that image cannot
be a clean rounded plate with a soft edge; it has to be a small cut block of the same print.

So this pass keeps the engine's glyphs and changes every surface decision:

- palette   both colours are the image's own dominant bins: paper #F8F8F8 (6.7% of its pixels),
            ink #080808 (51.7%). Its bright pixels measure R-B = -0.3, i.e. neutral: there is no
            warm off-white in this image to take, and none is invented.
- hatch     the plate is hatched, not flat, at the print's own line angle (132 deg). The print's
            own spacing is 0.018 of its width, which at a 120 px drawer icon is 2.2 px and would
            alias into mud, so the angle is kept and the spacing is a declared style token.
- edge      the tile is cut, not drawn: the boundary wanders by a declared fraction of the tile,
            and a printed contour follows it inside the cut, so the tile has an edge on paper and
            on solid black alike.
- glyph     the engine's glyph in ink, and then the engraver's own move: where the glyph is thick
            enough, the hatch is cut back through it in paper. That is how the wallpaper's black
            masses are drawn - the astronaut's suit is black cut with white lines, not grey.

Nothing here traces the wallpaper. The glyphs are the engine's; only the surface is the print's.
"""
from __future__ import annotations

import math
import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from iconsgen import engrave as engrave_art  # noqa: E402
from iconsgen import fits as fits_mod  # noqa: E402
from iconsgen import glyphlib, glyphs, style as style_mod  # noqa: E402

SS = 4                  # mask supersample, same convention as the engine
CANVAS = 1024
CARVE = 0.018           # a stroke of the glyph thinner than this is left solid
NOISE_SEED = 0x0637     # the same cut on every icon, every render, every machine
WALLPAPER = '/downloads/1000178929-f0f507e8-d952fab6.jpg'


# --- surfaces ---------------------------------------------------------------------------------

def _noise(size, seed=NOISE_SEED):
    """A smooth deterministic field in [0, 1]: coarse blobs plus a finer chip."""
    rng = np.random.default_rng(seed)
    acc = np.zeros((size, size), np.float32)
    weight = 0.0
    for cells, w in ((6, 0.20), (14, 0.35), (30, 0.45)):
        g = rng.random((cells, cells)).astype(np.float32)
        im = Image.fromarray((g * 255).astype(np.uint8)).resize((size, size), Image.BICUBIC)
        acc += w * (np.asarray(im, np.float32) / 255.0)
        weight += w
    acc /= weight
    acc -= acc.min()
    acc /= max(1e-6, acc.max())
    return acc


def hatch(size, period, width, angle, phase=0.0):
    """Coverage of engraved lines at `angle` degrees (0 = horizontal, y down)."""
    S = (size * SS, size * SS)
    per = max(2.0, period * size * SS)
    wid = max(1, int(round(width * size * SS)))
    m = Image.new('L', S, 0)
    d = ImageDraw.Draw(m)
    a = math.radians(angle)
    dx, dy = math.cos(a), math.sin(a)
    nx, ny = -dy, dx
    cx, cy = S[0] / 2.0, S[1] / 2.0
    span = int(math.hypot(*S)) + int(per)
    k = -span / 2.0 + phase * per
    while k < span / 2.0:
        ox, oy = cx + nx * k, cy + ny * k
        d.line([(ox - dx * span, oy - dy * span), (ox + dx * span, oy + dy * span)],
               fill=255, width=wid)
        k += per
    return np.asarray(m.resize((size, size), Image.BOX)).astype(np.float32) / 255.0


def _ragged(cov, size, rough, seed=NOISE_SEED):
    """A cut edge on top of any shape: the boundary moves in steps, the way a knife does."""
    if rough <= 0:
        return cov
    amp = rough * size
    soft = np.asarray(Image.fromarray((cov * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(max(0.6, amp * 1.7))), np.float32) / 255.0
    n = _noise(size, seed=seed)
    # quantised, so the boundary moves in cut steps instead of swelling like a torn edge
    n = np.round(n * 3.0) / 3.0
    keep = (soft > (0.5 + (n - 0.5) * 0.62)) | (soft > 0.88)
    keep = Image.fromarray((keep * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.25))
    return np.clip(np.asarray(keep, np.float32) / 255.0, 0.0, 1.0)


def cut_coverage(size, radius, rough, seed=NOISE_SEED):
    """A rounded tile with a cut edge. Kept for callers that only have a radius."""
    base = fits_mod.round_rect((radius,) * 4, size)
    return _ragged(base, size, rough, seed)


def _fibrous(cov, size, rough, seed=NOISE_SEED):
    """A fibrous torn edge on top of any shape: high-frequency, unquantised, no clean steps."""
    amp = rough * size
    soft = np.asarray(Image.fromarray((cov * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(max(0.6, amp * 0.9))), np.float32) / 255.0
    n = _noise(size, seed=seed ^ 0xBEEF)
    fine = _noise(size, seed=seed ^ 0xF00D)
    keep = (soft > (0.5 + (n - 0.5) * 0.5 + (fine - 0.5) * 0.35)) | (soft > 0.90)
    keep = Image.fromarray((keep * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.4))
    return np.clip(np.asarray(keep, np.float32) / 255.0, 0.0, 1.0)


def torn_coverage(size, radius, rough, seed=NOISE_SEED):
    """A rounded tile with a torn edge. Kept for callers that only have a radius."""
    base = fits_mod.round_rect((radius,) * 4, size)
    return _fibrous(base, size, rough, seed)


def _erode(a, px):
    k = max(1, int(round(px)))
    m = Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(2 * k + 1))
    return np.asarray(m, np.float32) / 255.0


# --- the icon ---------------------------------------------------------------------------------

_SURFACE = {}


def _surface(st, size):
    """Everything in the tile that is the same on every icon: the cut, the hatch, the contour.

    Cached because a set of 48,106 icons is 48,106 identical plates: only the mark changes.
    """
    key = (size, st.name, st.version, st.fit_def.name)
    hit = _SURFACE.get(key)
    if hit is not None:
        return hit
    base = st.fit_def.coverage(size)
    if st.plate_mode == 'none':
        cov = np.zeros((size, size), np.float32)
    elif st.torn:
        cov = _fibrous(base, size, st.edge_rough_at(st.fit_def))
    else:
        cov = _ragged(base, size, st.edge_rough_at(st.fit_def))
    if st.hatch_period and st.hatch_width and st.hatch_angle is not None:
        lines = hatch(size, st.hatch_period, st.hatch_width, st.hatch_angle)
        if st.cross_hatch:
            lines = np.maximum(lines, hatch(size, st.hatch_period, st.hatch_width,
                                            st.hatch_angle + 90.0, phase=0.5))
    else:
        # A style with no engraving (blush, iOS) still renders through this pass for the framing
        # and token gates; it simply has no hatch lines.
        lines = np.zeros((size, size), np.float32)
    plate = np.array(st.plate, np.float32)
    ink = np.array(st.ink, np.float32)
    key_rgb = np.array(st.keyline if st.keyline is not None else st.ink, np.float32)
    if st.plate_mode == 'solid':
        hc = (lines * st.hatch_alpha)[..., None]
        base = plate * (1 - hc) + ink * hc
        if st.keyline is not None:
            band = np.clip(cov - _erode(cov, st.keyline_width * size), 0.0, 1.0)
            band = band * (0.70 + 0.30 * _noise(size, seed=NOISE_SEED ^ 0x5A5A))
            band = band * (_noise(size, seed=NOISE_SEED ^ 0x1234) > 0.18)
        else:
            band = np.zeros((size, size), np.float32)
    else:
        base = np.zeros((size, size, 3), np.float32)
        band = np.zeros((size, size), np.float32)
    hit = dict(cov=cov, lines=lines, base=base, band=band, plate=plate, ink=ink, key=key_rgb)
    _SURFACE[key] = hit
    return hit


def _compose(g, st, size):
    """An art field in [0,1] -> the engraved tile. Shared by glyphs and by real artwork."""
    S = _surface(st, size)
    paper, ink, key = S['plate'], S['ink'], S['key']
    cov, lines, col, band = S['cov'], S['lines'], S['base'].copy(), S['band']
    alpha = cov.copy()
    gc = g[..., None]

    if st.plate_mode == 'solid':
        if st.mark == 'solid':
            # the mark, then the engraver cuts the hatch back through it where it is thick
            col = col * (1 - gc) + ink * gc
            thick = _erode(g, CARVE * size) > 0.5
            col[thick & (lines > 0.5)] = paper
        elif st.mark == 'knockout':
            # the field is the ink, the mark is the paper showing through it
            col = col * (1 - gc) + paper * gc
        elif st.mark == 'tonal':
            # the mark is not filled: it is drawn in hatching, inside its own contour
            col[(g > 0.5) & (lines > 0.5)] = ink
            mb = np.clip(g - _erode(g, st.keyline_width * size), 0.0, 1.0)[..., None]
            col = col * (1 - mb) + key * mb
        if st.keyline is not None:
            bc = band[..., None]
            col = col * (1 - bc) + key * bc
    else:
        # no tile: the mark is paper, cut straight onto whatever is behind it
        col = paper * gc
        alpha = g.copy()
        mb = np.clip(g - _erode(g, st.keyline_width * size), 0.0, 1.0)
        bc = mb[..., None]
        col = col * (1 - bc) + key * bc
        alpha = np.maximum(alpha, mb)

    out = np.zeros((size, size, 4), np.uint8)
    out[:, :, :3] = np.clip(col, 0, 255).astype(np.uint8)
    out[:, :, 3] = np.clip(alpha * 255, 0, 255).astype(np.uint8)
    return Image.fromarray(out, 'RGBA')


def render(name, st, size=CANVAS):
    """Glyph + engrave style -> RGBA tile at `size`."""
    st.validate()
    if name not in glyphs.GLYPHS:
        raise KeyError(name)
    share = st.glyph_scale or 0.66
    mask = glyphlib.draw(glyphs.GLYPHS[name], int(round(size * share)))
    field = Image.new('L', (size, size), 0)
    off = (size - mask.size[0]) // 2
    field.paste(mask, (off, off))
    return _compose(np.asarray(field, np.float32) / 255.0, st, size)


# Placement: the mark keeps its own framing.
#
# The engine does not normalise. A mark arrives in the source tile's coordinates and the tile it
# is drawn into has the same canvas, so it is placed 1:1: same scale, same position, same
# symmetry. The only corrections are the two failures a tile can cause, each the smallest one
# that fixes it: a mark that would overflow the edge is scaled down about its own centre until it
# fits, and a mark so small it would read as a speck is scaled up to the floor. Nothing else
# moves, and nothing is centred on its ink centroid - that re-normalisation threw away the
# source's own framing and turned a full handset into a small one in the middle of the tile.
SAFE = 0.02          # the closest any part of a mark may come to the tile edge
MIN_FILL = 0.30      # below this a mark reads as a speck, so it is enlarged to here


def placement(art, size, safe=SAFE, min_fill=MIN_FILL, bound=None):
    """Art mask in source-tile coordinates -> (mask, offset, the numbers behind them).

    `bound` is the interior of the shape the tile is drawn in. A mark drawn for one shape does not
    always fit another: a circle cuts a mark built for a rounded square, a teardrop cuts one
    corner. When that happens the mark is shrunk about its own centre by the smallest factor that
    brings it inside, and the reason is reported. A mark that already fits is not touched.
    """
    A = Image.fromarray(art)
    box = A.getbbox()
    if box is None:
        return None, None, None
    W, H = A.size
    x0, y0, x1, y1 = [v / float(max(W, H)) for v in box]
    w, h = x1 - x0, y1 - y0

    scale = 1.0
    reason = 'none'
    if max(w, h) > 1.0 - 2 * safe:
        scale = (1.0 - 2 * safe) / max(w, h)
        reason = 'shrunk to fit'
    elif max(w, h) < min_fill:
        scale = min_fill / max(w, h)
        reason = 'enlarged to the floor'

    nw, nh = w * scale, h * scale
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    # only if the box would still cross the edge is the centre moved, and then by the minimum
    cx2 = min(max(cx, safe + nw / 2.0), 1.0 - safe - nw / 2.0)
    cy2 = min(max(cy, safe + nh / 2.0), 1.0 - safe - nh / 2.0)

    crop = A.crop(box)
    span = float(max(W, H))

    def place(s):
        tw = max(1, int(round(crop.size[0] * s * size / span)))
        th = max(1, int(round(crop.size[1] * s * size / span)))
        img = crop.resize((tw, th), Image.LANCZOS)
        ox = int(round(cx2 * size - tw / 2.0))
        oy = int(round(cy2 * size - th / 2.0))
        f = Image.new('L', (size, size), 0)
        f.paste(img, (ox, oy))
        return f, ox, oy, tw, th

    if bound is not None:
        f, _, _, _, _ = place(scale)
        if ((np.asarray(f) > 127) & ~bound).any():
            lo, hi = 0.05, scale
            for _ in range(16):
                mid = (lo + hi) / 2.0
                f, _, _, _, _ = place(mid)
                if ((np.asarray(f) > 127) & ~bound).any():
                    hi = mid
                else:
                    lo = mid
            scale = lo
            reason = 'shrunk to fit the shape'

    field, ox, oy, tw, th = place(scale)
    nw, nh = tw / float(size), th / float(size)
    info = dict(scale=scale, reason=reason, dx=cx2 - cx, dy=cy2 - cy,
                src=(x0, y0, x1, y1), out=(ox / float(size), oy / float(size),
                                           ox / float(size) + nw, oy / float(size) + nh))
    return field, (ox, oy), info


def art_field(im, size, info=None, bound=None):
    """Real artwork -> an art field in the tile, at the framing its own tile gave it."""
    art = engrave_art.art_mask(im)
    A, off, meta = placement(art, size, bound=bound)
    if A is None:
        return None
    if info is not None:
        info.update(meta)
    return np.asarray(A, np.float32) / 255.0


def render_art(im, st, size=CANVAS):
    """A real source icon (the pack's own artwork) -> an engraved tile, or None if it has no art."""
    st.validate()
    if not isinstance(im, Image.Image):
        im = Image.open(im)
    # The pack's own tile is the shape the sources were drawn in, so nothing can overflow it and
    # the mark is reproduced as it is. Any other fit is a shape the source was not drawn for, and
    # there a mark that would be cut is brought inside by the smallest factor that works.
    bound = None if st.fit_is_own else st.fit_def.bound(size)
    g = art_field(im, size, bound=bound)
    if g is None:
        return None
    return _compose(g, st, size)


# --- sheets -----------------------------------------------------------------------------------

NAMES = ['phone', 'messages', 'camera', 'gallery', 'music', 'video', 'browser', 'mail',
         'notes', 'calendar', 'clock', 'files', 'maps', 'store', 'settings', 'weather']


def _font(px, bold=True):
    path = ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold
            else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    try:
        return ImageFont.truetype(path, px)
    except Exception:
        return ImageFont.load_default()


def _label(d, xy, text, font, fill=(238, 238, 238), shadow=(6, 6, 6)):
    # the wallpaper is bright in places and black in others, so the label carries its own
    # outline rather than hoping for a background
    d.text(xy, text, font=font, fill=fill, stroke_width=2, stroke_fill=shadow)


def drawer_panel(st, icon=120, cols=4, gap=18, top=196, wallpaper=WALLPAPER, scrim=None,
                 caption=''):
    """One 720-wide screen with a drawer's worth of icons on the real wallpaper."""
    wp = Image.open(wallpaper).convert('RGB')
    W, H = wp.size
    if scrim is not None:
        wp = Image.eval(wp, lambda v: int(v * scrim[0]))
        wp = Image.blend(wp, Image.new('RGB', wp.size, (0, 0, 0)), scrim[1])
    canvas = wp.copy()
    d = ImageDraw.Draw(canvas)
    rows = (len(NAMES) + cols - 1) // cols
    left = (W - (cols * icon + (cols - 1) * gap)) // 2
    f = _font(13, bold=False)
    for i, name in enumerate(NAMES):
        im = render(name, st, icon * 4).resize((icon, icon), Image.LANCZOS)
        x = left + (i % cols) * (icon + gap)
        y = top + (i // cols) * (icon + gap + 26)
        canvas.paste(im, (x, y), im)
        _label(d, (x + 2, y + icon + 3), name, f)
    bar = Image.new('RGBA', (W, 34), (6, 6, 7, 210))
    canvas.paste(Image.alpha_composite(canvas.crop((0, 0, W, 34)).convert('RGBA'), bar).convert('RGB'),
                 (0, 0))
    d = ImageDraw.Draw(canvas)
    _label(d, (12, 9), caption, _font(17))
    return canvas


def fit_sheet(out_path, styles, wallpaper=WALLPAPER):
    """Two full screens side by side: the tile as paper, the tile as ink, both on the real image."""
    panels = []
    for st in styles:
        panels.append(drawer_panel(st, caption='%s %s - true drawer size, no scrim' % (st.name, st.version)))
    W, H = panels[0].size
    canvas = Image.new('RGB', (W * len(panels) + 6 * (len(panels) - 1), H), (24, 24, 26))
    for i, p in enumerate(panels):
        canvas.paste(p, (i * (W + 6), 0))
    canvas.save(out_path)
    return out_path, canvas.size


def icons_sheet(out_path, styles, cell=360, cols=4, pad=26, backdrop=(122, 122, 122)):
    """The icons on their own at 3x the drawer size, one block per style."""
    rows = (len(NAMES) + cols - 1) // cols
    block_h = 60 + rows * (cell + pad + 22)
    W = cols * (cell + pad) + pad
    H = block_h * len(styles) + pad
    canvas = Image.new('RGB', (W, H), backdrop)
    d = ImageDraw.Draw(canvas)
    f = _font(17)
    fs = _font(15, bold=False)
    for b, st in enumerate(styles):
        y0 = b * block_h + pad
        side = 'paper tile, ink glyph' if sum(st.plate) > 384 else 'black tile, paper glyph'
        _label(d, (pad, y0), '%s %s at 3x the drawer size (360 px) - %s' % (st.name, st.version, side), f)
        _label(d, (pad, y0 + 22), 'plate %s, ink %s, %.2f:1, hatch %g deg at %.1f px, cut edge %.3f'
               % ('#%02X%02X%02X' % st.plate, '#%02X%02X%02X' % st.ink, st.ink_contrast,
                  st.hatch_angle, st.hatch_period * cell, st.edge_rough), fs)
        for i, name in enumerate(NAMES):
            im = render(name, st, cell)
            x = pad + (i % cols) * (cell + pad)
            y = y0 + 50 + (i // cols) * (cell + pad + 22)
            canvas.paste(im, (x, y), im)
            _label(d, (x + 4, y + cell + 3), name, f)
    canvas.save(out_path)
    return out_path, canvas.size


def treatments_sheet(out_path, styles, art='/tmp/real/whatsapp.png', name='whatsapp',
                     wallpaper=WALLPAPER, big=360, strip=(720, 360), strip_y=380,
                     backdrop=(122, 122, 122)):
    """One row per treatment: the mark at 3x, and the same mark at true size on the real wallpaper."""
    src = Image.open(art)
    wp = Image.open(wallpaper).convert('RGB')
    band = wp.crop((0, strip_y, strip[0], strip_y + strip[1]))
    pad = 18
    head = 30
    W = big + pad + strip[0] + pad * 2
    H = head + pad + len(styles) * (strip[1] + 34 + pad)
    canvas = Image.new('RGB', (W, H), backdrop)
    d = ImageDraw.Draw(canvas)
    f1, f2 = _font(18), _font(14, bold=False)
    _label(d, (pad, 8), 'each row: the mark at 3x (360 px) on the left, and the same mark at '
                        '120 px on the real wallpaper on the right', f2)
    for i, st in enumerate(styles):
        y = head + pad + i * (strip[1] + 34 + pad)
        _label(d, (pad, y), '%d. %s  -  %s' % (i + 1, st.name, st.notes.split(';')[0]), f1)
        tile = render_art(src, st, big)
        canvas.paste(tile, (pad, y + 26), tile)
        strip_im = band.copy()
        small = render_art(src, st, 480).resize((120, 120), Image.LANCZOS)
        strip_im.paste(small, (300, (strip[1] - 120) // 2), small)
        canvas.paste(strip_im, (pad + big + pad, y + 26))
    canvas.save(out_path)
    return out_path, canvas.size


def cross_sheet(out_path, styles, arts, cell=140, tile=120, wallpaper=WALLPAPER,
                crop=(0, 640, 720, 1000), backdrop=(122, 122, 122)):
    """Every treatment against every mark at true drawer size, on the busiest part of the image."""
    wp = Image.open(wallpaper).convert('RGB')
    band = wp.crop(crop)
    pad = 14
    W = 190 + len(arts) * (cell + pad) + pad
    H = 56 + len(styles) * (cell + pad) + pad
    canvas = Image.new('RGB', (W, H), backdrop)
    d = ImageDraw.Draw(canvas)
    f1, f2 = _font(15), _font(13, bold=False)
    _label(d, (pad, 8), 'the same treatments on marks we did not draw, at 120 px, on a busy part '
                        'of the wallpaper', f2)
    for j, (name, path) in enumerate(arts):
        _label(d, (190 + j * (cell + pad), 30), name, f1)
    for i, st in enumerate(styles):
        y = 56 + i * (cell + pad)
        _label(d, (pad, y + cell // 2 - 8), st.name, f1)
        for j, (name, path) in enumerate(arts):
            src = Image.open(path)
            t = render_art(src, st, tile * 4).resize((tile, tile), Image.LANCZOS)
            sq = band.crop((j * 110, 0, j * 110 + cell, cell)).copy()
            sq.paste(t, ((cell - tile) // 2, (cell - tile) // 2), t)
            canvas.paste(sq, (190 + j * (cell + pad), y))
    canvas.save(out_path)
    return out_path, canvas.size


REAL_APPS = ['whatsapp', 'instagram', 'x', 'youtube', 'spotify', 'chrome',
             'maps', 'gmail', 'telegram', 'tiktok', 'facebook', 'netflix']


def real_drawer(out_path, st, arts, wallpaper=WALLPAPER, icon=120, cols=4, gap=18, top=210,
                scrim=None, caption=''):
    wp = Image.open(wallpaper).convert('RGB')
    W, H = wp.size
    if scrim is not None:
        wp = Image.eval(wp, lambda v: int(v * scrim[0]))
        wp = Image.blend(wp, Image.new('RGB', wp.size, (0, 0, 0)), scrim[1])
    canvas = wp.copy()
    d = ImageDraw.Draw(canvas)
    left = (W - (cols * icon + (cols - 1) * gap)) // 2
    f = _font(13, bold=False)
    for i, (name, path) in enumerate(arts):
        im = render_art(Image.open(path), st, icon * 4).resize((icon, icon), Image.LANCZOS)
        x = left + (i % cols) * (icon + gap)
        y = top + (i // cols) * (icon + gap + 26)
        canvas.paste(im, (x, y), im)
        _label(d, (x + 2, y + icon + 3), name, f)
    bar = Image.new('RGBA', (W, 34), (6, 6, 7, 210))
    canvas.paste(Image.alpha_composite(canvas.crop((0, 0, W, 34)).convert('RGBA'), bar).convert('RGB'),
                 (0, 0))
    d = ImageDraw.Draw(canvas)
    _label(d, (12, 9), caption, _font(17))
    canvas.save(out_path)
    return out_path, canvas.size


def real_3x(out_path, st, arts, cell=360, cols=4, pad=26, backdrop=(122, 122, 122)):
    rows = (len(arts) + cols - 1) // cols
    W = cols * (cell + pad) + pad
    H = 52 + rows * (cell + pad + 22) + pad
    canvas = Image.new('RGB', (W, H), backdrop)
    d = ImageDraw.Draw(canvas)
    _label(d, (pad, 10), '%s %s at 3x the drawer size (360 px), real source artwork' % (st.name, st.version),
           _font(18))
    _label(d, (pad, 32), 'mark %.0f%% of the tile, margin at least %.0f%%, ink centroid pulled to the '
                         'tile centre' % (100 * SHARE, 100 * MARGIN), _font(14, bold=False))
    for i, (name, path) in enumerate(arts):
        im = render_art(Image.open(path), st, cell)
        x = pad + (i % cols) * (cell + pad)
        y = 52 + (i // cols) * (cell + pad + 22)
        canvas.paste(im, (x, y), im)
        _label(d, (x + 4, y + cell + 3), name, _font(15))
    canvas.save(out_path)
    return out_path, canvas.size


def placement_proof(out_path, st, arts, cell=240, cols=6, pad=22, backdrop=(122, 122, 122)):
    """The same tiles with the tile centre and the ink centroid marked, and the numbers."""
    rows = (len(arts) + cols - 1) // cols
    W = cols * (cell + pad) + pad
    H = 60 + rows * (cell + pad + 40) + pad
    canvas = Image.new('RGB', (W, H), backdrop)
    d = ImageDraw.Draw(canvas)
    _label(d, (pad, 10), 'placement: red hairline = tile centre, red dot = the ink centroid after placement',
           _font(16))
    _label(d, (pad, 32), 'margin = how close the mark comes to the tile edge, as a fraction of the tile',
           _font(14, bold=False))
    for i, (name, path) in enumerate(arts):
        im = render_art(Image.open(path), st, cell * 2).resize((cell, cell), Image.LANCZOS)
        x = pad + (i % cols) * (cell + pad)
        y = 60 + (i // cols) * (cell + pad + 40)
        canvas.paste(im, (x, y), im)
        a = np.asarray(im)
        ink = (a[:, :, 3] > 128) & (np.abs(a[:, :, :3].astype(int) - np.array(st.ink)).sum(2) < 30)
        ys, xs = np.nonzero(ink)
        if len(xs):
            cx, cy = xs.mean(), ys.mean()
            d.line([(x + cell / 2, y), (x + cell / 2, y + cell)], fill=(255, 0, 0), width=1)
            d.line([(x, y + cell / 2), (x + cell, y + cell / 2)], fill=(255, 0, 0), width=1)
            d.ellipse([x + cx - 3, y + cy - 3, x + cx + 3, y + cy + 3], outline=(255, 0, 0), width=2)
            m = min(xs.min(), ys.min(), cell - 1 - xs.max(), cell - 1 - ys.max()) / cell
            _label(d, (x + 2, y + cell + 4), '%s  %+.3f,%+.3f  margin %.2f'
                   % (name, (cx - cell / 2) / cell, (cy - cell / 2) / cell, m), _font(12, bold=False))
        else:
            _label(d, (x + 2, y + cell + 4), name, _font(12, bold=False))
    canvas.save(out_path)
    return out_path, canvas.size


if __name__ == '__main__':
    a = style_mod.get('engrave')
    b = style_mod.get('engrave-ink')
    print(fit_sheet('/downloads/engrave-fit.png', [a, b]))
    print(icons_sheet('/downloads/engrave-3x.png', [a, b]))


# --- the framing gate -------------------------------------------------------------------------

def framing_of(source, st, size=None):
    """Render a source and measure the mark's framing, with the tile's own contour excluded."""
    from iconsgen import engrave as _ea, framing as _fr
    im = source if isinstance(source, Image.Image) else Image.open(source)
    size = size or max(im.size)
    tile = render_art(im, st, size)
    if tile is None:
        return None, None, None
    a = np.asarray(tile).astype(int)
    mark = (np.abs(a[:, :, :3] - np.array(st.ink)).max(2) <= 8) & (a[:, :, 3] > 200)
    if st.plate_mode == 'solid':
        mark = mark & ~(_surface(st, size)['band'] > 0.05)
    src_mask = _fr.despeckle(_ea.art_mask(im) > 0)
    return tile, _fr.bbox_of(_fr.despeckle(mark)), _fr.bbox_of(src_mask)


def gate_framing(style, pairs, tol=None):
    """Every source must keep its framing through the style. Returns (ok, message)."""
    from iconsgen import framing as _fr
    tol = _fr.TOLERANCE if tol is None else tol
    st = style if hasattr(style, 'plate') else style_mod.get(style)
    bad, checked = [], 0
    for source, _rendered in pairs:
        _, out, src = framing_of(source, st)
        if src is None or out is None:
            bad.append('%s: no mark' % getattr(source, 'filename', source))
            continue
        bound_fill = None if st.fit_is_own else st.fit_def.safe_box()
        ok, msg = _fr.allowed(src, out, bound_fill=bound_fill)
        if not ok:
            bad.append('%s: %s' % (getattr(source, 'filename', source), msg))
        checked += 1
    if bad:
        return False, '%d of %d marks broke framing (tolerance %.3f): %s' % (
            len(bad), checked, tol, '; '.join(bad[:5]))
    return True, '%d marks kept their source framing within %.3f' % (checked, tol)
