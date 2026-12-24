"""The deviation gate: a tile may not differ from its own pack without a recorded reason.

A pack is one object made of thousands of tiles, so a tile that differs from the rest is a defect
even when nothing else about it is wrong: the eye finds it in a drawer of forty before it finds
anything else. This measures every tile against the pack's own statistics and names the ones that
fall outside, so the class of error that shipped the Instinct icon cannot pass again.

Three kinds of rule:

  structural   every tile in a pack has the same size, the same plate and the same shape
  statistical  the mark's size and ink vary with the artwork, so they are compared with the pack's
               own median and spread, and a tile beyond SIGMA robust deviations is named
  residual     the pack's own median plate is subtracted from every tile, so what is left is the
               mark and whatever the tile carries that the pack does not: a faint straight edge
               standing alone in the plate, with its twin facing it across the mark, is the edge
               of a rectangle the tile was cut from, not artwork

Our own icons are held to the same rule: there is no exemption list, only `deviation-exceptions.json`,
where an intentional difference has to carry its reason in the repository or the gate stays red. An
exception with an empty reason, or one naming a tile the pack does not contain, is a failure too.
"""
from __future__ import annotations

import io
import json
import os
import random
import zipfile

import numpy as np
from PIL import Image, ImageFilter

SIGMA = 6.0             # robust deviations from the pack median before a tile is named
MARK_MIN = 0.65         # a mark smaller than this fraction of the pack's median mark is a finding
MARK_MAX = 1.40         # and so is one larger than this
AREA_MIN = 0.10         # the same, for how much ink the mark carries (thin line marks are normal)
AREA_MAX = 3.00
MIN_TILES = 24          # below this a pack has no statistics of its own, and the reference is used
SIZE = 144              # the size a pack ships at; a tile at another size is a structural finding
ALPHA_TOL = 0.05        # the plate's alpha, as a fraction
LUM_TOL = 15.0          # the plate's luminance, 0-255
OPAQUE_TOL = 0.02       # how much of the tile the plate covers
FLOOR = {'mark_max': 0.01, 'mark_area': 0.005}

FEATURES = ('plate_alpha', 'lum_base', 'opaque_frac', 'mark_max', 'mark_area')
EDGE_GAP = 10           # px: the shipped pack's own minimum is 11, the clipped tiles measured 6
                        # (the shipped pack's own minimum is 12, so this flags the clipped ones only)
SOFT_RATIO = 1.6        # how much softer than the pack's own mark edge a tile may be
BOUNDARY = 2            # px: a mark closer than this to the plate's edge is touching it

# The frame. A tile cut from a source once carried the source's bright halo with it, so the icon
# showed a faint rounded-rectangle line round its mark that the artwork never drew (V4's andcode,
# fixed in V5). Measured against the tile's own plate it could not be told from the faint lines
# 14% of healthy tiles carry, because those are the plate's own; differenced against the pack's
# median plate they cancel out and only the tile's own edges are left. Calibrated on the shipped
# V5 pack, 48,111 tiles: 48,096 produce no such pair at all, ten tiles whose source draws a badge
# round the mark produce one at 22-47 px, and the andcode frame measures 52 px - and on V4's pack
# the same measurement put andcode first of 48,111, above every clean tile.
FRAME_MIN = 20          # px: the shortest straight edge that can be a frame's side
FRAME_STRONG = 60.0     # a residual this dark is the mark's own ink
FRAME_FAINT = 6.0       # below this the plate's own grain, not a line
FRAME_ISO = 3           # px: a faint pixel is a line only if no ink stands this close
FRAME_THICK = 8         # px: a line is thin; a stroke of artwork is not
FRAME_ASPECT = 3.0      # a run this much longer than it is thick is a straight edge
FRAME_ALIGN = 4         # px: how far out of register two facing edges may be
FRAME_GAP = 2           # px: an edge this close to the mark's box is the mark's own edge
FRAME_SEP = 24          # px: two edges this far apart face each other across the mark
PLATE_PERCENT = 80      # the per-pixel percentile the plate is read at: a mark only darkens, so
                        # the plate is the bright side of the pack's spread, and at the pixels where
                        # half the pack carries ink a median would follow the ink instead
PLATE_TILES = 4000      # how many of a pack's tiles the plate is read from
PLATE_SEED = 7          # fixed, so the same pack always gives the same plate
PLATE_FILE = 'deviation-plate.png'   # the plate recorded from the shipped pack


def _dilate(mask, k):
    """A k x k square dilation. Pillow does it in C, and Pillow is all we depend on."""
    return np.asarray(Image.fromarray(mask.astype(np.uint8)).filter(ImageFilter.MaxFilter(k))) > 0


