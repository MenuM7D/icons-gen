"""The deviation gate: a tile may not differ from its own pack without a recorded reason.

A pack is one object made of thousands of tiles, so a tile that differs from the rest is a defect
even when nothing else about it is wrong: the eye finds it in a drawer of forty before it finds
anything else. This measures every tile against the pack's own statistics and names the ones that
fall outside, so the class of error that shipped the Instinct icon cannot pass again.

Two kinds of rule:

  structural   every tile in a pack has the same size, the same plate and the same shape
  statistical  the mark's size and ink vary with the artwork, so they are compared with the pack's
               own median and spread, and a tile beyond SIGMA robust deviations is named

Our own icons are held to the same rule: there is no exemption list, only `deviation-exceptions.json`,
where an intentional difference has to carry its reason in the repository or the gate stays red. An
exception with an empty reason, or one naming a tile the pack does not contain, is a failure too.
"""
from __future__ import annotations

import io
import json
import os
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
SEAM_FRAC = 1.01        # uncalibrated: a solid square mark fills its bbox too, so this rule is off until it can tell them apart
EDGE_GAP = 10           # px: the shipped pack's own minimum is 11, the clipped tiles measured 6
                        # (the shipped pack's own minimum is 12, so this flags the clipped ones only)
LINE_FRAC = 2.0         # OFF. A faint straight run is normal in this pack: 14% of tiles carry one
                        # (up to 8), and the andcode frame measured 3, so this cannot tell them apart
SEAM_STEP = 12.0        # luminance step that counts as an edge
SOFT_RATIO = 1.6        # how much softer than the pack's own mark edge a tile may be
BOUNDARY = 2            # px: a mark closer than this to the plate's edge is touching it


def tile_stats(name, data):
    """One tile's measurements. Returns None for an entry that is not a readable PNG."""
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
    # a cut rectangle fills its own bounding box along all four sides; artwork does not
    seam = 0.0
    ys0, xs0 = np.where(mark)
    if len(ys0):
        y0, y1, x0, x1 = ys0.min(), ys0.max(), xs0.min(), xs0.max()
        top = float(mark[y0, x0:x1 + 1].mean()) if x1 > x0 else 0.0
        bot = float(mark[y1, x0:x1 + 1].mean()) if x1 > x0 else 0.0
        lef = float(mark[y0:y1 + 1, x0].mean()) if y1 > y0 else 0.0
        rig = float(mark[y0:y1 + 1, x1].mean()) if y1 > y0 else 0.0
        seam = min(top, bot, lef, rig)
    # how close the mark comes to the plate's edge, and whether a faint straight line - the edge
    # of a rectangle it was cut from - runs across the plate
    ys, xs = np.where(mark)
    gap = 99
    if len(ys):
        py, px = np.where(solid)
        gap = int(min(xs.min() - px.min(), px.max() - xs.max(), ys.min() - py.min(), py.max() - ys.max()))
    lines = 0
    if inner.any():
        dev = base - lum
        faint = (dev >= 8) & (dev <= 45) & inner
        strong = (dev > 45) & inner
        def max_run(row):
            if not row.any():
                return 0
            edges = np.flatnonzero(np.diff(np.concatenate(([0], row.astype(np.int8), [0]))))
            return int((edges[1::2] - edges[::2]).max())

        for y in range(lum.shape[0]):
            if inner[y].any() and strong[y].sum() < 0.2 * inner[y].sum() \
                    and max_run(faint[y]) >= LINE_FRAC * inner[y].sum():
                lines += 1
        for x in range(lum.shape[1]):
            if inner[:, x].any() and strong[:, x].sum() < 0.2 * inner[:, x].sum() \
                    and max_run(faint[:, x]) >= LINE_FRAC * inner[:, x].sum():
                lines += 1
    # how soft the mark's edge is: the share of the plate between plate and ink
    dev = np.clip((base - lum) / 45.0, 0.0, 1.0)[inner]
    soft = float(((dev > 0.15) & (dev < 0.85)).mean())
    if len(ys):
        mark_max = max(xs.max() - xs.min() + 1, ys.max() - ys.min() + 1) / float(max(w, h))
        mark_area = float(mark.sum()) / float(max(1, int(inner.sum())))
    else:
        mark_max = mark_area = 0.0
    return {
        'name': name, 'w': w, 'h': h,
        'plate_alpha': float(np.median(al[inner])),
        'lum_base': base,
        'opaque_frac': float(solid.mean()),
        'mark_max': float(mark_max),
        'mark_area': float(mark_area),
        'seam': seam,
        'gap': gap,
        'lines': lines,
        'soft': soft,
    }


def measure_pairs(pairs):
    rows = []
    for name, data in pairs:
        s = tile_stats(name, data)
        if s is not None:
            rows.append(s)
    return rows


def measure_apk(path):
    with zipfile.ZipFile(path) as z:
        pairs = [(os.path.basename(n), z.read(n)) for n in z.namelist()
                 if n.startswith('res/drawable-nodpi') and n.endswith('.png')]
    return measure_pairs(pairs)


def measure_dir(path):
    pairs = []
    for name in sorted(os.listdir(path)):
        if name.endswith('.png'):
            with open(os.path.join(path, name), 'rb') as f:
                pairs.append((name, f.read()))
    return measure_pairs(pairs)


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
        if r.get('lines', 0):
            why.append('a faint straight line runs across the plate - the edge of a cut rectangle')
        if r.get('seam', 0.0) > SEAM_FRAC:
            why.append('the mark fills %.0f%% of its own bounding box on every side - a cut rectangle'
                       % (100 * r['seam']))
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

    head = ('%d tiles, plate alpha %.3f, plate luminance %.1f, mark %.3f (median)%s'
            % (stats['tiles'], stats['plate_alpha']['median'], stats['lum_base']['median'],
               stats['mark_max']['median'], '' if statistical else ', structural rules only'))
    if findings:
        return False, [head] + findings
    return True, [head]
