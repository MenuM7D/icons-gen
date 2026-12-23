import numpy as np
import pytest

from iconsgen import glyphs, styles, glyphlib


def test_every_glyph_renders_and_has_ink():
    for name in glyphs.GLYPHS:
        im = styles.render(name, 'engraved', 144)
        assert im.size == (144, 144)
        a = np.asarray(im)
        # the plate covers most of the tile
        assert (a[:, :, 3] > 0).mean() > 0.55, name
        # the glyph leaves a real mark: bright pixels inside the plate
        bright = (a[:, :, :3].mean(2) > 120).mean()
        assert 0.02 < bright < 0.55, (name, bright)


def test_glyph_names_are_stable():
    expected = {'phone', 'messages', 'camera', 'gallery', 'music', 'video', 'browser',
                'mail', 'notes', 'calendar', 'clock', 'files', 'maps', 'store',
                'settings', 'weather'}
    assert expected <= set(glyphs.GLYPHS)


def test_styles_are_data():
    for name, st in styles.STYLES.items():
        for key in ('radius', 'period', 'width', 'carve', 'ring'):
            assert key in st, (name, key)


def test_style_changes_the_plate_not_the_glyph():
    a = np.asarray(styles.render('camera', 'engraved', 144))
    b = np.asarray(styles.render('camera', 'engraved-coarse', 144))
    assert a.shape == b.shape
    assert not np.array_equal(a, b)
    # the ink silhouette is the same shape under both grains
    ink_a = a[:, :, :3].mean(2) > 120
    ink_b = b[:, :, :3].mean(2) > 120
    overlap = (ink_a & ink_b).sum() / max(1, ink_a.sum())
    assert overlap > 0.85


def test_unknown_glyph_is_an_error():
    with pytest.raises(KeyError):
        styles.render('nope', 'engraved', 144)


def test_canvas_primitives_do_not_crash():
    c = glyphlib.Canvas(32)
    c.line([(0.1, 0.1), (0.9, 0.9)], w=0.05)
    c.poly([(0.2, 0.2), (0.8, 0.2), (0.5, 0.8)])
    c.circle((0.5, 0.5), 0.2)
    c.ring((0.5, 0.5), 0.3, w=0.05)
    c.rrect((0.2, 0.2, 0.8, 0.8), 0.1, w=0.05)
    c.arc((0.5, 0.5), 0.3, 0, 180, w=0.05)
    c.band((0.5, 0.5), 0.3, 200, 340, 0.08, ears=0.05)
    c.erase_circle((0.5, 0.5), 0.05)
    m = c.mask(32)
    assert m.size == (32, 32)
    assert np.asarray(m).max() == 255
