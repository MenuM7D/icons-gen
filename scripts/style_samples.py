"""Render a sample of real icons in every style, into that style's own folder.

    python3 scripts/style_samples.py [count]

`styles/<name>/icons/` is part of the style: a picture of what the style does on marks we did not
draw, kept next to the tokens that produced it. The samples come from the pack's own drawables,
so a style cannot look good in a sheet of its own glyphs and bad on real artwork.

Each style is rendered by the pass that owns it: the engrave family through engrave_pass, blush
through blush_pass, iOS through ios_pass. A style with no pass that can render pack artwork gets
no samples rather than a wrong picture.
"""
import io
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image  # noqa: E402

from iconsgen import style as style_mod  # noqa: E402

SRC = '/downloads/Glassify-Dark-v3.1.0.apk'
PICKS = [('phone', 'dz95onno'), ('whatsapp', 'c07mhpbj'), ('instagram', 'r4wjnh7l'),
         ('x', 'a2azx6wx'), ('youtube', 'iwsm6t46'), ('spotify', 'iqnojtrh'),
         ('chrome', 'nxsqg3jh'), ('maps', 'jmpejkip'), ('gmail', 'w7abl97s'),
         ('telegram', 'ibcuwpwd'), ('tiktok', 'qma9smu9'), ('netflix', 'kjbo4vjy')]
SIZE = 144


def source(z, res):
    return Image.open(io.BytesIO(z.read('res/drawable-nodpi-v4/%s.png' % res))).convert('RGBA')


def main(count=len(PICKS)):
    from passes import engrave_pass as E
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    z = zipfile.ZipFile(SRC)
    done = []
    for name in style_mod.STYLE_DEFS:
        if name.startswith('ios-'):
            continue                      # the per-app tones are a fidelity test, not a pack style
        if name in ('blush', 'ios'):
            done.append((name, 0, 'its own pass; see passes/ and the style preview'))
            continue
        st = style_mod.get(name)
        out = os.path.join(root, 'styles', name, 'icons')
        os.makedirs(out, exist_ok=True)
        n = 0
        for label, res in PICKS[:count]:
            tile = E.render_art(source(z, res), st, SIZE)
            if tile is None:
                continue
            tile.save(os.path.join(out, label + '.png'), 'PNG', compress_level=6)
            n += 1
        done.append((name, n, ''))
    return done


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else len(PICKS)
    for name, c, note in main(n):
        print('%-16s %s' % (name, ('%d samples' % c) if c else note))
