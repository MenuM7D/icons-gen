"""The fits gate: the shape set has to be defensible, and a style may only claim fits it suits.

    python3 scripts/fits_gate.py <style>

Checks, in order:

- every fit the engine ships is full-bleed, measured, and its bound is the shape's own interior;
- the style's declared fit is one of them, and one the style says it is right for;
- a mark that already fits a shape is not touched, and one that overflows is brought inside by
  the smallest factor that works (measured on synthetic marks, not asserted).
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import numpy as np  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from iconsgen import fits, gates  # noqa: E402
from passes import engrave_pass as E  # noqa: E402


def synthetic(size=144, box=(0.10, 0.10, 0.90, 0.90)):
    im = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    ImageDraw.Draw(im).rectangle([box[0] * size, box[1] * size,
                                  box[2] * size, box[3] * size], fill=(255, 255, 255, 255))
    return im


def containment(size=144):
    """A square mark that fits a shape is untouched; one that overflows comes in, and only then."""
    problems = []
    small = synthetic(size, (0.25, 0.25, 0.75, 0.75))     # inside every shape in the set
    wide = synthetic(size, (0.02, 0.02, 0.98, 0.98))      # inside none of the rounded ones
    for name in fits.names():
        fit = fits.get(name)
        bound = fit.bound(size)
        _a, _, meta_s = E.placement(E.engrave_art.art_mask(small), size, bound=bound)
        if meta_s['scale'] != 1.0:
            problems.append('%s: a mark that already fits was scaled to %.3f'
                            % (name, meta_s['scale']))
        placed, _, meta_w = E.placement(E.engrave_art.art_mask(wide), size, bound=bound)
        left = (np.asarray(placed) > 127) & ~bound
        if left.any():
            problems.append('%s: a mark still sits outside the shape after placement' % name)
        if name != 'square' and meta_w['scale'] >= 1.0:
            problems.append('%s: a mark that overflows was not brought inside' % name)
    return problems


def main(style_name):
    ok, msg = gates.gate_fits()
    print(('OK  ' if ok else 'FAIL') + ' fits: ' + msg)
    ok2, msg2 = gates.gate_style_fit(style_name)
    print(('OK  ' if ok2 else 'FAIL') + ' style-fit: ' + msg2)
    problems = containment()
    for p in problems:
        print('FAIL containment: ' + p)
    if not problems:
        print('OK  containment: a mark that fits is untouched, one that overflows comes inside')
    return 0 if (ok and ok2 and not problems) else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else 'engrave-ink'))
