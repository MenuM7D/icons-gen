"""blush: the shipped pack.

The style the pack was drawn in: a pale blush plate, near-black ink and one crimson dot. Its
numbers come from the pack itself (docs/icon-design.md, section 7).
"""

from iconsgen.style import Style

FITS_SUITED = {'pack': 'the pack it was drawn for', 'rounded-square': 'same silhouette, tighter corner'}

STYLE = Style(
    name='blush', version='1.1.0',
    plate=(0xFE, 0xD2, 0xDE), plate_alpha=250,
    ink=(0x10, 0x03, 0x04),
    tile_radius=0.235,
    frame_color=(0x10, 0x03, 0x04),
    grain=False,
    accent=(0xB9, 0x05, 0x13), accent_at=(0.855, 0.145, 0.028),
    stroke_ratio=3.2 / 144,
    edge='soft',
    notes='pale blush plate, near-black ink, one crimson dot; the tile ends at a soft edge, '
          'no ring and no hairline',
)