def _erode(mask, k):
    return np.asarray(Image.fromarray(mask.astype(np.uint8)).filter(ImageFilter.MinFilter(k))) > 0


def _components(mask):
    """8-connected components of a small mask, as lists of (y, x)."""
    left = set(zip(*[a.tolist() for a in np.nonzero(mask)]))
    out = []
    while left:
        seed = left.pop()
        comp = [seed]
        stack = [seed]
        while stack:
            y, x = stack.pop()
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    q = (y + dy, x + dx)
                    if q in left:
                        left.discard(q)
                        stack.append(q)
                        comp.append(q)
        out.append(comp)
    return out


def frame_score(lum, alpha, plate):
    """The faint straight edge a tile carries round its own mark, in px: 0 when it carries none.

    Everything the pack draws on every tile - the plate, its grain, its rim - is in the median
    plate and cancels; what is left in the tile is its mark and whatever else it carries. An edge
    counts only when it stands alone in the plate (no ink within FRAME_ISO px, so a stroke of the
    artwork is never one), is thin and straight, lies outside the mark's own box, and has its twin
    facing it across the mark. That pair is what a frame is; a single faint line is not.
    """
    res = plate[0] - lum
    inside = (plate[1] > 0.30) & (alpha > 0.30)
    ink = (res >= FRAME_STRONG) & inside
    if ink.sum() < 20:
        return 0.0, None
    # the mark is the dense part of the ink: a thin line does not survive an opening, so the
    # frame's own corners cannot widen the mark's box and hide the frame outside it
    core = _erode(ink, 3)
    if core.sum() < 8:
        core = ink
    ys, xs = np.nonzero(core)
    iy0, iy1, ix0, ix1 = int(ys.min()), int(ys.max()), int(xs.min()), int(xs.max())
    near = _dilate(ink, 2 * FRAME_ISO + 1)
    faint = (res >= FRAME_FAINT) & (res <= FRAME_STRONG) & inside & ~near
    if faint.sum() < 100:
        return 0.0, None
    edges = []
    for comp in _components(faint):
        cy = [q[0] for q in comp]
        cx = [q[1] for q in comp]
        y0, y1, x0, x1 = min(cy), max(cy), min(cx), max(cx)
        w, h = x1 - x0 + 1, y1 - y0 + 1
        long_side, thick = max(w, h), min(w, h)
        if long_side < FRAME_MIN or thick > FRAME_THICK or long_side / float(thick) < FRAME_ASPECT:
            continue
        edges.append((w >= h, x0, y0, x1, y1, long_side))
    best, best_pair = 0.0, None
    for a in edges:
        for b in edges:
            if a is b or a[0] != b[0]:
                continue
            if a[0]:
                if not (a[4] < iy0 - FRAME_GAP and b[2] > iy1 + FRAME_GAP):
                    continue
                if abs(a[1] - b[1]) > FRAME_ALIGN or abs(a[3] - b[3]) > FRAME_ALIGN:
                    continue
                apart = b[2] - a[4]
            else:
                if not (a[3] < ix0 - FRAME_GAP and b[1] > ix1 + FRAME_GAP):
                    continue
                if abs(a[2] - b[2]) > FRAME_ALIGN or abs(a[4] - b[4]) > FRAME_ALIGN:
                    continue
                apart = b[1] - a[3]
            if apart < FRAME_SEP:
                continue
            score = min(a[5], b[5])
            if score > best:
                best, best_pair = float(score), (int(score), int(apart))
    return best, best_pair


def sample_names(names, limit=PLATE_TILES, seed=PLATE_SEED):
    """The tiles the median plate is read from: a fixed, even sample of the pack."""
    names = list(names)
    if len(names) <= limit:
        return names
    return [names[i] for i in sorted(random.Random(seed).sample(range(len(names)), limit))]


def median_plate(pairs):
    """The pack's own plate, as (luminance, alpha): the per-pixel spread of a sample of tiles.

    Taken across tiles rather than across one tile's neighbourhood, because a mark sits somewhere
    different in every tile, while the plate, its grain and its rim are in every tile and so are.
    A mark only ever darkens the plate, so the plate is read at the bright side of that spread
    (PLATE_PERCENT): at the pixels where half the pack carries ink, a median would follow the ink
    and the plate would come out dark in the middle of the tile. `pairs` is the sample, not the
    pack: callers pass what `sample_names` picked.
    """
    lums, als = [], []
    for _, data in pairs:
        try:
            im = Image.open(io.BytesIO(data)).convert('RGBA')
        except Exception:
            continue
        if im.size != (SIZE, SIZE):
            continue
        a = np.asarray(im, np.float32)
        lums.append(np.clip(0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2],
                            0, 255).astype(np.uint8))
        als.append(a[..., 3].astype(np.uint8))
    if len(lums) < MIN_TILES:
        return None
    return (np.percentile(np.stack(lums), PLATE_PERCENT, axis=0).astype(np.float32),
            np.median(np.stack(als), axis=0).astype(np.float32) / 255.0)


