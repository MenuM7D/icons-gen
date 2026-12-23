#!/usr/bin/env python3
"""icons-gen command line.

  iconsgen list
  iconsgen render phone --style engraved --size 144 -o phone.png
  iconsgen set out/ --style engraved --size 144
  iconsgen sample -o sample.png
  iconsgen pack out.apk --keystore ks.jks --ks-pass secret
  iconsgen gate out.apk --package dev.iconsgen.pack
"""
import argparse
import json
import os
import shutil
import sys

from . import glyphs, styles, pack, gates, engrave, rebuild, batch, update_pack


def main(argv=None):
    ap = argparse.ArgumentParser(prog='iconsgen')
    sub = ap.add_subparsers(dest='cmd', required=True)

    sub.add_parser('list', help='list glyphs and styles')

    r = sub.add_parser('render', help='render one glyph')
    r.add_argument('name')
    r.add_argument('--style', default='engraved')
    r.add_argument('--size', type=int, default=144)
    r.add_argument('-o', '--out', required=True)

    s = sub.add_parser('set', help='render a whole set')
    s.add_argument('out')
    s.add_argument('--style', default='engraved')
    s.add_argument('--size', type=int, default=144)
    s.add_argument('--only', nargs='*')

    sm = sub.add_parser('sample', help='build the wallpaper sample sheet')
    sm.add_argument('-o', '--out', default='sample.png')
    sm.add_argument('--style', default='engraved')
    sm.add_argument('--wallpaper')

    p = sub.add_parser('pack', help='build a signed icon-pack APK')
    p.add_argument('out')
    p.add_argument('--style', default='engraved')
    p.add_argument('--size', type=int, default=144)
    p.add_argument('--package', default='dev.iconsgen.pack')
    p.add_argument('--label', default='icons-gen')
    p.add_argument('--version-code', type=int, default=1)
    p.add_argument('--version-name', default='1.0')
    p.add_argument('--min-sdk', type=int, default=21)
    p.add_argument('--target-sdk', type=int, default=33)
    p.add_argument('--components', help='JSON: {"glyph": [["pkg","activity"], ...]}')
    p.add_argument('--keystore')
    p.add_argument('--ks-pass')
    p.add_argument('--key-alias')
    p.add_argument('--key-pass')
    p.add_argument('--sdk')

    e = sub.add_parser('engrave', help='re-engrave existing artwork through the plate')
    e.add_argument('sources', nargs='+')
    e.add_argument('--out', required=True)
    e.add_argument('--style', default='engraved')

    vr = sub.add_parser('verify-rebuild', help='compare a rebuilt APK against its original')
    vr.add_argument('original')
    vr.add_argument('rebuilt')

    b = sub.add_parser('batch', help='engrave a whole directory of icons')
    b.add_argument('src')
    b.add_argument('out')
    b.add_argument('--style', default='engraved')
    b.add_argument('--workers', type=int)
    b.add_argument('--limit', type=int)
    b.add_argument('--no-resume', action='store_true')

    up = sub.add_parser('update-pack', help='add icons to an existing pack and rebuild it')
    up.add_argument('original')
    up.add_argument('out')
    up.add_argument('--icon', action='append', default=[],
                    help='drawable_name=path (repeatable); entry goes to res/drawable-nodpi-v4')
    up.add_argument('--component', action='append', default=[],
                    help='package/activity=drawable (repeatable)')
    up.add_argument('--keystore')
    up.add_argument('--ks-pass')
    up.add_argument('--key-alias')
    up.add_argument('--min-sdk', type=int, default=21)
    up.add_argument('--sdk')

    sub.add_parser('styles', help='list every style folder, its fit and the fits it suits')

    stp = sub.add_parser('style', help='inspect, check or preview a style')
    stp.add_argument('action', choices=['list', 'check', 'preview'])
    stp.add_argument('name', nargs='?')
    stp.add_argument('-o', '--out', default='preview.png')
    stp.add_argument('--src', help='directory of source artwork to render the preview from')
    stp.add_argument('--count', type=int, default=8)
    stp.add_argument('--background', help='image to composite the preview over')

    g = sub.add_parser('gate', help='run the ship gates on a built APK')
    g.add_argument('apk')
    g.add_argument('--package', default='dev.iconsgen.pack')
    g.add_argument('--min-sdk', type=int, default=21)
    g.add_argument('--sdk')

    a = ap.parse_args(argv)

    if a.cmd == 'list':
        print('glyphs:', ', '.join(sorted(glyphs.GLYPHS)))
        print('styles:', ', '.join(sorted(styles.STYLES)))
        return 0

    if a.cmd == 'styles':
        from . import style as style_mod
        import styles as _styles
        for n in sorted(style_mod.STYLE_DEFS):
            st = style_mod.get(n)
            folder = n if n in _styles.folders() else n.split('-')[0]
            print('%-16s styles/%-14s fit %-14s suits %s'
                  % (n, folder, st.fit or 'pack', ', '.join(sorted(_styles.suited(folder)))))
        return 0

    if a.cmd == 'style':
        from . import style as style_mod, preview as preview_mod, gates as gates_mod
        if a.action == 'list':
            for n in sorted(style_mod.STYLE_DEFS):
                print(style_mod.get(n).describe())
            return 0
        if not a.name:
            print('a style name is required for check and preview')
            return 2
        if a.action == 'check':
            print(preview_mod.report(a.name))
            ok, msg = gates_mod.gate_style_valid(a.name)
            print(('OK  ' if ok else 'FAIL') + ' style-valid: ' + msg)
            ok2, msg2 = gates_mod.gate_style_fit(a.name)
            print(('OK  ' if ok2 else 'FAIL') + ' style-fit: ' + msg2)
            return 0 if (ok and ok2) else 1
        if a.action == 'preview':
            if not a.src:
                print('preview needs --src <artwork dir>')
                return 2
            import sys
            sys.path.insert(0, '/workspace/glassify')
            import engine
            out = preview_mod.preview(a.name, a.src, engine, a.out, count=a.count,
                                      background=a.background)
            print('wrote', out)
            return 0

    if a.cmd == 'render':
        styles.render(a.name, a.style, a.size).save(a.out)
        print('wrote', a.out)
        return 0

    if a.cmd == 'set':
        written = pack.build_set(a.out, a.only, a.style, a.size)
        print('wrote %d icons to %s' % (len(written), a.out))
        return 0

    if a.cmd == 'sample':
        from . import sample as sample_mod
        sample_mod.sheet(a.style, a.out, a.style, wallpaper=a.wallpaper)
        print('wrote', a.out)
        return 0

    if a.cmd == 'pack':
        comps = json.load(open(a.components)) if a.components else {}
        facts = pack.build_pack(a.out, style=a.style, size=a.size, package=a.package,
                                label=a.label, version_code=a.version_code,
                                version_name=a.version_name, min_sdk=a.min_sdk,
                                target_sdk=a.target_sdk, components=comps,
                                keystore=a.keystore, ks_pass=a.ks_pass,
                                key_alias=a.key_alias, key_pass=a.key_pass, sdk=a.sdk)
        print(json.dumps(facts, indent=2))
        return 0

    if a.cmd == 'engrave':
        from PIL import Image
        os.makedirs(a.out, exist_ok=True)
        n = 0
        for src in a.sources:
            im = Image.open(src)
            engrave.engrave(im, a.style).save(os.path.join(a.out, os.path.basename(src)),
                                              compress_level=6)
            n += 1
        print('engraved %d icons into %s' % (n, a.out))
        return 0

    if a.cmd == 'verify-rebuild':
        checks = rebuild.verify_rebuild(a.original, a.rebuilt)
        bad = 0
        for name, ok, msg in checks:
            print('%-22s %s  %s' % (name, 'PASS' if ok else 'FAIL', msg))
            bad += 0 if ok else 1
        return 1 if bad else 0

    if a.cmd == 'batch':
        print(json.dumps(batch.engrave_dir(a.src, a.out, a.style, a.workers,
                                           not a.no_resume, a.limit), indent=2))
        return 0

    if a.cmd == 'update-pack':
        icons = []
        for spec in a.icon:
            name, path = spec.split('=', 1)
            icons.append(('res/drawable-nodpi-v4/%s.png' % name, path))
        comps = []
        for spec in a.component:
            comp, drawable = spec.split('=', 1)
            pkg, act = comp.split('/', 1)
            comps.append((pkg, act, drawable))
        unsigned = a.out + '.unsigned'
        facts = update_pack.add_icons(a.original, unsigned, icons, comps)
        if a.keystore:
            update_pack.sign_and_align(unsigned, a.out, a.keystore, a.ks_pass,
                                       a.key_alias or 'iconsgen', None, a.min_sdk, a.sdk)
            os.remove(unsigned)
            facts['signed'] = True
        else:
            shutil.move(unsigned, a.out)
            facts['signed'] = False
        facts['size'] = os.path.getsize(a.out)
        print(json.dumps(facts, indent=2))
        return 0

    if a.cmd == 'gate':
        names = list(glyphs.GLYPHS)
        results = gates.run_all(a.apk, names, a.package, a.min_sdk, a.sdk)
        bad = 0
        for name, (ok, msg) in results:
            print('%-15s %s  %s' % (name, 'PASS' if ok else 'FAIL', msg))
            bad += 0 if ok else 1
        return 1 if bad else 0

    return 2


if __name__ == '__main__':
    sys.exit(main())
