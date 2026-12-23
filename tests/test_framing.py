"""The framing rule: a mark keeps its source's scale, position and symmetry."""
import pytest

from iconsgen import framing as F
from iconsgen import gates
from passes import engrave_pass as E
import tests.make_fixtures as fixtures


@pytest.fixture(scope='module')
def sources(tmp_path_factory):
    d = tmp_path_factory.mktemp('framing')
    fixtures.build(str(d))
    return [str(p) for p in sorted(d.glob('*.png'))]


def test_a_source_icon_keeps_its_own_framing(sources):
    ok, msg = gates.gate_framing('engrave-ink', [(p, None) for p in sources])
    assert ok, msg


def test_the_mark_is_not_normalised_to_a_target_size(sources):
    st = E.style_mod.get('engrave-ink')
    for p in sources:
        _, out, src = E.framing_of(p, st)
        if src['fill'] < 1.0 - 2 * F.SAFE:
            assert abs(out['fill'] - src['fill']) <= F.TOLERANCE, p


def test_a_mark_keeps_its_own_position(sources):
    st = E.style_mod.get('engrave-ink')
    for p in sources:
        _, out, src = E.framing_of(p, st)
        assert abs(out['cx'] - src['cx']) <= F.TOLERANCE + 0.02, p
        assert abs(out['cy'] - src['cy']) <= F.TOLERANCE + 0.02, p


def test_the_gate_catches_a_re_normalised_mark(sources):
    """The old behaviour - every mark pulled to a fixed fraction, centred on its ink - must fail."""
    st = E.style_mod.get('engrave-ink')
    _, out, src = E.framing_of(sources[0], st)
    shrunk = dict(out, fill=0.62, cx=0.5, cy=0.5)
    ok, msg = F.allowed(src, shrunk)
    assert not ok
    assert 'scaled' in msg or 'moved' in msg


def test_an_overflowing_mark_is_shrunk_into_the_safe_area(sources):
    st = E.style_mod.get('engrave-ink')
    p = [s for s in sources if s.endswith('overflow.png')][0]
    _, out, src = E.framing_of(p, st)
    assert src['fill'] > 1.0 - 2 * F.SAFE
    assert out['fill'] <= 1.0 - 2 * F.SAFE + F.TOLERANCE


def test_a_speck_does_not_define_the_framing():
    """Three of the pack's own drawables carry 1 px debris in a corner; a rounded tile cuts it
    away, and the gate must not read that as the mark shrinking."""
    import numpy as np
    m = np.zeros((144, 144), bool)
    m[40:100, 40:100] = True        # the mark
    m[6, 58] = True                 # debris, the size the pack's artwork carries
    assert F.despeckle(m).sum() == m.sum() - 1
    box = F.bbox_of(F.despeckle(m))
    assert abs(box['fill'] - 60 / 144.0) < 0.01
