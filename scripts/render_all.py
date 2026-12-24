"""Render every icon in a source pack through the glass pass.

    python scripts/render_all.py --source Glassify-Dark.apk --out tiles/

The source is the theme pack the icons come from; every ``res/drawable-nodpi-v4/*.png`` in it is
rendered at the pack's size (144) and written to ``--out`` under the same basename, 64 colours,
FASTOCTREE, deflate level 6 - the settings the shipped Shadow Glass packs were built with.

Nothing here knows about a particular theme or a particular build: the paths come in as arguments
and the output is a directory of tiles that ``scripts/pack.py`` lays into a base APK.

The render is deterministic: the same source bytes and the same pass give the same tile bytes.
"""
from __future__ import annotations

import argparse
import io
import os
import sys
import zipfile
from multiprocessing import Pool

from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from passes import glass_pass  # noqa: E402

TILE_DIR = 'res/drawable-nodpi-v4/'


def tiles_of(apk, prefix=TILE_DIR):
    """The icon names in a pack, in archive order."""
    with zipfile.ZipFile(apk) as z:
        return [n for n in z.namelist() if n.startswith(prefix) and n.endswith('.png')]


def render_one(job):
    src_apk, name, out_dir, size, colors, compress_level = job
    with zipfile.ZipFile(src_apk) as z:
        raw = z.read(name)
    art = Image.open(io.BytesIO(raw)).convert('RGBA')
    tile = glass_pass.render(art, size)
    out = os.path.join(out_dir, os.path.basename(name))
    tile.convert('RGBA').quantize(colors=colors, method=Image.FASTOCTREE).save(
        out, 'PNG', compress_level=compress_level, optimize=False)
    return out


def render_all(src_apk, out_dir, size=144, colors=64, compress_level=6, jobs=16, names=None):
    """Render a pack's icons into `out_dir`; returns the list of written paths."""
    os.makedirs(out_dir, exist_ok=True)
    todo = names if names is not None else tiles_of(src_apk)
    work = [(src_apk, n, out_dir, size, colors, compress_level) for n in todo]
    if jobs and jobs > 1:
        with Pool(jobs) as pool:
            return pool.map(render_one, work, chunksize=64)
    return [render_one(w) for w in work]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--source', required=True, help='the theme APK the icons are rendered from')
    ap.add_argument('--out', required=True, help='directory to write the tiles into')
    ap.add_argument('--size', type=int, default=144)
    ap.add_argument('--colors', type=int, default=64)
    ap.add_argument('--compress-level', type=int, default=6)
    ap.add_argument('--jobs', type=int, default=16)
    ap.add_argument('--only', nargs='*', help='render only these tile names (with or without .png)')
    a = ap.parse_args(argv)
    names = None
    if a.only:
        names = [n if n.startswith(TILE_DIR) else TILE_DIR + (n if n.endswith('.png') else n + '.png')
                 for n in a.only]
    written = render_all(a.source, a.out, a.size, a.colors, a.compress_level, a.jobs, names)
    print('%d tiles -> %s' % (len(written), a.out))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
