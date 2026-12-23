"""engrave-bare: the print.

No tile at all: the mark is paper with an ink contour, cut straight onto the wallpaper. It needs
a wallpaper the marks can sit on directly.
"""

from iconsgen.style import Style

FITS_SUITED = {'square': 'no tile, so the mark carries the shape'}

STYLE = Style(
    name='engrave-bare', version='1.0.0',
    plate=(0xE8, 0xE8, 0xE8), plate_alpha=255, ink=(0x08, 0x08, 0x08),
    tile_radius=0.20, frame_color=(0x08, 0x08, 0x08), edge='soft', grain=True,
    hatch_period=0.042, hatch_width=0.0105, hatch_angle=132.0, hatch_alpha=0.20,
    edge_rough=0.0, keyline=(0x08, 0x08, 0x08), keyline_width=0.011,
    glyph_scale=0.66, stroke_ratio=0.011, plate_mode='none',
    notes='no tile at all: the mark is paper with an ink contour, cut straight onto the wallpaper',
)