def load_plate(path=None):
    """The plate recorded from the shipped pack, for a set too small to have a plate of its own."""
    if path is None:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), PLATE_FILE)
    if not os.path.exists(path):
        return None
    im = Image.open(path).convert('RGBA')
    if im.size != (SIZE, SIZE):
        return None
    a = np.asarray(im, np.float32)
    return (0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2], a[..., 3] / 255.0)


def save_plate(plate, path):
    """Write a plate as RGBA: grey luminance, alpha the plate's own."""
    a = np.zeros(plate[0].shape + (4,), np.uint8)
    grey = np.clip(plate[0], 0, 255).astype(np.uint8)
    a[..., 0] = a[..., 1] = a[..., 2] = grey
    a[..., 3] = np.clip(plate[1] * 255.0, 0, 255).astype(np.uint8)
    Image.fromarray(a, 'RGBA').save(path)


def tile_stats(name, data, plate=None):
    """One tile's measurements. Returns None for an entry that is not a readable PNG.

    `plate` is the pack's own median plate, as `(luminance, alpha)`; give it and the tile is also
    measured against it, which is the only way to see an edge the tile carries on its own.
    """
    try:
        im = Image.open(io.BytesIO(data)).convert('RGBA')
    except Exception:
        return None
    w, h = im.size
    a = np.asarray(im, np.float32)
    al = a[..., 3] / 255.0
    lum = 0.2126 * a[..., 0] + 0.7152 * a[..., 1] + 0.0722 * a[..., 2]
    solid = al > 0.30
    if not solid.any():
        return None
    k = 6
    p = np.pad(solid, k, constant_values=False)
    inner = solid.copy()
    for dy in (0, k, 2 * k):
        for dx in (0, k, 2 * k):
            inner &= p[dy:dy + h, dx:dx + w]
    if not inner.any():
        inner = solid
    base = float(np.median(lum[inner]))
    mark = inner & (lum < base - 45)
    # how close the mark comes to the plate's edge
    ys, xs = np.where(mark)
    gap = 99
    if len(ys):
        py, px = np.where(solid)
        gap = int(min(xs.min() - px.min(), px.max() - xs.max(), ys.min() - py.min(), py.max() - ys.max()))
    # how soft the mark's edge is: the share of the plate between plate and ink
    dev = np.clip((base - lum) / 45.0, 0.0, 1.0)[inner]
    soft = float(((dev > 0.15) & (dev < 0.85)).mean())
    if len(ys):
        mark_max = max(xs.max() - xs.min() + 1, ys.max() - ys.min() + 1) / float(max(w, h))
        mark_area = float(mark.sum()) / float(max(1, int(inner.sum())))
    else:
        mark_max = mark_area = 0.0
    row = {
        'name': name, 'w': w, 'h': h,
        'plate_alpha': float(np.median(al[inner])),
        'lum_base': base,
        'opaque_frac': float(solid.mean()),
        'mark_max': float(mark_max),
        'mark_area': float(mark_area),
        'gap': gap,
        'soft': soft,
    }
    if plate is not None and (w, h) == (plate[0].shape[1], plate[0].shape[0]):
        score, pair = frame_score(lum, al, plate)
        row['frame'] = score
        row['frame_pair'] = pair
    return row


def measure_pairs(pairs, plate=None):
    rows = []
    for name, data in pairs:
        s = tile_stats(name, data, plate)
        if s is not None:
            rows.append(s)
    return rows


def measure_apk(path, plate=None):
    """Measure a pack against its own statistics and its own median plate."""
    with zipfile.ZipFile(path) as z:
        names = [n for n in z.namelist()
                 if n.startswith('res/drawable-nodpi') and n.endswith('.png')]
        if plate is None and len(names) >= MIN_TILES:
            plate = median_plate([(os.path.basename(n), z.read(n)) for n in sample_names(names)])
        return measure_pairs(((os.path.basename(n), z.read(n)) for n in names), plate)


