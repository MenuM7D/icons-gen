"""Build an icon set and a complete icon-pack APK with aapt2 + apksigner.

Everything here is deterministic: same inputs, same bytes out (modulo zip
timestamps, which we pin).
"""
import os
import shutil
import subprocess
import tempfile
from xml.sax.saxutils import escape

from . import styles, glyphs


# ----------------------------------------------------------------- helpers
def _run(cmd, **kw):
    p = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if p.returncode != 0:
        raise RuntimeError('command failed: %s\n%s\n%s' % (' '.join(cmd), p.stdout, p.stderr))
    return p


def find_tool(name, sdk=None):
    """Locate an Android build tool: PATH, then $ANDROID_HOME/build-tools/*."""
    hit = shutil.which(name)
    if hit:
        return hit
    roots = [os.environ.get('ANDROID_HOME'), os.environ.get('ANDROID_SDK_ROOT'), sdk]
    for root in [r for r in roots if r]:
        bt = os.path.join(root, 'build-tools')
        if os.path.isdir(bt):
            for ver in sorted(os.listdir(bt), reverse=True):
                cand = os.path.join(bt, ver, name)
                if os.path.exists(cand):
                    return cand
    raise FileNotFoundError('could not find %s; set ANDROID_HOME' % name)


def find_android_jar(sdk=None):
    roots = [os.environ.get('ANDROID_HOME'), os.environ.get('ANDROID_SDK_ROOT'), sdk]
    best = None
    for root in [r for r in roots if r]:
        plat = os.path.join(root, 'platforms')
        if not os.path.isdir(plat):
            continue
        for ver in sorted(os.listdir(plat), reverse=True):
            jar = os.path.join(plat, ver, 'android.jar')
            if os.path.exists(jar):
                best = best or jar
    if not best:
        raise FileNotFoundError('android.jar not found; set ANDROID_HOME to an SDK with a platform')
    return best


# ----------------------------------------------------------------- the set
def build_set(out_dir, names=None, style='engraved', size=144):
    """Render the glyphs to PNGs. Returns [(drawable_name, path)]."""
    names = names or list(glyphs.GLYPHS)
    os.makedirs(out_dir, exist_ok=True)
    written = []
    for name in names:
        im = styles.render(name, style, size)
        path = os.path.join(out_dir, '%s.png' % name)
        im.save(path, compress_level=6)
        written.append((name, path))
    return written


# ----------------------------------------------------------------- the pack
MANIFEST = """<?xml version="1.0" encoding="utf-8"?>
<manifest xmlns:android="http://schemas.android.com/apk/res/android"
    package="{package}"
    android:versionCode="{version_code}"
    android:versionName="{version_name}">
    <uses-sdk android:minSdkVersion="{min_sdk}" android:targetSdkVersion="{target_sdk}" />
    <application android:label="{label}" android:hasCode="false" />
</manifest>
"""

DRAWABLE_XML = """<?xml version="1.0" encoding="utf-8"?>
<resources>
  <category title="{title}">
{items}
  </category>
</resources>
"""

APPFILTER_ITEM = '    <item component="ComponentInfo{%s/%s}" drawable="%s" />'


def build_pack(out_apk, names=None, style='engraved', size=144, package='dev.iconsgen.pack',
               label='icons-gen', version_code=1, version_name='1.0', min_sdk=21, target_sdk=33,
               components=None, keystore=None, ks_pass=None, key_alias=None, key_pass=None,
               sdk=None, workdir=None, title='icons-gen'):
    """Build a signed icon-pack APK. Returns a dict of facts about the result."""
    names = names or list(glyphs.GLYPHS)
    components = components or {}
    tmp = workdir or tempfile.mkdtemp(prefix='iconsgen-')
    os.makedirs(tmp, exist_ok=True)
    res = os.path.join(tmp, 'res')
    assets = os.path.join(tmp, 'assets')
    os.makedirs(os.path.join(res, 'drawable-nodpi-v4'), exist_ok=True)
    os.makedirs(os.path.join(res, 'xml'), exist_ok=True)
    os.makedirs(assets, exist_ok=True)

    icons = build_set(os.path.join(res, 'drawable-nodpi-v4'), names, style, size)

    # res/xml/drawable.xml: the curated list launchers use for search
    items = '\n'.join('    <item drawable="%s" />' % n for n in names)
    with open(os.path.join(res, 'xml', 'drawable.xml'), 'w') as f:
        f.write(DRAWABLE_XML.format(title=escape(title), items=items))

    # assets/appfilter.xml: package/activity -> drawable
    lines = ['<?xml version="1.0" encoding="utf-8"?>', '<resources>']
    for name in names:
        for pkg, act in components.get(name, []):
            lines.append(APPFILTER_ITEM % (pkg, act, name))
    lines.append('</resources>')
    with open(os.path.join(assets, 'appfilter.xml'), 'w') as f:
        f.write('\n'.join(lines) + '\n')

    manifest = os.path.join(tmp, 'AndroidManifest.xml')
    with open(manifest, 'w') as f:
        f.write(MANIFEST.format(package=package, label=escape(label), version_code=version_code,
                                version_name=version_name, min_sdk=min_sdk, target_sdk=target_sdk))

    aapt2 = find_tool('aapt2', sdk)
    zipalign = find_tool('zipalign', sdk)
    apksigner = find_tool('apksigner', sdk)
    android_jar = find_android_jar(sdk)

    compiled = os.path.join(tmp, 'compiled.zip')
    _run([aapt2, 'compile', '--dir', res, '-o', compiled])
    unsigned = os.path.join(tmp, 'unsigned.apk')
    _run([aapt2, 'link', '-o', unsigned, '-I', android_jar, '--manifest', manifest,
          '-A', assets, '--min-sdk-version', str(min_sdk),
          '--target-sdk-version', str(target_sdk), '--auto-add-overlay', compiled])

    aligned = os.path.join(tmp, 'aligned.apk')
    _run([zipalign, '-p', '-f', '4', unsigned, aligned])

    if keystore:
        shutil.copyfile(aligned, out_apk)
        _run([apksigner, 'sign', '--ks', keystore, '--ks-key-alias', key_alias or 'iconsgen',
              '--ks-pass', 'pass:%s' % ks_pass, '--key-pass', 'pass:%s' % (key_pass or ks_pass),
              '--v1-signing-enabled', 'true', '--v2-signing-enabled', 'true',
              '--v3-signing-enabled', 'true', '--v4-signing-enabled', 'false',
              '--min-sdk-version', str(min_sdk), out_apk])
    else:
        shutil.copyfile(aligned, out_apk)

    return dict(apk=out_apk, icons=len(icons), names=[n for n, _ in icons],
                package=package, size=os.path.getsize(out_apk), workdir=tmp)
