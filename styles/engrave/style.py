"""engrave: the print.

The engraving, un-inked: paper field, ink glyph, hatched at the print's own angle, cut edge with
a printed contour. Every number is measured off the 0637 wallpaper (docs/icon-design.md, section
13).
"""

from iconsgen.style import Style

FITS_SUITED = {'pack': 'the shipped tile', 'square': 'a print has no rounded corners', 'rounded-square': 'the common pack shape'}

STYLE = Style(
    name='engrave', version='1.0.0',
    plate=(0xE8, 0xE8, 0xE8), plate_alpha=255,     # the paper: its second commonest bin, 7.9%
    ink=(0x08, 0x08, 0x08),                        # the ink: its commonest bin, 51.7%
    tile_radius=0.400,                             # the pack's own corner: best rounded-rect fit over 5 tiles, IoU 0.986
    frame_color=(0x08, 0x08, 0x08),
    edge='soft',
    grain=True,
    hatch_period=0.042, hatch_width=0.0105, hatch_angle=132.0, hatch_alpha=0.20,
    edge_rough=0.010, edge_rough_curved=0.004,
    keyline=(0x08, 0x08, 0x08), keyline_width=0.009,
    glyph_scale=0.66,
    stroke_ratio=0.009,
    notes='paper field, ink glyph, hatched at the print\'s own angle, cut edge with a printed '
          'contour; the engraver cuts paper lines back through the glyph where it is thick',
)
