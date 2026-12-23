"""Preview a style on a handful of icons before a full pass.

The rule from docs/icon-design.md: a style renders a few icons first, and the full pass only
starts once that preview has been looked at. This module is that step.
"""
from __future__ import annotations

import os
import random

import numpy as np
from PIL import Image, ImageDraw

from . import style as style_mod


def render_one(art_path: str, st: style_mod.Style, engine):
    """Render a single icon through the engine with this style."""
    im = Image.open(art_path)
    out = engine.render(im, st.engine_style(), frame=st.engine_frame())
    a = np.asarray(out).astype(np.float32)
    a[:, :, 3] = np.clip(a[:, :, 3] * (st.plate_alpha / 255.0), 0, 255)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def preview(name: str, src_dir: str, engine, out_path: str, count: int = 8,
            background: str | None = None, seed: int = 7, tile: int = 144) -> str:
    st = style_mod.get(name)
    files = sorted(f for f in os.listdir(src_dir) if f.lower().endswith('.png'))
    random.seed(seed)
    picks = random.sample(files, min(count, len(files)))
    tiles = [render_one(os.path.join(src_dir, f), st, engine) for f in picks]

    pad = 12
    if background and os.path.exists(background):
        bg = Image.open(background).convert('RGB')
        bg = bg.resize((len(tiles) * (tile + pad) + pad, tile + 2 * pad), Image.LANCZOS)
    else:
        bg = Image.new('RGB', (len(tiles) * (tile + pad) + pad, tile + 2 * pad), (24, 24, 26))
    sheet = bg.copy()
    for i, t in enumerate(tiles):
        sheet.paste(t, (pad + i * (tile + pad), pad), t)
    d = ImageDraw.Draw(sheet)
    d.text((pad, pad + tile + 2), st.describe(), fill=(255, 255, 255))
    sheet.save(out_path)
    return out_path


def report(name: str) -> str:
    st = style_mod.get(name)
    lines = [st.describe()]
    if st.accent:
        lines.append('accent on plate: %.2f:1' % st.accent_contrast)
    lines.append('frame ring visible inside the tile: %s' % st.ring_visible())
    return '\n'.join(lines)
