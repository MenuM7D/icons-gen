"""Sample sheet: 16 original glyphs on his wallpaper.

Top block: the icons at the size they actually appear on his 720-wide screen
(120 px, four columns like his app drawer).
Bottom block: six of them at 220 px so the engraving detail is visible.
"""
import sys, os
from PIL import Image, ImageDraw, ImageFont


from . import styles

WP = '/downloads/1000178929-f0f507e8-d952fab6.jpg'
NAMES = ['phone', 'messages', 'camera', 'gallery', 'music', 'video', 'browser', 'mail',
         'notes', 'calendar', 'clock', 'files', 'maps', 'store', 'settings', 'weather']
TRUE, BIG, GAP, COLS = 120, 220, 18, 4
PAD = (720 - COLS * TRUE - (COLS - 1) * GAP) // 2


def label(d, xy, text, box=False):
    if box:
        w = d.textlength(text)
        d.rectangle([xy[0] - 2, xy[1] - 1, xy[0] + w + 2, xy[1] + 12], fill=(8, 8, 9))
    d.text((xy[0] + 1, xy[1] + 1), text, fill=(0, 0, 0))
    d.text(xy, text, fill=(235, 232, 226))


def sheet(style, out_path, title=None, wallpaper=None):
    rows = (len(NAMES) + COLS - 1) // COLS
    top_h = 34 + rows * (TRUE + 20)
    big_rows = 2
    big_h = big_rows * (BIG + 22)
    h = top_h + 18 + big_h + 16
    canvas = Image.new('RGB', (720, h), (6, 6, 7))

    path = wallpaper or WP
    if os.path.exists(path):
        wp = Image.open(path).convert("RGB")
    else:
        # no wallpaper on this machine (CI, a fresh clone): a plain blush field, same size
        wp = Image.new("RGB", (720, 1560), (254, 210, 222))
    band = wp.crop((0, 520, 720, 520 + top_h)).resize((720, top_h))
    canvas.paste(band, (0, 0))
    scrim = Image.new('RGBA', (720, top_h), (0, 0, 0, 105))
    canvas.paste(Image.alpha_composite(canvas.crop((0, 0, 720, top_h)).convert('RGBA'), scrim).convert('RGB'), (0, 0))

    d = ImageDraw.Draw(canvas)
    label(d, (PAD, 10), title + '  -  true size on his screen')

    for i, name in enumerate(NAMES):
        im = styles.render(name, style, 200).resize((TRUE, TRUE), Image.LANCZOS)
        x = PAD + (i % COLS) * (TRUE + GAP)
        y = 34 + (i // COLS) * (TRUE + 20)
        canvas.paste(im, (x, y), im)
        label(d, (x, y + TRUE + 2), name, box=True)

    y0 = top_h + 18
    big = ['camera', 'clock', 'maps', 'settings', 'phone', 'weather']
    for i, name in enumerate(big):
        im = styles.render(name, style, 400).resize((BIG, BIG), Image.LANCZOS)
        col, row = i % 3, i // 3
        x = 30 + col * (BIG + 20)
        y = y0 + row * (BIG + 22)
        canvas.paste(im, (x, y), im)
        label(d, (x, y + BIG + 2), name)
    canvas.save(out_path)
    print('wrote', out_path, canvas.size)


if __name__ == '__main__':
    sheet('engraved', '/downloads/iconsgen-sample-engraved.png', 'engraved')
    sheet('engraved-coarse', '/downloads/iconsgen-sample-coarse.png', 'engraved, coarser grain')
