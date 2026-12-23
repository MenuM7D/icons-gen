"""Every fit the engine knows, every fit it rejected, and the ones it would add later: real icons.

    python3 scripts/fits_sheet.py [style] [out-dir]

Each row is one fit rendered through the pass with the given style, on the pack's own drawables.
Nothing here is drawn by hand: the tiles are the files the pass writes, shown at drawer size
(132 px, as a launcher would draw them) and at 3x (432 px, nearest neighbour, to read the edge).
"""
import dataclasses
import io
import os
import sys
import textwrap
import zipfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from iconsgen import fits, style as style_mod  # noqa: E402
from passes import engrave_pass as E  # noqa: E402

SRC = '/downloads/Glassify-Dark-v3.1.0.apk'
PICKS = [('phone', 'dz95onno'), ('whatsapp', 'c07mhpbj'), ('gmail', 'w7abl97s'),
         ('maps', 'jmpejkip'), ('youtube', 'iwsm6t46'), ('chrome', 'nxsqg3jh')]
DRAWER = 132
NATIVE = 144
Z = 3

LEFT_OUT_WHY = {
    'flower': 'no themed pack ships it; five petals cut every mark corner and read as a sticker at 120 px',
    'pentagon': 'an odd number of sides breaks the left-right symmetry every mark is drawn with',
    'hexagon': 'a stop sign at drawer size, and no pack ships it as a mask',
    'heptagon': 'odd sides, and the angles land on the mark strokes at 120 px',
    'octagon': 'reads as a stop sign and clips a mark at eight points instead of four',
    'arch': 'no pack ships it, and it pushes every mark down with no symmetry to justify it',
    'capsule': 'a mark has to be re-proportioned, not shrunk; it cannot be applied without redrawing',
    'blob': 'not a mask: each icon is redrawn by hand, impossible for 48,106 marks we did not draw',
}

LATER_WHY = {
    'ios-superellipse': 'Apple\'s own curve, not Launcher3\'s Bezier: sample the superellipse and compare at 120 px. Half a day',
    'rounded-square-020': 'trivial, the fit already takes a radius. Worth it only for a named target pack',
    'rounded-square-025': 'same: a radius, not a new mechanism. Add when a pack needs it',
}


def font(size, bold=False):
    p = ('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf' if bold
         else '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf')
    return ImageFont.truetype(p, size)


def label(d, xy, text, f, fill=(235, 235, 235)):
    d.text((xy[0] + 1, xy[1] + 1), text, font=f, fill=(8, 8, 8))
    d.text(xy, text, font=f, fill=fill)


def render(style, fit_name, drawable, size=NATIVE):
    z = zipfile.ZipFile(SRC)
    im = Image.open(io.BytesIO(z.read('res/drawable-nodpi-v4/%s.png' % drawable))).convert('RGBA')
    return E.render_art(im, style, size)


def sheet(style, out, rows, title, subtitle, cols=3):
    st = style_mod.get(style)
    pad, gap, gut = 26, 14, 260
    cell = NATIVE * Z
    cell_w = gut + 2 * (DRAWER + gap) + 14 + cell
    per_col = (len(rows) + cols - 1) // cols
    W = pad * 2 + cols * cell_w + (cols - 1) * 40
    H = pad + 62 + per_col * (cell + 64) + pad
    c = Image.new('RGB', (W, H), (58, 58, 62))
    d = ImageDraw.Draw(c)
    label(d, (pad, 10), title, font(26, True))
    label(d, (pad, 44), subtitle, font(16), (200, 200, 200))
    f13, f12 = font(15), font(13)
    for i, (name, fit, why) in enumerate(rows):
        col, r = divmod(i, per_col)
        x0 = pad + col * (cell_w + 40)
        y = pad + 62 + r * (cell + 64)
        label(d, (x0, y + 2), name, font(22, True), (255, 255, 255))
        label(d, (x0, y + 28), 'safe box %.3f' % fit.safe_box(), f13, (190, 190, 190))
        yy = y + 50
        for line in textwrap.wrap(why, 34)[:4]:
            label(d, (x0, yy), line, f12, (205, 205, 205))
            yy += 16
        fs = dataclasses.replace(st, fit=name if name in fits.FITS else None,
                                 fit_obj=None if name in fits.FITS else fit)
        for j, (_nm, res) in enumerate(PICKS[:2]):
            im = render(fs, name, res, NATIVE).resize((DRAWER, DRAWER), Image.LANCZOS)
            c.paste(im, (x0 + gut + j * (DRAWER + gap), y + 8), im)
        im = render(fs, name, PICKS[0][1], NATIVE).resize((cell, cell), Image.NEAREST)
        c.paste(im, (x0 + gut + 2 * (DRAWER + gap) + 14, y), im)
    c.save(out)
    return out, c.size


def main(style, out_dir):
    st = style_mod.get(style)
    why = {
        'pack': 'the tile this pack already ships, measured; a rebuilt icon keeps its pack',
        'square': 'the mask Android uses when a device ships no overlay; nothing is cut',
        'rounded-square': 'AOSP RoundedSquare at 0.15; the shape most packs settle on',
        'squircle': 'Samsung One UI default, the device this pack runs on',
        'circle': 'the strictest common fit; its inscribed square is 0.707 of the tile',
        'teardrop': 'three full corners, one tight; ThemePark and Nova ship it',
        'flower': 'Pixel Themes / Nova; five lobes, the smallest safe box of the set',
        'pentagon': 'Pixel Themes / Nova; odd sides, no left-right symmetry',
        'hexagon': 'Pixel Themes / Nova; six sides, vertices top and bottom',
        'heptagon': 'Pixel Themes / Nova; seven sides, the least symmetric of the set',
        'octagon': 'Pixel Themes / Nova; four sides cutting the corners of a square mark',
        'arch': 'the engine\'s own; a dome top, so a mark sits lower to stay inside it',
        'capsule': 'the engine\'s own; narrower than the tile, so it takes width from every mark',
        'blob': 'the engine\'s own; no straight run, so a mark is cut wherever it reaches the edge',
        'ios-superellipse': 'Apple, iOS 7 and later: the superellipse sampled at n = 5',
        'rounded-square-020': 'the same mechanism as rounded-square, corner 0.20',
        'rounded-square-025': 'the same mechanism, corner 0.25',
    }
    engine = [(n, fits.get(n), why[n]) for n in fits.names()]
    out = []
    out.append(sheet(style, os.path.join(out_dir, 'fits-all.png'), engine,
                     '%s: all seventeen fits the engine knows' % style,
                     'real pack drawables through the pass: three at drawer size (132 px), one at 3x (432 px)'))
    later = [(n, f, LATER_WHY[n]) for n, f in fits.LATER.items()]
    out.append(sheet(style, os.path.join(out_dir, 'fits-later.png'), later,
                     '%s: fits that could be added later' % style,
                     'each with what it would take, rendered now so the difference is visible'))
    return out


if __name__ == '__main__':
    style = sys.argv[1] if len(sys.argv) > 1 else 'engrave-ink'
    out_dir = sys.argv[2] if len(sys.argv) > 2 else '/downloads'
    for r in main(style, out_dir):
        print(r)
