"""Check every icon in my-styles, and prove each one rebuilds from its own folder.

    python3 scripts/my_styles_check.py

For each folder: the recipe and the doc are there, the source exists, the three renders and the
pack drawable exist, and rebuilding from the folder reproduces the shipped drawable byte for byte.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'my-styles'))

import rebuild  # noqa: E402

NEED = ['icon.json', 'docs.md']


def check_folder(folder):
    problems = []
    for f in NEED:
        if not os.path.exists(os.path.join(folder, f)):
            problems.append('%s: missing %s' % (os.path.basename(folder), f))
    if problems:
        return problems
    meta = rebuild.load(folder)
    for key in ('source', 'extraction', 'framing', 'layers', 'drawable', 'components'):
        if key not in meta:
            problems.append('%s: icon.json has no %r' % (os.path.basename(folder), key))
    if not os.path.exists(os.path.join(folder, meta.get('source', ''))):
        problems.append('%s: source %r is not in the folder' % (os.path.basename(folder),
                                                                meta.get('source')))
    if meta.get('extraction') == 'svg':
        if not meta.get('raster'):
            problems.append('%s: icon.json has no \'raster\' for its vector source'
                            % os.path.basename(folder))
        elif not os.path.exists(os.path.join(folder, meta['raster'])):
            problems.append('%s: raster %r is not in the folder'
                            % (os.path.basename(folder), meta['raster']))
    for r in ('144.png', '132.png', '432.png'):
        if not os.path.exists(os.path.join(folder, 'renders', r)):
            problems.append('%s: no renders/%s' % (os.path.basename(folder), r))
    if not os.path.exists(os.path.join(folder, 'pack', meta.get('drawable', '') + '.png')):
        problems.append('%s: no pack/%s.png' % (os.path.basename(folder), meta.get('drawable')))
    if not problems:
        ok, msg = rebuild.check(folder)
        if not ok:
            problems.append(msg)
    return problems


def main():
    folders = [os.path.join(rebuild.ROOT, d) for d in rebuild.folders()]
    if not folders:
        print('FAIL my-styles: no icon folders')
        return 1
    problems = []
    for f in folders:
        problems += check_folder(f)
    for p in problems:
        print('FAIL ' + p)
    if not problems:
        print('OK   my-styles: %d icons, each rebuilds from its own folder byte for byte (%s)'
              % (len(folders), ', '.join(os.path.basename(f) for f in folders)))
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main())
