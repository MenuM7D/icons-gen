"""The five custom tiles, engraved from their real sources.

Same pass as the 48,102, but these five are built from the app's own artwork rather than from a
finished tile: DFast and NEXORA from their vectors, Gravity from the repo's 432 px foreground,
Instinct from the Play listing's 512 px icon, ANDCODE from the upstream 1024 master.

DFast is the one two-tone mark in the set. Its second chevron is fillAlpha 0.72 in the app's own
vector, so it is carried as its own art layer at 0.72 of the way from the plate to the paper
rather than flattened into the first - flattening it merges the double arrow into one.
"""
from __future__ import annotations

import os
import subprocess
import sys

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from iconsgen import style as S  # noqa: E402
from passes import engrave_pass as E  # noqa: E402

CONVERT = 'convert'
SIZE = 144
TONE = 0.72


def erode(m, k):
    p = np.pad(m, k, constant_values=False)
    out = m.copy()
    for dy in range(2 * k + 1):
        for dx in range(2 * k + 1):
            out = out & p[dy:dy + m.shape[0], dx:dx + m.shape[1]]
    return out


def render_svg(path, size=1024):
    out = path + '.png'
    subprocess.run([CONVERT, '-background', 'none', path, '-resize', '%dx%d' % (size, size), out],
                   check=True)
    return Image.open(out).convert('RGBA')


def mark_from_alpha(im):
    return np.asarray(im)[..., 3] > 128


def mark_from_bright(im, floor=110, inset=0.045):
    """The upstream master is a full-bleed navy tile: the mark is its bright pixels, and the tile's
    own lit edge is excluded by insetting the frame, the same move the pack rebuild makes with
    rim_band - otherwise the plate's outline comes through as a second frame inside ours."""
    from PIL import ImageDraw
    a = np.asarray(im.convert('RGBA')).astype(np.float32)
    bright = (a[..., :3].mean(2) > floor) & (a[..., 3] > 128)
    h, w = bright.shape
    m = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(m)
    ix, iy = int(w * inset), int(h * inset)
    d.rounded_rectangle([ix, iy, w - 1 - ix, h - 1 - iy], radius=int(0.20 * min(w, h)), fill=255)
    return bright & (np.asarray(m) > 0)


def mark_from_dark(im, floor=128):
    return np.asarray(im.convert('RGBA')).astype(np.float32)[..., :3].mean(2) < floor


def mark_from_illustration(im):
    a = np.asarray(im.convert('RGBA')).astype(np.int32)
    card = a[..., 3] > 170
    chroma = a[..., :3].max(2) - a[..., :3].min(2)
    return (card & ~erode(card, 7)) | (card & (chroma > 45))


ADAPTIVE = 72.0 / 108.0   # Android's adaptive icon: the visible area is the centre 72 of 108 dp


def frame_adaptive(mask, size=SIZE):
    """An adaptive foreground, framed the way the launcher frames it: the centre 72/108, scaled."""
    m = Image.fromarray((mask * 255).astype(np.uint8))
    w, h = m.size
    cw, ch = int(round(w * ADAPTIVE)), int(round(h * ADAPTIVE))
    x0, y0 = (w - cw) // 2, (h - ch) // 2
    return np.asarray(m.crop((x0, y0, x0 + cw, y0 + ch)).resize((size, size), Image.LANCZOS)) > 127


def frame_tile(mask, size=SIZE):
    """A source that is already a launcher tile: its own framing, scaled to the canvas."""
    m = Image.fromarray((mask * 255).astype(np.uint8))
    return np.asarray(m.resize((size, size), Image.LANCZOS)) > 127


