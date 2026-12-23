"""engrave-tonal: the print.

The mark itself drawn in hatching rather than filled: a tonal engraving of an app mark, which is
what the wallpaper does with its own shapes.
"""

from iconsgen.style import Style

FITS_SUITED = {'pack': 'the shipped tile', 'square': 'a print has no rounded corners'}

STYLE = Style(
    name='engrave-tonal', version='1.0.0',
    plate=(0xE8, 0xE8, 0xE8), plate_alpha=255, ink=(0x08, 0x08, 0x08),
    tile_radius=0.20, frame_color=(0x08, 0x08, 0x08), edge='soft', grain=True,
    hatch_period=0.042, hatch_width=0.0105, hatch_angle=132.0, hatch_alpha=0.20,
    edge_rough=0.010, edge_rough_curved=0.004, keyline=(0x08, 0x08, 0x08), keyline_width=0.008,
    glyph_scale=0.66, stroke_ratio=0.008, mark='tonal',
    notes='the mark itself is hatched, not filled: a tonal engraving of the app mark',
)
