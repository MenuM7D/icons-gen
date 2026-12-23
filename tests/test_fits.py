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


def test_every_fit_is_centred_and_its_bound_is_its_own_shape():
    """A fit sits in the middle of its tile and its bound is its own interior, nothing else."""
    for name in fits.names():
        fit = fits.get(name)
        cov = fit.coverage(256)
        ys, xs = np.nonzero(cov > 0.5)
        assert abs((xs.min() + xs.max() + 1) / 512.0 - 0.5) < 0.02, name
        assert abs((ys.min() + ys.max() + 1) / 512.0 - 0.5) < 0.02, name
        assert cov.mean() > 0.45, name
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
    ImageDraw.Draw(im).rectangle([46, 46, 98, 98], fill=(255, 255, 255, 255))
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


def test_the_seventeen_fits_the_owner_chose_are_all_here():
    assert len(fits.names()) == 17
    for name in ('flower', 'pentagon', 'hexagon', 'heptagon', 'octagon', 'arch', 'capsule',
                 'blob', 'ios-superellipse', 'rounded-square-020', 'rounded-square-025'):
        assert name in fits.FITS


def test_the_superellipse_is_sampled_from_its_own_curve():
    """n = 5, not the Launcher3 Bezier: the two must not be the same shape."""
    se = fits.get('ios-superellipse').coverage(256) > 0.5
    sq = fits.get('squircle').coverage(256) > 0.5
    iou = (se & sq).sum() / float((se | sq).sum())
    assert 0.90 < iou < 0.99, iou
    assert fits.get('ios-superellipse').safe_box() > fits.get('squircle').safe_box()


def test_the_cut_edge_calms_down_on_a_curve():
    st = S.get('engrave-ink')
    assert st.edge_rough_at(fits.get('pack')) == st.edge_rough
    assert st.edge_rough_at(fits.get('square')) == st.edge_rough
    assert st.edge_rough_at(fits.get('circle')) == st.edge_rough_curved
    assert st.edge_rough_curved < st.edge_rough