def place_layers(masks, size=SIZE):
    """Place a group of layers as one mark: one crop, one scale, one offset for all of them.

    The geometry comes from E.placement, which returns the placed union on the canvas; the layers
    are cut to that union's source box and pasted into the union's placed box, so a layer can
    never be scaled differently from the mark it belongs to. (An earlier version scaled each crop
    to the canvas width instead of the placed width, which blew every mark up to the tile edge and
    cut it off.)
    """
    union = np.zeros_like(masks[0], bool)
    for m in masks:
        union |= m
    A, off, info = E.placement((union.astype(np.uint8)) * 255, size)
    if A is None:
        raise ValueError('empty mark')
    info['coverage'] = float(union.mean())
    placed = np.asarray(A) > 0
    ys, xs = np.nonzero(placed)
    dst = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    ys, xs = np.nonzero(union)
    src = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
    tw, th = dst[2] - dst[0], dst[3] - dst[1]
    out = []
    for m in masks:
        crop = Image.fromarray((m[src[1]:src[3], src[0]:src[2]] * 255).astype(np.uint8))
        crop = crop.resize((tw, th), Image.LANCZOS)
        field = Image.new('L', (size, size), 0)
        field.paste(crop, (dst[0], dst[1]))
        out.append(np.asarray(field, np.float32) / 255.0)
    info['placed_box'] = dst
    info['src_box'] = src
    return out, info


def compose(main, tone, st, size=SIZE):
    tile = E._compose(main, st, size)
    if tone is None:
        return tile
    a = np.asarray(tile).astype(np.float32)
    tone_rgb = np.array(st.ink, np.float32) * TONE + np.array(st.plate, np.float32) * (1 - TONE)
    cov = tone[..., None]
    a[:, :, :3] = a[:, :, :3] * (1 - cov) + tone_rgb * cov
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA')


def main(src, dst):
    os.makedirs(dst, exist_ok=True)
    st = S.get('engrave-ink')

    # DFast's own vector, written out as SVG: two chevrons, the second at the 0.72 the app gives it
    dfast_svg = '''<svg xmlns="http://www.w3.org/2000/svg" width="108" height="108" viewBox="0 0 108 108">
<path d="M39,32.75 L54,47.75 L69,32.75 L75.88,39.63 L54,61.5 L32.12,39.63 Z" fill="#fff"/>
<path d="M39,46.5 L54,61.5 L69,46.5 L75.88,53.38 L54,75.25 L32.12,53.38 Z" fill="#fff" fill-opacity="0.72"/>
</svg>'''
    open('/tmp/dfast_flat.svg', 'w').write(dfast_svg)
    da = np.asarray(render_svg('/tmp/dfast_flat.svg'))[..., 3]
    dfast_main = da > 230
    dfast_tone = (da > 60) & (da <= 230)

    nexora_svg = '''<svg xmlns="http://www.w3.org/2000/svg" width="108" height="108" viewBox="0 0 108 108">
<g transform="translate(25.2,27.6) scale(2.4)">
<path d="M12,2.6 L19.4,5.5 V11.3 C19.4,16.1 16.3,20.2 12,21.6 C7.7,20.2 4.6,16.1 4.6,11.3 V5.5 Z" fill="none" stroke="#fff" stroke-width="1.85" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M8.7,8.8 L12,14.1 L15.3,8.8" fill="none" stroke="#fff" stroke-width="1.9" stroke-linecap="round" stroke-linejoin="round"/>
<path d="M12,16.9 m-1.15,0 a1.15,1.15 0 1,0 2.3,0 a1.15,1.15 0 1,0 -2.3,0" fill="#fff"/>
</g></svg>'''
    open('/tmp/nexora_flat.svg', 'w').write(nexora_svg)

    jobs = {
        'dfast': ([frame_adaptive(dfast_main), frame_adaptive(dfast_tone)], True),
        'gravity': ([frame_adaptive(mark_from_illustration(
            Image.open(os.path.join(src, 'gravity_foreground.png'))))], False),
        'instinct': ([frame_tile(mark_from_dark(Image.open(os.path.join(src, 'instinct_icon.png'))))], False),
        'andcode': ([frame_tile(mark_from_bright(Image.open(os.path.join(src, 'andcode.png'))))], False),
        'nexora': ([frame_adaptive(mark_from_alpha(render_svg('/tmp/nexora_flat.svg')))], False),
    }
    for name, (masks, two_tone) in jobs.items():
        layers, info = place_layers(masks, SIZE)
        tile = compose(layers[0], layers[1] if two_tone and len(layers) > 1 else None, st, SIZE)
        tile.save(os.path.join(dst, '%s_144.png' % name), 'PNG', compress_level=6)
        print('%-9s scale %.3f (%s)  coverage %.2f  tone %s'
              % (name, info['scale'], info['reason'], info.get('coverage', -1), two_tone))


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
