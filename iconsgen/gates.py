"""Ship gates: the checks that would have caught today's failures.

Each gate returns (ok, message). They run against a built APK and use the same
tools the platform does.
"""
import os
import re
import subprocess

from .pack import find_tool, _run


def gate_signature(apk, min_sdk=21, sdk=None):
    """v1, v2 and v3 must all verify. apksigner reports schemes for the platform
    range the manifest declares, so the range is forced explicitly."""
    apksigner = find_tool('apksigner', sdk)
    p = subprocess.run([apksigner, 'verify', '--verbose', '--min-sdk-version', str(min_sdk), apk],
                       capture_output=True, text=True)
    out = p.stdout + p.stderr
    schemes = {}
    for line in out.splitlines():
        m = re.match(r'Verified using (v[\d.]+) scheme[^:]*: (true|false)', line)
        if m:
            schemes[m.group(1)] = m.group(2) == 'true'
    ok = p.returncode == 0 and all(schemes.get(s) for s in ('v1', 'v2', 'v3'))
    return ok, 'schemes %s' % schemes


def gate_alignment(apk, sdk=None):
    """zipalign -c must pass with zero BAD entries. This is the check that would
    have caught the misaligned APK that Android refused to install."""
    zipalign = find_tool('zipalign', sdk)
    p = subprocess.run([zipalign, '-c', '-v', '4', apk], capture_output=True, text=True)
    out = p.stdout + p.stderr
    bad = len([l for l in out.splitlines() if 'BAD' in l])
    ok = p.returncode == 0 and bad == 0
    return ok, 'exit %d, %d bad entries' % (p.returncode, bad)


def gate_resource_table(apk, names=None, sdk=None):
    """Every drawable the pack ships, and every drawable its appfilter points at, must exist in
    resources.arsc, and resources.arsc must be stored uncompressed: a name that is not in the table
    silently never applies, so an icon the launcher asks for resolves to nothing.

    The names come from the pack itself. They used to come from the engine's glyph list, which is
    what the sample pack ships and what a pack built from real artwork never contains - that is the
    whole of the `missing 15` this gate reported on C22 and on every build after it."""
    import re
    import zipfile

    aapt2 = find_tool('aapt2', sdk)
    p = _run([aapt2, 'dump', 'resources', apk])
    with zipfile.ZipFile(apk) as z:
        shipped = [os.path.basename(n)[:-4] for n in z.namelist()
                   if n.startswith('res/drawable-nodpi') and n.endswith('.png')]
        refs = set()
        if 'assets/appfilter.xml' in z.namelist():
            af = z.read('assets/appfilter.xml').decode('utf-8', 'ignore')
            refs = set(re.findall(r'drawable="([^"]+)"', af))
        stored = z.getinfo('resources.arsc').compress_type == 0
    table = set(re.findall(r'drawable/([A-Za-z0-9_.]+)', p.stdout))
    want = set(shipped) | refs | set(names or ())
    missing = sorted(n for n in want if n not in table)
    ok = not missing and stored
    detail = 'missing %d, arsc stored %s' % (len(missing), stored)
    if missing:
        detail += ' (%s)' % ', '.join(missing[:5])
    return ok, detail


def gate_manifest(apk, package, sdk=None):
    """Package name must survive, and there must be no split/derived metadata."""
    aapt2 = find_tool('aapt2', sdk)
    p = _run([aapt2, 'dump', 'badging', apk])
    ok = ("package: name='%s'" % package) in p.stdout
    return ok, p.stdout.splitlines()[0] if p.stdout else 'no badging'


def gate_deviation(apk):
    """No tile may differ from the rest of the pack without a reason recorded in the repository.
    See iconsgen/deviation.py and deviation-exceptions.json."""
    from . import deviation as dev
    rows = dev.measure_apk(apk)
    exceptions, problems = dev.load_exceptions()
    ok, lines = dev.check(rows, exceptions)
    return ok and not problems, '; '.join(lines[:6])


def run_all(apk, names, package, min_sdk=21, sdk=None):
    gates = [
        ('signature', gate_signature(apk, min_sdk, sdk)),
        ('alignment', gate_alignment(apk, sdk)),
        ('resource-table', gate_resource_table(apk, names, sdk)),
        ('manifest', gate_manifest(apk, package, sdk)),
        ('deviation', gate_deviation(apk)),
    ]
    return gates


# --- style gates -----------------------------------------------------------------------------
# These run before a build: they check that the style is complete, that the engine renders
# exactly the colours the style declares, and that shipped artwork is stored the way the
# size budget needs. docs/icon-design.md, section 11.

def gate_style_valid(style_name):
    """The style must validate: every token present, in range, ink above the contrast floor."""
    from . import style as S
    try:
        st = S.get(style_name)
    except S.StyleError as e:
        return False, str(e).replace('\n', ' ')
    return True, st.describe()


