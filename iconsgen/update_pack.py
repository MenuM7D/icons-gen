"""Add icons to an existing pack and rebuild it incrementally.

The original APK's zip is copied entry by entry, keeping order, compression
method, flags, timestamps and extra fields. Only what you name changes:
new icon files appended at the end, and lines inserted into assets/appfilter.xml
before its closing </resources>. Everything else stays byte-identical, which is
what makes the result install where a full repack would not.
"""
import os
import shutil
import zipfile


def _insert_appfilter(data, lines):
    tail = b'</resources>'
    idx = data.rfind(tail)
    if idx < 0:
        raise ValueError('appfilter has no </resources>')
    crlf = b'\r\n' in data
    sep = b'\r\n' if crlf else b'\n'
    insert = sep.join(l.encode('utf-8') for l in lines) + sep
    return data[:idx] + insert + data[idx:]


def add_icons(apk_in, apk_out, icons, components=(), template_entry=None):
    """icons: [(entry_name, source_path)]; components: [(package, activity, drawable)]."""
    src = zipfile.ZipFile(apk_in)
    infos = src.infolist()

    if template_entry is None:
        cands = [i for i in infos if i.filename.startswith('res/drawable') and i.filename.endswith('.png')]
        if not cands:
            raise ValueError('no existing icon to copy zip metadata from')
        template_entry = cands[0]
    tmpl = template_entry if hasattr(template_entry, 'date_time') else \
        next(i for i in infos if i.filename == template_entry)

    existing = {i.filename for i in infos}
    new_names = [n for n, _ in icons]
    clash = [n for n in new_names if n in existing]
    if clash:
        raise ValueError('these entries already exist: %s' % clash[:5])

    replaced = {}
    if components:
        lines = ['<item component="ComponentInfo{%s/%s}" drawable="%s" />' % c for c in components]
        if 'assets/appfilter.xml' not in existing:
            raise ValueError('this APK has no assets/appfilter.xml to patch')
        replaced['assets/appfilter.xml'] = _insert_appfilter(src.read('assets/appfilter.xml'), lines)

    n_copied = 0
    with zipfile.ZipFile(apk_out, 'w', allowZip64=False) as out:
        for zi in infos:
            if zi.filename in ('META-INF/MANIFEST.MF', 'META-INF/CERT.SF', 'META-INF/CERT.RSA'):
                continue  # the signer writes its own
            data = replaced.get(zi.filename, src.read(zi.filename))
            out.writestr(zi, data, compress_type=zi.compress_type)
            n_copied += 1
        for name, path in icons:
            zi = zipfile.ZipInfo(name, date_time=tmpl.date_time)
            zi.compress_type = tmpl.compress_type
            zi.flag_bits = tmpl.flag_bits | 0x800
            zi.create_system = tmpl.create_system
            zi.create_version = tmpl.create_version
            zi.extract_version = tmpl.extract_version
            zi.external_attr = tmpl.external_attr
            zi.internal_attr = tmpl.internal_attr
            out.writestr(zi, open(path, 'rb').read(), compress_type=tmpl.compress_type)
    return dict(out=apk_out, copied=n_copied, added=len(icons),
                appfilter_patched=bool(components), size=os.path.getsize(apk_out))


def sign_and_align(unsigned, out_apk, keystore, ks_pass, key_alias='iconsgen', key_pass=None,
                   min_sdk=21, sdk=None):
    """zipalign first, then apksigner with all three schemes forced."""
    from .pack import find_tool, _run
    zipalign = find_tool('zipalign', sdk)
    apksigner = find_tool('apksigner', sdk)
    aligned = unsigned + '.aligned'
    _run([zipalign, '-p', '-f', '4', unsigned, aligned])
    shutil.copyfile(aligned, out_apk)
    _run([apksigner, 'sign', '--ks', keystore, '--ks-key-alias', key_alias,
          '--ks-pass', 'pass:%s' % ks_pass, '--key-pass', 'pass:%s' % (key_pass or ks_pass),
          '--v1-signing-enabled', 'true', '--v2-signing-enabled', 'true',
          '--v3-signing-enabled', 'true', '--v4-signing-enabled', 'false',
          '--min-sdk-version', str(min_sdk), out_apk])
    return out_apk
