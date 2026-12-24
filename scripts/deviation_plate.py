#!/usr/bin/env python3
"""Record the median plate of a built pack, for the sets that have no plate of their own.

  python scripts/deviation_plate.py <apk|dir> [-o deviation-plate.png]

The frame rule measures a tile against the pack's own median plate, which `measure_apk` and
`measure_dir` read from the pack itself. The fixtures and `my-styles/*/pack` are a handful of
tiles: too few to have a plate of their own, so they are measured against the plate recorded
here, taken from the pack they shipped in. Re-record it when the shipped pack changes.

Prints the plate's own numbers, so the file can be checked against the pack it came from.
"""
import argparse
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from iconsgen import deviation as dev  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('pack', help='a built APK, or a directory of tiles')
    ap.add_argument('-o', '--out', default=dev.PLATE_FILE)
    a = ap.parse_args(argv)

    if os.path.isdir(a.pack):
        names = [n for n in sorted(os.listdir(a.pack)) if n.endswith('.png')]
        pairs = [(n, open(os.path.join(a.pack, n), 'rb').read())
                 for n in dev.sample_names(names)]
    else:
        import zipfile
        with zipfile.ZipFile(a.pack) as z:
            names = [n for n in z.namelist()
                     if n.startswith('res/drawable-nodpi') and n.endswith('.png')]
            pairs = [(os.path.basename(n), z.read(n)) for n in dev.sample_names(names)]

    plate = dev.median_plate(pairs)
    if plate is None:
        print('deviation-plate: %d tiles is not enough to read a plate from (need %d)'
              % (len(pairs), dev.MIN_TILES))
        return 1
    dev.save_plate(plate, a.out)
    inside = plate[1] > 0.30
    print('deviation-plate: %s from %d of %d tiles' % (a.out, len(pairs), len(names)))
    print('  plate alpha %.3f, plate luminance %.1f, covers %.1f%% of the tile'
          % (float(np.median(plate[1][inside])), float(np.median(plate[0][inside])),
             100.0 * float(inside.mean())))
    return 0


if __name__ == '__main__':
    sys.exit(main())
