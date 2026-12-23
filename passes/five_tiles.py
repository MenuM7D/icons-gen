"""Build the five custom tiles from each app's own artwork, not from a screenshot.

Every tile is one mark in ink on the Blush plate, with the accent dot and the soft edge that
style.py declares. The only thing that differs per app is where the mark comes from and how it
is lifted out of the artwork:

  dfast     MenuM7D/dfast, drawable/ic_launcher_foreground.xml - a real vector. Two paths, the
            second at 0.72 alpha, which is kept as a lighter ink so the double chevron reads.
  gravity   MenuM7D/Gravity-note (private), mipmap-xxxhdpi/ic_launcher_foreground.png, 432 px.
            A full-colour illustration: the card silhouette comes from alpha, the card edge
            from the silhouette minus an eroded copy, the lines and badge from saturated pixels.
  instinct  Play listing co.instinct.mobile, the 512 px store icon. A black figure on white,
            so the mark is simply the dark pixels.
  andcode   yuga-hashimoto/and-code, brand/andcode_icon_master_1024.png. Already a mark.
  nexora    the NEXORA APK's adaptive icon: res/*.xml foreground, a 108x108 vector with a
            shield stroke, a check stroke and a dot. Strokes and dot in ink, the 18% fill
            dropped because it only exists to sit on that app's gradient background.

Usage: python3 passes/five_tiles.py <sources-dir> <out-dir>
where sources-dir holds dfast.svg, gravity_foreground.png, instinct_icon.png, andcode.png and
nexora.svg, prepared as described above.
"""
from __future__ import annotations

import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

PLATE = (254, 210, 222)
INK = (16, 3, 4)
DOT = (0xB9, 0x05, 0x13)
SIZE = 144
TILE_RADIUS = 0.235
MARK_SHARE = 0.66


def erode(m, k):
    p = np.pad(m, k, constant_values=False)
    out = m.copy()
    for dy in range(2 * k + 1):
        for dx in range(2 * k + 1):
            out = out & p[dy:dy + m.shape[0], dx:dx + m.shape[1]]
    return out


def dilate(m, k):
    return ~erode(~m, k)


def render_svg(path, size=1024):
    out = path + '.png'
    subprocess.run(['magick', '-background', 'none', path, '-resize', '%dx%d' % (size, size), out],
                   check=True)
    return Image.open(out).convert('RGBA')


def mark_from_alpha(im):
    return np.asarray(im)[..., 3] > 128


def mark_from_dark(im, floor=128):
    return np.asarray(im.convert('RGBA')).astype(np.float32)[..., :3].mean(2) < floor


def mark_from_illustration(im):
    """Card silhouette as an outline, plus the coloured strokes inside it."""
    a = np.asarray(im.convert('RGBA')).astype(np.int32)
    card = a[..., 3] > 170
    chroma = a[..., :3].max(2) - a[..., :3].min(2)
    return (card & ~erode(card, 7)) | (card & (chroma > 45))


def compose(mark, out_path):
    ys, xs = np.where(mark)
    crop = Image.fromarray((mark[ys.min():ys.max() + 1, xs.min():xs.max() + 1] * 255).astype(np.uint8))
    target = int(MARK_SHARE * SIZE)
    scale = target / max(crop.size)
    crop = crop.resize((max(1, int(crop.width * scale)), max(1, int(crop.height * scale))), Image.LANCZOS)

    unit = SIZE * 4
    m = Image.new('L', (unit, unit), 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, unit - 1, unit - 1], radius=int(TILE_RADIUS * unit), fill=255)
    hard = m.resize((SIZE, SIZE), Image.BOX)
    soft = m.filter(ImageFilter.GaussianBlur(4.0)).resize((SIZE, SIZE), Image.BOX)
    band = dilate(np.asarray(hard) > 110, 2) & ~erode(np.asarray(hard) > 110, 4)

    mk = np.zeros((SIZE, SIZE), np.float32)
    ox, oy = (SIZE - crop.width) // 2, (SIZE - crop.height) // 2
    mk[oy:oy + crop.height, ox:ox + crop.width] = np.asarray(crop).astype(np.float32) / 255

    dm = Image.new('L', (unit, unit), 0)
    r = int(0.028 * unit)
    ImageDraw.Draw(dm).ellipse([0.855 * unit - r, 0.145 * unit - r, 0.855 * unit + r, 0.145 * unit + r], fill=255)
    dotc = np.asarray(dm.resize((SIZE, SIZE), Image.BOX)).astype(np.float32) / 255

    out = np.zeros((SIZE, SIZE, 4), np.float32)
    out[..., 0], out[..., 1], out[..., 2] = PLATE
    for c in range(3):
        out[..., c] = out[..., c] * (1 - mk) + INK[c] * mk
    for c, v in enumerate(DOT):
        out[..., c] = out[..., c] * (1 - dotc) + v * dotc
    out[band, 0], out[band, 1], out[band, 2] = PLATE
    out[..., 3] = np.asarray(soft).astype(np.float32)
    Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGBA').save(out_path)


def main(src, dst):
    os.makedirs(dst, exist_ok=True)
    jobs = [
        ('dfast', lambda: mark_from_alpha(render_svg(os.path.join(src, 'dfast.svg')))),
        ('gravity', lambda: mark_from_illustration(Image.open(os.path.join(src, 'gravity_foreground.png')))),
        ('instinct', lambda: mark_from_dark(Image.open(os.path.join(src, 'instinct_icon.png')))),
        ('andcode', lambda: mark_from_alpha(Image.open(os.path.join(src, 'andcode.png')))),
        ('nexora', lambda: mark_from_alpha(render_svg(os.path.join(src, 'nexora.svg')))),
    ]
    for name, fn in jobs:
        compose(fn(), os.path.join(dst, name + '_144.png'))
        print('wrote', name)


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
