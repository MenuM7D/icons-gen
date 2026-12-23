"""engrave-ink: the print, inked.

The same cut inked: a black block with paper lines through it, plate and ink swapped, because on
a wallpaper that is half solid black the tile has to choose a side. This is the style the pack
ships.
"""

from iconsgen.style import Style

FITS_SUITED = {
    'pack': 'the shipped tile',
    'square': 'a print has no rounded corners',
    'rounded-square': 'the common pack shape',
    'squircle': 'a Galaxy shows this by default',
    'circle': 'the strictest common fit',
    'teardrop': 'ThemePark offers it',
    'flower': 'the owner picked it; its safe box is the smallest, so marks come in furthest',
    'pentagon': 'the owner picked it; odd sides, so no left-right symmetry to sit a mark against',
    'hexagon': 'the owner picked it',
    'heptagon': 'the owner picked it',
    'octagon': 'the owner picked it',
    'arch': 'the owner picked it; a mark sits lower to stay inside the dome',
    'capsule': 'the owner picked it; it takes width from every mark',
    'blob': 'the owner picked it; no straight run, so a mark is cut wherever it reaches the edge',
    'ios-superellipse': 'Apple\'s own curve; holds a bigger mark than the squircle (0.871 vs 0.801)',
    'rounded-square-020': 'the rounded square with a bigger radius',
    'rounded-square-025': 'the rounded square at the last radius before it reads as a squircle',
}

STYLE = Style(
    name='engrave-ink', version='1.0.0',
    plate=(0x08, 0x08, 0x08), plate_alpha=255,
    ink=(0xE8, 0xE8, 0xE8),
    tile_radius=0.400,
    frame_color=(0xE8, 0xE8, 0xE8),
    edge='soft',
    grain=True,
    hatch_period=0.042, hatch_width=0.0105, hatch_angle=132.0, hatch_alpha=0.20,
    edge_rough=0.010, edge_rough_curved=0.004,
    keyline=(0xE8, 0xE8, 0xE8), keyline_width=0.009,
    glyph_scale=0.66,
    stroke_ratio=0.009,
    notes='the same cut inked: black block, paper glyph, paper contour; for the solid-black '
          'half of the wallpaper',
)
