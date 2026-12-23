"""Rebuild checks: everything that went wrong rebuilding an existing pack.

`verify_rebuild(original, rebuilt)` compares a rebuilt APK against the APK it
came from and refuses the ones that would not install or would break silently.
Each check exists because it caught a real failure.
"""
import collections
import zipfile


def structure(original, rebuilt):
    """Zip-level comparison. Returns [(name, ok, message)]."""
    out = []
    o = zipfile.ZipFile(original)
    n = zipfile.ZipFile(rebuilt)
    oi = {i.filename: i for i in o.infolist()}
    ni = {i.filename: i for i in n.infolist()}

    added = [k for k in ni if k not in oi]
    removed = [k for k in oi if k not in ni]
    out.append(('entries', True, '%d -> %d, added %d, removed %d'
                % (len(oi), len(ni), len(added), len(removed))))

    on = [i.filename for i in o.infolist() if not i.filename.startswith('META-INF/')]
    nn = [i.filename for i in n.infolist() if not i.filename.startswith('META-INF/')]
    out.append(('order', on == nn[:len(on)], 'entry order preserved'))

    method = sum(1 for k in oi if k in ni and oi[k].compress_type != ni[k].compress_type)
    flags = sum(1 for k in oi if k in ni and oi[k].flag_bits != ni[k].flag_bits)
    extra = sum(1 for k in oi if k in ni and oi[k].extra != ni[k].extra)
    out.append(('metadata', method == 0 and flags == 0 and extra == 0,
                'compression %d, flag %d, extra %d differences' % (method, flags, extra)))

    zip64 = any(i.extract_version > 20 for i in n.infolist())
    desc = any(i.flag_bits & 0x08 for i in n.infolist())
    out.append(('zip-flags', not zip64 and not desc,
                'zip64 %s, data descriptors %s' % (zip64, desc)))

    dupes = [k for k, v in collections.Counter(i.filename for i in n.infolist()).items() if v > 1]
    out.append(('duplicates', not dupes, '%d duplicate names' % len(dupes)))

    stored = ni['resources.arsc'].compress_type == 0 if 'resources.arsc' in ni else False
    out.append(('arsc-stored', stored, 'resources.arsc stored uncompressed'))
    return out


def unchanged(original, rebuilt, paths=('AndroidManifest.xml', 'classes.dex', 'classes2.dex')):
    o = zipfile.ZipFile(original)
    n = zipfile.ZipFile(rebuilt)
    out = []
    for p in paths:
        try:
            same = o.read(p) == n.read(p)
        except KeyError:
            continue
        out.append(('same:' + p, same, 'byte-identical'))
    return out


def verify_rebuild(original, rebuilt, appfilter_path='assets/appfilter.xml'):
    """All checks, plus: every drawable an appfilter names must exist in the APK."""
    checks = structure(original, rebuilt) + unchanged(original, rebuilt)
    import re
    with zipfile.ZipFile(rebuilt) as z:
        names = set(x.rsplit('/', 1)[1][:-4] for x in z.namelist()
                    if x.startswith('res/drawable-nodpi-v4/') and x.endswith('.png'))
        try:
            af = z.read(appfilter_path).decode('utf-8', 'replace')
            refs = set(re.findall(r'drawable="([^"]+)"', af))
            missing = sorted(refs - names)
            checks.append(('appfilter', not missing,
                           '%d refs, %d missing from the APK' % (len(refs), len(missing))))
        except KeyError:
            checks.append(('appfilter', True, 'no appfilter in this APK'))
    return checks
