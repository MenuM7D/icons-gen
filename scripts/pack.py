"""Lay rendered tiles into a base pack, entry by entry, keeping the base's zip metadata.

    python scripts/pack.py --base Shadow-Glass-V5.apk --tiles tiles/ --out build.apk

Every entry of the base is copied as it stands - name, order, timestamp, compression and external
attributes - and only the entries whose basename appears in ``--tiles`` are replaced with the bytes
from that directory. That is what makes a build accountable: the difference between the base and
the result is exactly the tiles you named, and nothing else in the archive moves.

No signing here. The result is an unsigned archive; sign it with the release key afterwards, then
zipalign, in that order.
"""
from __future__ import annotations

import argparse
import os
import zipfile

TILE_DIR = 'res/drawable-nodpi-v4/'


def tile_bytes(tiles_dir):
    """basename -> bytes for every PNG in a tiles directory."""
    out = {}
    for name in sorted(os.listdir(tiles_dir)):
        if name.lower().endswith('.png'):
            with open(os.path.join(tiles_dir, name), 'rb') as fh:
                out[name] = fh.read()
    return out


def swap(base_apk, tiles_dir, out_apk, prefix=TILE_DIR):
    """Write `out_apk` as `base_apk` with the tiles in `tiles_dir` replaced.

    Returns (replaced, missing): the names actually swapped, and the tile names the directory held
    that the base does not contain.
    """
    tiles = tile_bytes(tiles_dir)
    replaced, seen = [], set()
    with zipfile.ZipFile(base_apk) as zin, zipfile.ZipFile(out_apk, 'w') as zout:
        for item in zin.infolist():
            base = item.filename.rsplit('/', 1)[-1]
            data = zin.read(item.filename)
            if item.filename.startswith(prefix) and base in tiles:
                data = tiles[base]
                replaced.append(base)
                seen.add(base)
            info = zipfile.ZipInfo(item.filename, item.date_time)
            info.compress_type = item.compress_type
            info.external_attr = item.external_attr
            info.internal_attr = item.internal_attr
            info.create_system = item.create_system
            info.comment = item.comment
            zout.writestr(info, data)
            # zipfile stamps a default mode on an entry whose external_attr is 0 (the signature
            # block is written that way); put the base's own value back so the archive matches
            info.external_attr = item.external_attr
    return replaced, sorted(set(tiles) - seen)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--base', required=True, help='the pack to build on')
    ap.add_argument('--tiles', required=True, help='directory of replacement tiles, by basename')
    ap.add_argument('--out', required=True, help='the archive to write')
    a = ap.parse_args(argv)
    replaced, missing = swap(a.base, a.tiles, a.out)
    print('%d tiles replaced -> %s' % (len(replaced), a.out))
    for name in replaced:
        print('  ' + name)
    for name in missing:
        print('  not in the base: ' + name)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