def measure_dir(path, plate=None):
    """Measure a directory of tiles the same way: its own statistics, its own median plate."""
    names = [n for n in sorted(os.listdir(path)) if n.endswith('.png')]
    if plate is None and len(names) >= MIN_TILES:
        pairs = [(n, open(os.path.join(path, n), 'rb').read()) for n in sample_names(names)]
        plate = median_plate(pairs)
    pairs = []
    for name in names:
        with open(os.path.join(path, name), 'rb') as f:
            pairs.append((name, f.read()))
    return measure_pairs(pairs, plate)


def distribution(rows):
    """The pack's own centre and spread, per feature."""
    out = {}
    for f in FEATURES:
        v = np.array([r[f] for r in rows], np.float64)
        med = float(np.median(v))
        mad = float(np.median(np.abs(v - med)))
        out[f] = {'median': med, 'sigma': max(1.4826 * mad, FLOOR.get(f, 1e-6))}
    sizes = {}
    for r in rows:
        sizes[(r['w'], r['h'])] = sizes.get((r['w'], r['h']), 0) + 1
    out['size'] = max(sizes.items(), key=lambda kv: kv[1])[0]
    out['tiles'] = len(rows)
    return out


def load_reference(path=None):
    if path is None:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            'deviation-reference.json')
    if not os.path.exists(path):
        return None
    with open(path) as f:
        raw = json.load(f)
    raw['size'] = tuple(raw['size'])
    return raw


def load_exceptions(path=None):
    if path is None:
        path = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                            'deviation-exceptions.json')
    if not os.path.exists(path):
        return {}, []
    with open(path) as f:
        raw = json.load(f)
    problems = []
    if isinstance(raw, dict):
        raw = raw.get('exceptions', raw)
    good = {}
    for name, reason in raw.items():
        if not isinstance(reason, str) or not reason.strip():
            problems.append('exception for %s has no reason' % name)
        else:
            good[name] = reason
    return good, problems


def check(rows, exceptions=None, reference=None, sigma=SIGMA):
    """Measure a pack against its own statistics (or a recorded reference). Returns (ok, lines)."""
    if not rows:
        return False, ['no tiles measured']
    exceptions = exceptions or {}
    stats = reference or distribution(rows)
    statistical = reference is None and len(rows) >= MIN_TILES
    findings = []

    for r in rows:
        name = r['name']
        if name in exceptions:
            continue
        why = []
        if (r['w'], r['h']) != tuple(stats['size']):
            why.append('size %dx%d, the pack is %dx%d' % (r['w'], r['h'], *stats['size']))
        if r.get('gap', 99) < EDGE_GAP:
            why.append('the mark comes within %d px of the plate edge' % r['gap'])
        if r.get('frame', 0.0) >= FRAME_MIN:
            pair = r.get('frame_pair') or (r['frame'], 0)
            why.append('a faint straight edge %d px long faces another %d px across the plate: the '
                       'edge of a cut rectangle, not the mark' % pair)
        for f, tol in (('plate_alpha', ALPHA_TOL), ('lum_base', LUM_TOL), ('opaque_frac', OPAQUE_TOL)):
            d = stats[f]
            if abs(r[f] - d['median']) > tol:
                why.append('%s %.3f against the pack\'s %.3f' % (f, r[f], d['median']))
        if statistical:
            for f, lo, hi in (('mark_max', MARK_MIN, MARK_MAX), ('mark_area', AREA_MIN, AREA_MAX)):
                d = stats[f]['median']
                if r[f] < lo * d:
                    why.append('%s %.3f is %.0f%% of the pack\'s %.3f' % (f, r[f], 100.0 * r[f] / d, d))
                elif r[f] > hi * d:
                    why.append('%s %.3f is %.0f%% of the pack\'s %.3f' % (f, r[f], 100.0 * r[f] / d, d))
        if why:
            findings.append('%s: %s' % (name, '; '.join(why)))

    _, problems = load_exceptions() if exceptions else ({}, [])
    findings.extend(problems)
    # an exception may only name a tile the pack holds - but only a full pack is expected to hold
    # them all: a three-tile test pack is not a reason to fail the release exceptions
    if len(rows) >= MIN_TILES:
        names = set(r['name'] for r in rows)
        for name in exceptions:
            if name not in names:
                findings.append('exception for %s names a tile the pack does not contain' % name)

    note = '' if statistical else ', structural rules only'
    if not all('frame' in r for r in rows):
        note += ', no median plate so the frame rule is off'
    head = ('%d tiles, plate alpha %.3f, plate luminance %.1f, mark %.3f (median)%s'
            % (stats['tiles'], stats['plate_alpha']['median'], stats['lum_base']['median'],
               stats['mark_max']['median'], note))
    if findings:
        return False, [head] + findings
    return True, [head]
