"""engrave-torn: the print.

A torn paper tile: fibrous edge, no printed contour, no keyline. The roughest of the treatments
and the one that needs the most room around the mark.
"""

from iconsgen.style import Style

FITS_SUITED = {'pack': 'the shipped tile'}

STYLE = Style(
    name='engrave-torn', version='1.0.0',
    plate=(0xE8, 0xE8, 0xE8), plate_alpha=255, ink=(0x08, 0x08, 0x08),
    tile_radius=0.19, frame_color=(0x08, 0x08, 0x08), edge='soft', grain=True,
    hatch_period=0.042, hatch_width=0.0105, hatch_angle=132.0, hatch_alpha=0.20,
    edge_rough=0.022, keyline=None, keyline_width=None,
    glyph_scale=0.66, stroke_ratio=0.0, torn=True,
    notes='a torn paper tile: fibrous edge, no printed contour',
)
