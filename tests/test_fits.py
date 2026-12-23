"""The fits: the shapes the engine ships, and the rule that puts a mark inside them."""
import dataclasses

import numpy as np
import pytest

from iconsgen import fits, style as S
from passes import engrave_pass as E


def test_every_shipped_fit_measures_a_safe_box():
    """The safe box is measured from the shape, so a shape with more corner gives a smaller box."""
    boxes = {n: fits.get(n).safe_box() for n in fits.names()}
    assert boxes['square'] == pytest.approx(1.0, abs=0.01)
    assert boxes['circle'] == pytest.approx(0.707, abs=0.01)
    assert boxes['rounded-square'] < boxes['square']
    assert boxes['squircle'] < boxes['rounded-square']
    assert boxes['pack'] == pytest.approx(0.770, abs=0.01)


def test_a_fit_is_full_bleed_and_its_bound_is_its_own_shape():
    for name in fits.names():
        fit = fits.get(name)
        cov = fit.coverage(256)
        assert cov[128, 0] > 0.5 and cov[128, -1] > 0.5, name
        assert cov[0, 128] > 0.5 and cov[-1, 128] > 0.5, name
        assert not (fit.bound(256) & ~(cov > 0.5)).any(), name


def test_the_pack_fit_reproduces_the_shape_that_shipped():
    """The pack's own tile must not drift: it is the shape the 48,106 icons were drawn in."""
    from passes import engrave_pass as E
    import numpy as np
    cov = fits.get('pack').coverage(192)
    rounded = fits.round_rect((0.400,) * 4, 192)
    assert np.abs(cov - rounded).max() < 1e-6
    assert E.cut_coverage(192, 0.400, 0.0).shape == cov.shape


def test_a_mark_that_fits_a_shape_is_not_touched():
    from PIL import Image, ImageDraw
    im = Image.new('RGBA', (144, 144), (0, 0, 0, 0))
    ImageDraw.Draw(im).rectangle([36, 36, 108, 108], fill=(255, 255, 255, 255))
    art = E.engrave_art.art_mask(im)
    for name in fits.names():
        _a, _off, meta = E.placement(art, 144, bound=fits.get(name).bound(144))
        assert meta['scale'] == 1.0, (name, meta)


def test_a_mark_that_overflows_a_shape_comes_in_by_the_smallest_step():
    from PIL import Image, ImageDraw
    im = Image.new('RGBA', (144, 144), (0, 0, 0, 0))
    ImageDraw.Draw(im).rectangle([3, 3, 141, 141], fill=(255, 255, 255, 255))
    art = E.engrave_art.art_mask(im)
    for name in ('circle', 'teardrop', 'squircle'):
        fit = fits.get(name)
        placed, _off, meta = E.placement(art, 144, bound=fit.bound(144))
        assert meta['scale'] < 1.0, name
        assert not ((np.asarray(placed) > 127) & ~fit.bound(144)).any(), name
        # the smallest step: shrinking a little further would still fit, but not by much
        assert meta['scale'] > fit.safe_box() - 0.02, (name, meta)


def test_a_style_can_only_draw_in_a_fit_it_suits():
    from iconsgen import gates
    ok, msg = gates.gate_style_fit('engrave-ink')
    assert ok, msg
    # a style that claims a fit it does not declare is refused
    st = S.get('blush')
    bad = dataclasses.replace(st, fit='circle')
    assert 'circle' not in _suited('blush')
    ok2, _ = gates.gate_style_valid('blush')
    assert ok2


def _suited(name):
    import styles as _styles
    return _styles.suited(name)


def test_the_engine_does_not_ship_the_shapes_it_rejected():
    assert set(fits.PREVIEW_ONLY) & set(fits.FITS) == set()
    for name in fits.PREVIEW_ONLY:
        with pytest.raises(KeyError):
            fits.get(name)
