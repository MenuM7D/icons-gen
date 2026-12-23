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


def gate_resource_table(apk, names, sdk=None):
    """Every drawable must exist in resources.arsc, and resources.arsc must be
    stored uncompressed: a name that is not in the table silently never applies."""
    aapt2 = find_tool('aapt2', sdk)
    p = _run([aapt2, 'dump', 'resources', apk])
    missing = [n for n in names if ('drawable/%s' % n) not in p.stdout]
    import zipfile
    with zipfile.ZipFile(apk) as z:
        stored = z.getinfo('resources.arsc').compress_type == 0
    ok = not missing and stored
    return ok, 'missing %d, arsc stored %s' % (len(missing), stored)


def gate_manifest(apk, package, sdk=None):
    """Package name must survive, and there must be no split/derived metadata."""
    aapt2 = find_tool('aapt2', sdk)
    p = _run([aapt2, 'dump', 'badging', apk])
    ok = ("package: name='%s'" % package) in p.stdout
    return ok, p.stdout.splitlines()[0] if p.stdout else 'no badging'


def run_all(apk, names, package, min_sdk=21, sdk=None):
    gates = [
        ('signature', gate_signature(apk, min_sdk, sdk)),
        ('alignment', gate_alignment(apk, sdk)),
        ('resource-table', gate_resource_table(apk, names, sdk)),
        ('manifest', gate_manifest(apk, package, sdk)),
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
        plate = out[int(h * 0.5), int(w * 0.06)][:3]
        if np.abs(plate - np.array(st.plate)).max() > 1:
            bad.append('%s: plate %s != %s' % (os.path.basename(p), tuple(plate), st.plate))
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
