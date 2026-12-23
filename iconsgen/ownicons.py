"""Our own icons: one folder per icon, and the build that reads it.

`my-styles/<name>/` is the source of truth for the icons we build ourselves, not a copy of what the
engine produced. Each folder holds the source asset with its provenance, the exact raster the
drawable is built from, the recipe that says how to read it, the renders, the pack drawable that
shipped, and a doc. The pack build and `my-styles/rebuild.py` both go through this module, so there
is one code path and nothing to drift.

    from iconsgen import ownicons
    ownicons.folders()          # ['andcode', 'dfast', ...]
    tile, info = ownicons.render('my-styles/dfast')
    ownicons.check('my-styles/dfast')
"""
from __future__ import annotations

import io
import json
import os

import numpy as np
from PIL import Image

from iconsgen import style as style_mod
from passes import five_engrave as F

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ICONS = os.path.join(ROOT, 'my-styles')

SIZE = 144          # the size the pack ships these at
DRAWER = 132        # the size a launcher draws them at
ZOOM = 3            # the 3x inspection render
COLORS = 32         # the palette the pack writes


def folders(icons_dir=None):
    d = icons_dir or ICONS
    return sorted(n for n in os.listdir(d)
                  if os.path.isdir(os.path.join(d, n))
                  and os.path.exists(os.path.join(d, n, 'icon.json')))


def load(folder):
    with open(os.path.join(folder, 'icon.json')) as f:
        return json.load(f)


def source_image(folder, meta):
    path = os.path.join(folder, meta['source'])
    raster = os.path.join(folder, meta['raster']) if meta.get('raster') else ''
    if meta['extraction'] == 'svg' and raster and os.path.exists(raster):
        # The raster the drawable was actually built from, archived next to the vector. SVG
        # rasterisation differs between renderers, so the bytes that shipped come from here and
        # the vector stays as the editable original.
        return Image.open(raster).convert('RGBA')
    if meta['extraction'] == 'svg':
        import shutil
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            copy = os.path.join(tmp, os.path.basename(path))
            shutil.copyfile(path, copy)
            return F.render_svg(copy, 1024)
    return Image.open(path).convert('RGBA')


def mask(folder, meta):
    """The mark, from the source, by the extraction the recipe names."""
    im = source_image(folder, meta)
    kind = meta['extraction']
    if kind == 'svg':
        return np.asarray(im)[..., 3]
    if kind == 'illustration':
        return F.mark_from_illustration(im).astype(np.uint8) * 255
    if kind == 'dark':
        return F.mark_from_dark(im).astype(np.uint8) * 255
    if kind == 'bright':
        return F.mark_from_bright(im).astype(np.uint8) * 255
    raise SystemExit('unknown extraction %r in %s' % (kind, meta['source']))


_OPS = {
    '>': lambda v, t: v > t,
    '>=': lambda v, t: v >= t,
    '<': lambda v, t: v < t,
    '<=': lambda v, t: v <= t,
}


def rule_mask(raw, rule):
    """One tone layer, from a rule written the way the artwork reads: 'alpha>230',
    '60<=alpha<=230', 'alpha>128', or 'all' for everything the extraction found."""
    if rule == 'all':
        return raw > 0
    text = rule.replace(' ', '')
    if 'alpha' not in text:
        raise SystemExit('unknown rule %r' % rule)
    left, right = text.split('alpha')
    m = raw >= 0  # every pixel, then narrowed by the comparisons
    if left:
        # "60<alpha" and "60<=alpha" are lower bounds on alpha
        if left.endswith('<='):
            m = m & (raw >= float(left[:-2]))
        elif left.endswith('<'):
            m = m & (raw > float(left[:-1]))
        else:
            raise SystemExit('unknown rule %r' % rule)
    if right:
        for op in ('>=', '<=', '>', '<'):
            if right.startswith(op):
                m = m & _OPS[op](raw, float(right[len(op):]))
                break
        else:
            raise SystemExit('unknown rule %r' % rule)
    return m


def layers(folder, meta):
    """The art layers, one per tone, cut from the mark by the rules in the recipe.

    The rule is applied to the source's own values first, so a threshold is a threshold on the
    artwork; only then is the layer framed the way the launcher frames it.
    """
    raw = mask(folder, meta)
    out = []
    for layer in meta['layers']:
        m = rule_mask(raw, layer['rule'])
        framed = F.frame_adaptive(m) if meta['framing'] == 'adaptive' else F.frame_tile(m)
        out.append(framed)
    return out


def render(folder, style='engrave-ink'):
    meta = load(folder)
    st = style_mod.get(style)
    masks = layers(folder, meta)
    placed, info = F.place_layers(masks, SIZE)
    tone = placed[1] if len(placed) > 1 else None
    return F.compose(placed[0], tone, st, SIZE), info, meta


def quantise(tile):
    return tile.convert('RGBA').quantize(colors=COLORS, method=Image.FASTOCTREE)


def write(folder):
    tile, info, meta = render(folder)
    rd = os.path.join(folder, 'renders')
    pd = os.path.join(folder, 'pack')
    os.makedirs(rd, exist_ok=True)
    os.makedirs(pd, exist_ok=True)
    tile.save(os.path.join(rd, '144.png'), 'PNG', compress_level=6)
    tile.resize((DRAWER, DRAWER), Image.LANCZOS).save(
        os.path.join(rd, '132.png'), 'PNG', compress_level=6)
    tile.resize((SIZE * ZOOM, SIZE * ZOOM), Image.NEAREST).save(
        os.path.join(rd, '432.png'), 'PNG', compress_level=6)
    quantise(tile).save(os.path.join(pd, meta['drawable'] + '.png'), 'PNG', compress_level=6)
    return info, meta


def check(folder):
    """The rebuild must reproduce the drawable that shipped, byte for byte."""
    tile, info, meta = render(folder)
    buf = io.BytesIO()
    quantise(tile).save(buf, 'PNG', compress_level=6)
    shipped = os.path.join(folder, 'pack', meta['drawable'] + '.png')
    if not os.path.exists(shipped):
        return False, '%s: no shipped drawable in pack/' % os.path.basename(folder)
    if open(shipped, 'rb').read() != buf.getvalue():
        return False, '%s: rebuild does not match pack/%s.png' % (
            os.path.basename(folder), meta['drawable'])
    return True, '%s: %s reproduced (scale %.3f, %s)' % (
        os.path.basename(folder), meta['drawable'], info['scale'], info['reason'])


def rasterise(folder, size=1024):
    """Re-render `source/<name>.svg` into the archived raster, with ImageMagick.

    Run on a machine with a real SVG renderer when the vector changes. Everything after this reads
    the raster, so a rebuild needs nothing but Python.
    """
    import shutil
    import tempfile
    meta = load(folder)
    svg = os.path.join(folder, meta['source'])
    out = os.path.join(folder, meta['raster'])
    with tempfile.TemporaryDirectory() as tmp:
        copy = os.path.join(tmp, os.path.basename(svg))
        shutil.copyfile(svg, copy)
        im = F.render_svg(copy, size)
    im.save(out, 'PNG')
    return out
