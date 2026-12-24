#!/usr/bin/env python3
"""The deviation gate. See iconsgen/deviation.py.

  python scripts/deviation_gate.py <apk|dir>      a built pack, against its own statistics and
                                                  its own median plate
  python scripts/deviation_gate.py --own          our icons in my-styles, against the recorded
                                                  reference from the shipped pack

Exit 1 on any finding. `deviation-exceptions.json` records an intentional difference with its
reason; without a reason the gate stays red.
"""
import argparse
import glob
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from iconsgen import deviation as dev  # noqa: E402


def own_rows():
    pairs = []
    for path in sorted(glob.glob(os.path.join('my-styles', '*', 'pack', '*.png'))):
        with open(path, 'rb') as f:
            pairs.append((os.path.basename(path), f.read()))
    # our five are a handful of tiles: too few for a plate of their own, so they are measured
    # against the plate recorded from the shipped pack
    return dev.measure_pairs(pairs, dev.load_plate())


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('pack', nargs='?', help='a built APK, or a directory of tiles')
    ap.add_argument('--own', action='store_true', help='our icons, against the recorded reference')
    ap.add_argument('--plate', action='store_true',
                    help='measure against the plate recorded from the shipped pack, so the frame '
                         'rule is on for a pack too small to have a plate of its own')
    ap.add_argument('--exceptions', help='path to the exceptions file')
    a = ap.parse_args(argv)

    if a.own:
        rows = own_rows()
        if not rows:
            print('deviation: no tiles in my-styles/*/pack')
            return 1
        ref = dev.load_reference()
        if ref is None:
            print('deviation: deviation-reference.json is missing, so our icons have no pack to be measured against')
            return 1
        ok, lines = dev.check(rows, dev.load_exceptions(a.exceptions)[0], reference=ref)
    elif a.pack and os.path.isdir(a.pack):
        plate = dev.load_plate() if a.plate else None
        ref = dev.load_reference() if a.plate else None
        ok, lines = dev.check(dev.measure_dir(a.pack, plate), dev.load_exceptions(a.exceptions)[0],
                              reference=ref)
    elif a.pack:
        plate = dev.load_plate() if a.plate else None
        ref = dev.load_reference() if a.plate else None
        ok, lines = dev.check(dev.measure_apk(a.pack, plate), dev.load_exceptions(a.exceptions)[0],
                              reference=ref)
    else:
        ap.error('give a pack, or --own')

    print('deviation: %s' % ('PASS' if ok else 'FAIL'))
    for line in lines:
        print('  ' + line)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
