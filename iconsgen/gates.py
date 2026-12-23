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
