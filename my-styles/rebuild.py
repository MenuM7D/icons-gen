"""Rebuild one of our own icons from its folder, and check it against the drawable that shipped.

    python my-styles/rebuild.py <name> [--check]
    python my-styles/rebuild.py <name> --rasterise

The folder is the record and the build input: `icon.json` says where the source is and how to read
it, `source/` holds the asset itself, and `iconsgen.ownicons` turns the two into the renders and the
pack drawable. The pack build reads the same module, so there is one code path and nothing to drift.

`--check` rebuilds in memory and compares the bytes with `pack/<drawable>.png`, so a change that
would quietly alter a shipped icon fails instead of landing.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from iconsgen import ownicons  # noqa: E402


def main(argv):
    if not argv:
        print('usage: rebuild.py <%s> [--check|--rasterise]' % '|'.join(ownicons.folders()))
        return 2
    name = argv[0]
    folder = os.path.join(ownicons.ICONS, name)
    if not os.path.isdir(folder):
        print('no such icon: %s' % name)
        return 2
    if '--rasterise' in argv:
        print('%s: rasterised to %s' % (name, ownicons.rasterise(folder)))
        return 0
    if '--check' in argv:
        ok, msg = ownicons.check(folder)
        print(('OK   ' if ok else 'FAIL ') + msg)
        return 0 if ok else 1
    info, meta = ownicons.write(folder)
    print('%s: %s rebuilt, scale %.3f (%s), %d layers'
          % (name, meta['drawable'], info['scale'], info['reason'], len(meta['layers'])))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
