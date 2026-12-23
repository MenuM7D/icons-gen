#!/usr/bin/env python3
"""The byte-level release check: a claim about what changed has to match the APKs.

  python scripts/tile_diff.py --prev V2.apk --new V3.apk [--changed changed.json] [--kept kept.json]

`--changed` is the list of tiles the release says it changed; every one of them must differ between
the two packs. `--kept` is the list it says it left alone; every one of them must be identical. With
neither list it just prints the diff, which is what to use when writing the notes.

This is the check that would have caught a release note claiming a fix that never reached the APK.
"""
import argparse
import hashlib
import json
import os
import sys
import zipfile

PREFIX = 'res/drawable-nodpi'


def tiles(path):
    out = {}
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if name.startswith(PREFIX) and name.endswith('.png'):
                out[os.path.basename(name)] = hashlib.md5(z.read(name)).hexdigest()
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--prev', required=True)
    ap.add_argument('--new', required=True)
    ap.add_argument('--changed')
    ap.add_argument('--kept')
    a = ap.parse_args(argv)

    old, new = tiles(a.prev), tiles(a.new)
    common = sorted(set(old) & set(new))
    diff = [n for n in common if old[n] != new[n]]
    added = sorted(set(new) - set(old))
    gone = sorted(set(old) - set(new))
    print('%d tiles in both, %d changed, %d added, %d gone' % (len(common), len(diff), len(added), len(gone)))

    bad = []
    if a.changed:
        with open(a.changed) as f:
            claimed = json.load(f)
        for name in claimed:
            if name not in new:
                bad.append('%s: claimed changed, not in the new pack' % name)
            elif name not in old:
                bad.append('%s: claimed changed, not in the previous pack' % name)
            elif old[name] == new[name]:
                bad.append('%s: claimed changed, byte-identical to the previous pack' % name)
    if a.kept:
        with open(a.kept) as f:
            kept = json.load(f)
        for name in kept:
            if name in old and name in new and old[name] != new[name]:
                bad.append('%s: claimed kept, but it changed' % name)
    for line in bad:
        print('FAIL ' + line)
    if not bad:
        print('the claims match the packs')
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main())
