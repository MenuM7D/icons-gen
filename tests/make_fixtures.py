"""Synthetic source tiles for the framing gate: a rounded tile with a mark at a known framing."""
import os
import sys

from PIL import Image, ImageDraw

SIZE = 144
CASES = [
    ('wide', (0.06, 0.20, 0.94, 0.72)),
    ('tall', (0.28, 0.05, 0.72, 0.95)),
    ('small', (0.36, 0.36, 0.64, 0.64)),
    ('offset_up', (0.10, 0.03, 0.62, 0.55)),
    ('offset_left', (0.03, 0.22, 0.55, 0.74)),
    ('centred', (0.18, 0.18, 0.82, 0.82)),
    ('thin', (0.10, 0.44, 0.90, 0.56)),
    ('overflow', (-0.02, 0.10, 1.02, 0.90)),
]


def build(dst):
    os.makedirs(dst, exist_ok=True)
    for name, (x0, y0, x1, y1) in CASES:
        tile = Image.new('RGBA', (SIZE, SIZE), (0, 0, 0, 0))
        d = ImageDraw.Draw(tile)
        d.rounded_rectangle([0, 0, SIZE - 1, SIZE - 1], radius=int(0.42 * SIZE),
                            fill=(18, 18, 22, 255))
        d.rectangle([x0 * SIZE, y0 * SIZE, x1 * SIZE, y1 * SIZE], fill=(245, 245, 245, 255))
        tile.save(os.path.join(dst, '%s.png' % name))
    print('wrote %d fixtures to %s' % (len(CASES), dst))


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else '/tmp/framing-src')
