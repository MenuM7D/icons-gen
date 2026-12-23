"""The iOS pass: the same glyphs and the same engine, with Apple's conventions instead of Android's.

What differs from the Blush pass, and why each one is a real difference rather than a coat of paint:

- shape      iOS masks with a superellipse (a squircle), not a rounded rectangle, so the engine
             gained squircle_coverage(). An App Store asset is a full-bleed square with no
             alpha anyway: the OS applies the mask, the artwork must not, so the pass renders
             an opaque square and only the preview masks it.
- field      a platform field, not a blush plate: a vertical system-blue gradient, drawn by
             render_ios(), because the woodcut engine paints one flat plate colour.
- weight     the glyph is set to 0.56 of the canvas, which is the optical size iOS glyphs sit
             at inside the mask, rather than the 0.235-radius tile of the Android pack.
- nothing else: no ring, no grain, no carve, no accent dot. iOS icons do not carry a frame,
             so every one of those engine stages is switched off rather than re-tuned.
"""
from __future__ import annotations

import os
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import engine  # noqa: E402
from iconsgen import glyphlib, glyphs, style as style_mod  # noqa: E402

GLYPH_SHARE = 0.56
CANVAS = 1024


def render(name, st, size=CANVAS):
    mask = glyphlib.draw(glyphs.GLYPHS[name], int(size * GLYPH_SHARE))
    field = Image.new('L', (size, size), 0)
    off = (size - mask.size[0]) // 2
    field.paste(mask, (off, off))
    stt = dict(plate_rgb=st.plate, ink_rgb=st.ink, bg=st.background)
    return engine.render_ios(field, stt, size=size)


STAND_INS = {
    'browser': "Safari's compass", 'gallery': "Photos' flower", 'maps': "Maps' map",
    'store': "App Store's A", 'files': "Files' folder", 'video': "Apple TV's mark",
    'weather': "Weather's sun-and-cloud", 'notes': "Notes' paper",
}


def sheet(st, out_path, cols=4, cell=260, pad=26, backdrop=(12, 12, 14)):
    names = list(glyphs.GLYPHS)
    rows = (len(names) + cols - 1) // cols
    W = cols * (cell + pad) + pad
    H = rows * (cell + pad + 22) + pad + 66
    canvas = Image.new('RGB', (W, H), backdrop)
    d = ImageDraw.Draw(canvas)
    try:
        font = ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf', 17)
    except Exception:
        font = ImageFont.load_default()
    d.text((pad, 12), 'iOS per-app tones  -  %d glyphs, opaque 1024, squircle mask for preview only'
           % len(names), font=font, fill=(235, 235, 240))
    d.text((pad, 30), '* stand-in: our glyph in Apple\'s colour, not Apple\'s own mark', font=font,
           fill=(150, 150, 160))
    cov = engine.squircle_coverage((cell, cell))
    for i, name in enumerate(names):
        app = style_mod.get('ios-' + name) if ('ios-' + name) in style_mod.STYLE_DEFS else st
        icon = render(name, app).resize((cell, cell), Image.LANCZOS)
        a = np.asarray(icon).astype(np.float32)
        m = cov[..., None]
        out = a * m + np.array(backdrop, np.float32) * (1 - m)
        tile = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), 'RGB')
        x = pad + (i % cols) * (cell + pad)
        y = 66 + pad + (i // cols) * (cell + pad + 22)
        canvas.paste(tile, (x, y))
        lab = name + (' *' if name in STAND_INS else '')
        d.text((x + 4, y + cell + 3), lab, font=font, fill=(200, 200, 210))
    canvas.save(out_path)
    return out_path, canvas.size


if __name__ == '__main__':
    st = style_mod.get('ios')
    out = sys.argv[1] if len(sys.argv) > 1 else '/downloads/ios-sheet.png'
    print(sheet(st, out))
