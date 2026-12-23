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


def cut_coverage(size, radius, rough, seed=NOISE_SEED):
    """Coverage of a rounded tile whose boundary has been cut, not drawn."""
    S = (size * SS, size * SS)
    m = Image.new('L', S, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, S[0] - 1, S[1] - 1],
                                        radius=int(radius * max(S)), fill=255)
    cov = np.asarray(m.resize((size, size), Image.BOX)).astype(np.float32) / 255.0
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


def torn_coverage(size, radius, rough, seed=NOISE_SEED):
    """A fibrous torn edge: high-frequency, unquantised, no clean steps anywhere."""
    S = (size * SS, size * SS)
    m = Image.new('L', S, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, S[0] - 1, S[1] - 1],
                                        radius=int(radius * max(S)), fill=255)
    cov = np.asarray(m.resize((size, size), Image.BOX)).astype(np.float32) / 255.0
    amp = rough * size
    soft = np.asarray(Image.fromarray((cov * 255).astype(np.uint8)).filter(
        ImageFilter.GaussianBlur(max(0.6, amp * 0.9))), np.float32) / 255.0
    n = _noise(size, seed=seed ^ 0xBEEF)
    fine = _noise(size, seed=seed ^ 0xF00D)
    keep = (soft > (0.5 + (n - 0.5) * 0.5 + (fine - 0.5) * 0.35)) | (soft > 0.90)
    keep = Image.fromarray((keep * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.4))
    return np.clip(np.asarray(keep, np.float32) / 255.0, 0.0, 1.0)


def _erode(a, px):
    k = max(1, int(round(px)))
    m = Image.fromarray((a * 255).astype(np.uint8)).filter(ImageFilter.MinFilter(2 * k + 1))
    return np.asarray(m, np.float32) / 255.0


# --- the icon ---------------------------------------------------------------------------------

def _compose(g, st, size):
    """An art field in [0,1] -> the engraved tile. Shared by glyphs and by real artwork."""
    paper = np.array(st.plate, np.float32)
    ink = np.array(st.ink, np.float32)
    key = np.array(st.keyline if st.keyline is not None else st.ink, np.float32)

    if st.plate_mode == 'none':
        cov = np.zeros((size, size), np.float32)
    elif st.torn:
        cov = torn_coverage(size, st.tile_radius, st.edge_rough)
    else:
        cov = cut_coverage(size, st.tile_radius, st.edge_rough)

    lines = hatch(size, st.hatch_period, st.hatch_width, st.hatch_angle)
    if st.cross_hatch:
        lines = np.maximum(lines, hatch(size, st.hatch_period, st.hatch_width,
                                        st.hatch_angle + 90.0, phase=0.5))

    col = np.zeros((size, size, 3), np.float32)
    alpha = np.zeros((size, size), np.float32)

    if st.plate_mode == 'solid':
        hc = (lines * st.hatch_alpha)[..., None]
        col = paper * (1 - hc) + ink * hc
        alpha = cov.copy()
        gc = g[..., None]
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
            band = np.clip(g - _erode(g, st.keyline_width * size), 0.0, 1.0)
            bc = band[..., None]
            col = col * (1 - bc) + key * bc
    else:
        # no tile: the mark is paper, cut straight onto whatever is behind it
        gc = g[..., None]
        col = paper * gc
        alpha = g.copy()
        band = np.clip(g - _erode(g, st.keyline_width * size), 0.0, 1.0)
        bc = band[..., None]
        col = col * (1 - bc) + key * bc
        alpha = np.maximum(alpha, band)

    # the printed contour, inside the cut edge
    if st.keyline is not None and st.plate_mode == 'solid':
        band = np.clip(cov - _erode(cov, st.keyline_width * size), 0.0, 1.0)
        # the contour is inked by hand, so its weight is uneven: the same cut field thins it
        band = band * (0.70 + 0.30 * _noise(size, seed=NOISE_SEED ^ 0x5A5A))
        # the contour is printed, so it breaks where the ink did not take
        band = band * (_noise(size, seed=NOISE_SEED ^ 0x1234) > 0.18)
        bc = band[..., None]
        col = col * (1 - bc) + key * bc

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


def art_field(im, size, share=0.66):
    """Real artwork -> an art field in the tile.

    The mask is the same one the 48,106-icon rebuild used: bright pixels plus anything that
    stands out from its own blur, with the source tile's own rim ignored. It is cropped to the
    mark, then set to `share` of the canvas, so a source that fills its tile and one that floats
    small both land at the same optical size.
    """
    art = engrave_art.art_mask(im)
    A = Image.fromarray(art)
    box = A.getbbox()
    if box is None:
        return None
    A = A.crop(box)
    w, h = A.size
    k = (size * share) / max(w, h)
    A = A.resize((max(1, int(round(w * k))), max(1, int(round(h * k)))), Image.LANCZOS)
    field = Image.new('L', (size, size), 0)
    field.paste(A, ((size - A.size[0]) // 2, (size - A.size[1]) // 2))
    return np.asarray(field, np.float32) / 255.0


def render_art(im, st, size=CANVAS):
    """A real source icon (the pack's own artwork) -> an engraved tile, or None if it has no art."""
    st.validate()
    if not isinstance(im, Image.Image):
        im = Image.open(im)
    g = art_field(im, size, st.glyph_scale or 0.66)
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


if __name__ == '__main__':
    a = style_mod.get('engrave')
    b = style_mod.get('engrave-ink')
    print(fit_sheet('/downloads/engrave-fit.png', [a, b]))
    print(icons_sheet('/downloads/engrave-3x.png', [a, b]))
