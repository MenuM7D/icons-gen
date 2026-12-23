"""The style model: validation, contrast, and the tokens the engine renders from."""
import pathlib
import numpy as np
import pytest
from PIL import Image

from iconsgen import style as S


def test_blush_is_valid_and_matches_the_measured_contrast():
    st = S.get('blush')
    assert st.ink_contrast == pytest.approx(14.94, abs=0.05)
    assert st.accent_contrast == pytest.approx(5.01, abs=0.05)


def test_engine_tokens_carry_the_style_and_nothing_else():
    st = S.get('blush')
    toks = st.engine_style()
    assert toks['plate_rgb'] == st.plate
    assert toks['ink_rgb'] == st.ink
    assert toks['dot'][:3] == st.accent_at
    assert toks['dot'][3] == st.accent
    assert toks['grain'] is False
    assert toks['radius'] == st.tile_radius


def test_a_soft_edge_style_carries_no_frame_ring():
    st = S.get('blush')
    assert st.edge == 'soft'
    assert st.engine_frame()['rings'] == []
    assert st.ring_visible() is False
    assert 'soft edge, no ring' in st.describe()


def test_a_ring_style_still_gets_the_engine_constant():
    st = S.Style(name='ringy', version='1', plate=(0xFE, 0xD2, 0xDE), plate_alpha=255,
                 ink=(0x10, 0x03, 0x04), tile_radius=0.2, frame_color=(0x10, 0x03, 0x04))
    assert st.engine_frame()['rings'] == [(S.FRAME_RADIUS, S.FRAME_STROKE)]
    assert st.ring_visible() is True


def test_ink_below_the_contrast_floor_is_rejected():
    bad = S.Style(name='bad', version='1', plate=(0xFE, 0xD2, 0xDE), plate_alpha=255,
                  ink=(0xF0, 0xC8, 0xD4), tile_radius=0.2, frame_color=(0x10, 0x03, 0x04))
    with pytest.raises(S.StyleError) as e:
        bad.validate()
    assert 'below the 4.5:1 floor' in str(e.value)


def test_an_accent_without_a_position_is_rejected():
    bad = S.Style(name='bad', version='1', plate=(0xFE, 0xD2, 0xDE), plate_alpha=255,
                  ink=(0x10, 0x03, 0x04), tile_radius=0.2, frame_color=(0x10, 0x03, 0x04),
                  accent=(0xB9, 0x05, 0x13))
    with pytest.raises(S.StyleError) as e:
        bad.validate()
    assert 'accent_at' in str(e.value)


def test_a_radius_outside_the_range_is_rejected():
    bad = S.Style(name='bad', version='1', plate=(0xFE, 0xD2, 0xDE), plate_alpha=255,
                  ink=(0x10, 0x03, 0x04), tile_radius=0.9, frame_color=(0x10, 0x03, 0x04))
    with pytest.raises(S.StyleError):
        bad.validate()


def test_unknown_style_names_are_rejected():
    with pytest.raises(S.StyleError):
        S.get('does-not-exist')


def test_rendered_tile_matches_the_declared_colours(tmp_path):
    """The gate from the reference: plate, ink and accent must be exact in the output."""
    import sys
    sys.path.insert(0, '/workspace/glassify')
    sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
    try:
        import engine  # the pack engine, from the repo root or the pack machine
    except Exception:
        pytest.skip('pack engine not available here')

    st = S.get('blush')
    from PIL import ImageDraw
    art = Image.new('RGBA', (144, 144), (0, 0, 0, 0))
    ImageDraw.Draw(art).ellipse([52, 52, 92, 92], fill=(255, 255, 255, 255))

    out = np.asarray(engine.render(art, st.engine_style(), frame=st.engine_frame())).astype(int)
    plate = out[20, 20][:3]
    assert np.abs(plate - np.array(st.plate)).max() <= 1
    # the accent dot sits at (0.855, 0.145) of the tile
    dot = out[int(0.145 * 144), int(0.855 * 144)][:3]
    assert np.abs(dot - np.array(st.accent)).max() <= 2
    # the glyph is ink
    ink = out[72, 72][:3]
    assert np.abs(ink - np.array(st.ink)).max() <= 1
