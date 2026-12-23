"""Rebuild one of our own icons from its folder, and check it against the drawable that shipped.

    python my-styles/rebuild.py <name> [--check]

The folder is the record: `icon.json` says where the source is and how to read it, `source/` holds
the asset itself, and this script turns the two into the renders and the pack drawable. Nothing
here reads anything outside the folder except the pass that does the engraving, so an icon can be
rebuilt from the repo alone.

`--check` rebuilds in memory and compares the bytes with `pack/<drawable>.png`, so a change that
would quietly alter a shipped icon fails instead of landing.
"""
from __future__ import annotations

import io
import json
import os
import subprocess
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(ROOT))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from iconsgen import style as style_mod  # noqa: E402
from passes import engrave_pass as E  # noqa: E402
from passes import five_engrave as F  # noqa: E402

SIZE = 144          # the size the pack ships these at
DRAWER = 132        # the size a launcher draws them at
ZOOM = 3            # the 3x inspection render
COLORS = 32         # the palette the pack writes


def load(folder):
    with open(os.path.join(folder, 'icon.json')) as f:
        return json.load(f)


def source_image(folder, meta):
    path = os.path.join(folder, meta['source'])
    raster = os.path.join(folder, meta.get('raster') or '')
    if meta['extraction'] == 'svg' and os.path.exists(raster):
        # The raster the drawable was actually built from, archived next to the vector. SVG
        # rasterisation differs between renderers, so the bytes that shipped come from here and
        # the vector stays as the editable original.
        return Image.open(raster).convert('RGBA')
    if meta['extraction'] == 'svg':
        # rendered in a scratch copy: the folder keeps only what came from the app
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
        a = np.asarray(im)[..., 3]
        return a
    if kind == 'illustration':
        return F.mark_from_illustration(im).astype(np.uint8) * 255
    if kind == 'dark':
        return F.mark_from_dark(im).astype(np.uint8) * 255
    if kind == 'bright':
        return F.mark_from_bright(im).astype(np.uint8) * 255
    raise SystemExit('unknown extraction %r in %s' % (kind, meta['source']))


def layers(folder, meta):
    """The art layers, one per tone, cut from the mark by the rules in the recipe.

    The rule is applied to the source's own values first, so a threshold is a threshold on the
    artwork; only then is the layer framed the way the launcher frames it.
    """
    raw = mask(folder, meta)
    out = []
    for layer in meta['layers']:
        rule = layer['rule']
        if rule == 'all':
            m = raw > 0
        elif rule == 'alpha>=230':
            m = raw >= 230
        elif rule == '60<=alpha<230':
            m = (raw >= 60) & (raw < 230)
        else:
            raise SystemExit('unknown rule %r' % rule)
        framed = F.frame_adaptive(m) if meta['framing'] == 'adaptive' else F.frame_tile(m)
        out.append(framed)
    return out


def render(folder, style='engrave-ink'):
    meta = load(folder)
    st = style_mod.get(style)
    masks = layers(folder, meta)
    placed, info = F.place_layers(masks, SIZE)
    tone = placed[1] if len(placed) > 1 else None
    tile = F.compose(placed[0], tone, st, SIZE)
    return tile, info, meta


def write(folder, out_dir=None):
    tile, info, meta = render(folder)
    out_dir = out_dir or folder
    rd = os.path.join(out_dir, 'renders')
    pd = os.path.join(out_dir, 'pack')
    os.makedirs(rd, exist_ok=True)
    os.makedirs(pd, exist_ok=True)
    tile.save(os.path.join(rd, '144.png'), 'PNG', compress_level=6)
    tile.resize((DRAWER, DRAWER), Image.LANCZOS).save(os.path.join(rd, '132.png'), 'PNG', compress_level=6)
    tile.resize((SIZE * ZOOM, SIZE * ZOOM), Image.NEAREST).save(
        os.path.join(rd, '432.png'), 'PNG', compress_level=6)
    q = tile.convert('RGBA').quantize(colors=COLORS, method=Image.FASTOCTREE)
    q.save(os.path.join(pd, meta['drawable'] + '.png'), 'PNG', compress_level=6)
    return info, meta


def check(folder):
    """The rebuild must reproduce the drawable that shipped, byte for byte."""
    tile, info, meta = render(folder)
    q = tile.convert('RGBA').quantize(colors=COLORS, method=Image.FASTOCTREE)
    buf = io.BytesIO()
    q.save(buf, 'PNG', compress_level=6)
    shipped = os.path.join(folder, 'pack', meta['drawable'] + '.png')
    if not os.path.exists(shipped):
        return False, '%s: no shipped drawable in pack/' % os.path.basename(folder)
    if open(shipped, 'rb').read() != buf.getvalue():
        return False, '%s: rebuild does not match pack/%s.png' % (os.path.basename(folder), meta['drawable'])
    return True, '%s: %s reproduced (scale %.3f, %s)' % (
        os.path.basename(folder), meta['drawable'], info['scale'], info['reason'])


def rasterise(folder, name, size=1024):
    """Re-render `source/<name>.svg` into `source/<name>.1024.png` with ImageMagick.

    Run this on a machine with a real SVG renderer when the vector changes; the archived raster is
    what the drawable is built from, so every machine reproduces the same pixels without one.
    """
    meta = load(folder)
    svg = os.path.join(folder, meta['source'])
    out = os.path.join(folder, meta['raster'])
    import shutil
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        copy = os.path.join(tmp, os.path.basename(svg))
        shutil.copyfile(svg, copy)
        im = F.render_svg(copy, size)
    im.save(out, 'PNG')
    print('%s: %s rasterised to %s (%dx%d)' % (name, meta['source'], meta['raster'], size, size))
    return 0


def folders():
    return sorted(d for d in os.listdir(ROOT)
                  if os.path.isdir(os.path.join(ROOT, d))
                  and os.path.exists(os.path.join(ROOT, d, 'icon.json')))


def main(argv):
    if not argv:
        print('usage: rebuild.py <%s> [--check|--rasterise]' % '|'.join(folders()))
        return 2
    name = argv[0]
    folder = os.path.join(ROOT, name)
    if not os.path.isdir(folder):
        print('no such icon: %s' % name)
        return 2
    if '--rasterise' in argv:
        return rasterise(folder, name)
    if '--check' in argv:
        ok, msg = check(folder)
        print(('OK   ' if ok else 'FAIL ') + msg)
        return 0 if ok else 1
    info, meta = write(folder)
    print('%s: %s rebuilt, scale %.3f (%s), %d layers'
          % (name, meta['drawable'], info['scale'], info['reason'], len(meta['layers'])))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
