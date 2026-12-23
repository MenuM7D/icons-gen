"""The frame is one constant layer the engine stamps on every icon.

These tests hold the three things that make it a constant: the same pixels on
every icon, drawn on top of whatever the artwork does, and no second ring from a
source that carries its own tile rim.
"""
import numpy as np
from PIL import Image, ImageDraw

from iconsgen import engrave, styles


def _glyph(tmp_path, name, box=(18, 30, 126, 114)):
    im = Image.new('RGBA', (144, 144), (0, 0, 0, 0))
    ImageDraw.Draw(im).rounded_rectangle(list(box), radius=12, fill=(255, 255, 255, 255))
    p = tmp_path / name
    im.save(p)
    return Image.open(p)


def _ring_band(size=144):
    return styles.rim_band((size, size), radius=styles.FRAME['rings'][0][0], width=2)


def _glass_like(tmp_path):
    """A source icon shaped like the pack's glass originals: dark translucent
    tile, bright rim on its own tile edge at RIM_PATH, small bright glyph."""
    im = Image.new('RGBA', (144, 144), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 143, 143], radius=int(styles.RIM_PATH * 144), fill=(26, 26, 26, 166))
    d.rounded_rectangle([0, 0, 143, 143], radius=int(styles.RIM_PATH * 144),
                        outline=(200, 200, 200, 220), width=2)
    d.rectangle([56, 56, 88, 88], fill=(240, 240, 240, 255))
    p = tmp_path / 'glass.png'
    im.save(p)
    return Image.open(p)


def test_frame_is_the_same_pixels_on_every_icon(tmp_path):
    a = np.asarray(engrave.engrave(_glyph(tmp_path, 'a.png')))
    b = np.asarray(engrave.engrave(_glyph(tmp_path, 'b.png', box=(40, 40, 104, 104))))
    band = _ring_band()
    assert band.sum() > 500
    assert np.array_equal(a[band], b[band])
    assert (a[band][:, :3].mean(axis=1) > 200).all()


def test_frame_is_drawn_over_the_artwork(tmp_path):
    # artwork that covers the whole tile: the frame still wins on its own path
    full = _glyph(tmp_path, 'full.png', box=(0, 0, 143, 143))
    a = np.asarray(engrave.engrave(full))
    band = _ring_band()
    assert (a[band][:, :3].mean(axis=1) > 200).all()


def test_a_source_rim_does_not_become_a_second_ring(tmp_path):
    a = np.asarray(engrave.engrave(_glass_like(tmp_path)))
    # the two paths coincide along the straight edges, so only the corner part of
    # the outer path is a fair test: there the ring must not appear twice
    outer = styles.rim_band((144, 144), radius=styles.RIM_PATH, width=2) & ~_ring_band()
    assert outer.sum() > 400
    lum = a[outer][:, :3].mean(axis=1)
    assert (lum < 90).all()            # plate or grain, never ink
    assert (a[_ring_band()][:, :3].mean(axis=1) > 200).all()


def test_frame_is_one_ring_at_the_calibrated_radius():
    assert styles.FRAME['rings'] == [(0.237, 2)]
    assert styles.FRAME['color'] == styles.INK
    assert styles.RIM_PATH == 0.379
    assert styles.RIM_BAND_WIDTH == 5