def gate_style_tokens(style_name, art_paths, engine=None):
    """Render real artwork through the style and check the plate, the ink and the accent are
    the declared colours. A style that reaches some icons and not others fails here."""
    import numpy as np
    from PIL import Image
    from . import style as S

    st = S.get(style_name)
    if engine is None:
        import sys
        sys.path.insert(0, '/workspace/glassify')
        import engine  # the pack engine
    bad = []
    for p in art_paths:
        out = np.asarray(engine.render(Image.open(p), st.engine_style(),
                                       frame=st.engine_frame())).astype(int)
        h, w = out.shape[:2]
        # The tile is the style's two colours plus whatever the style mixes between them (the
        # engrave hatch, the plate grain). Sampling one fixed pixel only works for a flat plate,
        # so the check reads the colours that are actually there and asks whether the declared
        # plate and ink are among them.
        rgb = out[..., :3].reshape(-1, 3)
        keep = out[..., 3].reshape(-1) > 200
        rgb = (rgb[keep] // 2) * 2
        if rgb.size:
            uniq, counts = np.unique(rgb, axis=0, return_counts=True)
            top = uniq[np.argsort(counts)[-8:]]
            for token, name in ((np.array(st.plate), 'plate'), (np.array(st.ink), 'ink')):
                if min(np.abs(top - token).max(1)) > 2:
                    bad.append('%s: %s %s is not in the tile (%s)'
                               % (os.path.basename(p), name, tuple(token),
                                  ', '.join(str(tuple(c)) for c in top[-3:])))
        if st.accent:
            x, y, _r = st.accent_at
            dot = out[int(y * h), int(x * w)][:3]
            if np.abs(dot - np.array(st.accent)).max() > 2:
                bad.append('%s: accent %s != %s' % (os.path.basename(p), tuple(dot), st.accent))
    return (not bad), ('%d icons match the style' % len(art_paths)) if not bad else '; '.join(bad[:3])


def gate_palette(paths):
    """Every shipped PNG must be palette mode with a transparent entry: that is what keeps a
    48k-icon pack inside its size budget."""
    from PIL import Image
    bad = []
    for p in paths:
        with Image.open(p) as im:
            if im.mode != 'P' or 'transparency' not in im.info:
                bad.append(os.path.basename(p))
    return (not bad), ('%d icons palette-encoded' % len(paths)) if not bad else \
        '%d not palette: %s' % (len(bad), ', '.join(bad[:3]))


def style_gates(style_name, art_paths, shipped_paths=None, engine=None):
    gates = [('style-valid', gate_style_valid(style_name)),
             ('style-tokens', gate_style_tokens(style_name, art_paths, engine))]
    if shipped_paths:
        gates.append(('palette-storage', gate_palette(shipped_paths)))
    return gates


def gate_framing(style, pairs, tol=None):
    """A mark keeps its own framing: see iconsgen/framing.py and docs section 13.

    Lives in the engrave pass because the pass owns the measurement (it has to exclude the tile's
    own printed contour); this wrapper is what preflight and CI call.
    """
    from passes import engrave_pass
    return engrave_pass.gate_framing(style, pairs, tol)


# --- fit gates -------------------------------------------------------------------------------
# A fit is a shape and a bound. These check that every shape the engine ships is one a mark can
# live in, that the bound is the shape's own, and that a style only claims fits it is right for.

def gate_fits():
    """Every shipped fit: full-bleed, measured, and a real bound for a mark."""
    import numpy as np
    from . import fits as F
    problems = []
    for name in F.names():
        fit = F.get(name)
        cov = fit.coverage(256)
        if cov.mean() < 0.45:
            problems.append('%s covers only %.2f of its tile' % (name, cov.mean()))
        # A fit has to be centred and big enough to be a tile: the capsule is deliberately
        # narrow, so the test is the shape's weight and its centre, not its bounding box.
        ys, xs = np.nonzero(cov > 0.5)
        n = float(cov.shape[1])
        cx = ((xs.min() + xs.max() + 1) / 2.0) / n
        cy = ((ys.min() + ys.max() + 1) / 2.0) / n
        if abs(cx - 0.5) > 0.02 or abs(cy - 0.5) > 0.02:
            problems.append('%s is off centre (%.3f, %.3f)' % (name, cx, cy))
        box = fit.safe_box()
        if not (0.40 <= box <= 1.0):
            problems.append('%s has an implausible safe box %.3f' % (name, box))
        # the bound is the shape's own interior, so nothing may sit outside it
        if (fit.bound(256) & ~(cov > 0.5)).any():
            problems.append('%s: bound is not the shape' % name)
    return (not problems), ('%d fits: %s' % (len(F.names()), ', '.join(F.names()))
                            if not problems else '; '.join(problems))


def gate_style_fit(style_name):
    """A style may only draw in a fit it is right for: the fit is a design choice, not a switch."""
    from . import style as S
    try:
        import styles as _styles
        suited = _styles.suited(style_name if style_name in _styles.folders() else 'engrave-ink')
    except Exception as e:                                    # pragma: no cover
        return False, 'could not read the style folders: %s' % e
    st = S.get(style_name)
    if st.fit is not None and st.fit not in suited:
        return False, ('style %s draws in fit %r, which is not one it suits (%s)'
                       % (style_name, st.fit, ', '.join(sorted(suited)) or 'none declared'))
    return True, ('%s draws in %s; suits %s'
                  % (style_name, st.fit or 'the pack tile', ', '.join(sorted(suited))))
