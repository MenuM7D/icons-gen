"""engrave-hatch: the print.

A cross-hatched grey field with the mark knocked out in paper: the wallpaper's own grey masses,
not a tint of the plate.
"""

from iconsgen.style import Style

FITS_SUITED = {'pack': 'the shipped tile', 'square': 'a print has no rounded corners'}

STYLE = Style(
    name='engrave-hatch', version='1.0.0',
    plate=(0xE8, 0xE8, 0xE8), plate_alpha=255, ink=(0x08, 0x08, 0x08),
    tile_radius=0.20, frame_color=(0x08, 0x08, 0x08), edge='soft', grain=True,
    hatch_period=0.042, hatch_width=0.026, hatch_angle=132.0, hatch_alpha=1.0,
    edge_rough=0.010, edge_rough_curved=0.004, keyline=(0x08, 0x08, 0x08), keyline_width=0.009,
    glyph_scale=0.66, stroke_ratio=0.009, cross_hatch=True, mark='knockout',
    notes='a cross-hatched grey field with the mark knocked out in paper',
)
