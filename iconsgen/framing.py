"""A mark keeps its own framing.

The engine draws a source icon's mark into a tile of the same canvas, so the mark's scale, its
position and its symmetry are the source's, not the engine's. This module is the measurement
behind that rule: two marks are compared on the ink's bounding box and its centre, as fractions
of the tile, and a difference larger than the tolerance is a failure.

It exists because a pass that normalised every mark to a fixed fraction of the tile turned a
full-bleed handset into a small one floating in the middle of its tile. Nothing looked wrong in a
sheet of drawn glyphs; it was only visible against the pack it replaced. A rule with a number in
it is the only kind that cannot drift back.
"""
from __future__ import annotations

import numpy as np

TOLERANCE = 0.02      # 2% of the tile on any edge or on the centre
MIN_FILL = 0.30       # a mark smaller than this reads as a speck; the engine may enlarge it
SAFE = 0.02           # the closest a mark may come to the tile edge


def despeckle(mask, min_share=0.0005):
    """Drop isolated specks: a mark's framing is not set by debris in the source's corner.

    Two of the pack's own drawables carry a 1-2 px dot in the top-left corner, a leftover in the
    artwork itself. The dot sits outside a rounded tile's corner and is cut away, so comparing
    boxes without this step reports the mark as having shrunk. Components below `min_share` of
    the canvas (0.05%, i.e. 10 px at 144) are not the mark.
    """
    from collections import deque
    keep = np.zeros_like(mask, dtype=bool)
    seen = np.zeros_like(mask, dtype=bool)
    h, w = mask.shape
    floor = max(4, int(round(min_share * mask.size)))
    for y0, x0 in zip(*np.nonzero(mask)):
        if seen[y0, x0]:
            continue
        q = deque([(y0, x0)])
        seen[y0, x0] = True
        blob = []
        while q:
            y, x = q.popleft()
            blob.append((y, x))
            for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                ny, nx = y + dy, x + dx
                if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not seen[ny, nx]:
                    seen[ny, nx] = True
                    q.append((ny, nx))
        if len(blob) >= floor:
            for y, x in blob:
                keep[y, x] = True
    return keep


def bbox_of(mask):
    """Ink bounding box and centre of a boolean mask, as fractions of its own canvas."""
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return None
    h, w = mask.shape
    x0, x1 = xs.min() / w, (xs.max() + 1) / w
    y0, y1 = ys.min() / h, (ys.max() + 1) / h
    return dict(x0=x0, y0=y0, x1=x1, y1=y1,
                cx=(x0 + x1) / 2.0, cy=(y0 + y1) / 2.0,
                w=x1 - x0, h=y1 - y0, fill=max(x1 - x0, y1 - y0))


def allowed(src, out, bound_fill=None):
    """True when `out` keeps `src`'s framing, or differs only by a correction the rule allows.

    Allowed: a mark that would overflow the tile may be shrunk about its own centre, a mark below
    the floor may be enlarged, and either may be moved by the smallest amount that keeps it inside
    the safe area. `bound_fill` is the largest mark the tile's own shape can hold without cutting
    it, so a mark that was drawn for a wider shape may come down to it and no further. Not allowed:
    a uniform re-scale towards a target size, or a shift towards the ink's centre of mass.
    """
    if src is None or out is None:
        return False, 'no mark to measure'
    if src['fill'] <= 1.0 - 2 * SAFE and src['fill'] >= MIN_FILL:
        if abs(out['fill'] - src['fill']) > TOLERANCE:
            if not (bound_fill is not None and src['fill'] > bound_fill
                    and out['fill'] <= bound_fill + TOLERANCE):
                return False, ('mark scaled %.3f -> %.3f with no bound to justify it'
                               % (src['fill'], out['fill']))
    if out['fill'] > 1.0 - 2 * SAFE + TOLERANCE:
        return False, 'mark overflows the safe area (%.3f)' % out['fill']
    allowed_shift = max(0.0, src['fill'] / 2.0 + SAFE - 0.5)
    drift = max(abs(out['cx'] - src['cx']), abs(out['cy'] - src['cy']))
    if drift > TOLERANCE + allowed_shift:
        return False, 'mark moved %.3f from its source position' % drift
    return True, 'framing kept: %.3f -> %.3f, drift %.3f' % (src['fill'], out['fill'], drift)
