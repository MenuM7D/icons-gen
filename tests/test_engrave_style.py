"""The engraving style: measured palette, the cut edge, and the engraver's cut through the glyph."""
import numpy as np
import pytest
from PIL import Image

from iconsgen import style as S
from passes import engrave_pass as E


def test_both_variants_are_valid_and_keep_the_measured_contrast():
    for name in ('engrave', 'engrave-ink'):
        st = S.get(name)
        assert st.ink_contrast == pytest.approx(16.35, abs=0.05)
        assert st.ink_contrast >= S.MIN_CONTRAST


def test_the_palette_is_the_wallpapers_own_two_bins():
    st = S.get('engrave')
    assert st.ink == (0x08, 0x08, 0x08)
    assert st.plate == (0xE8, 0xE8, 0xE8)
    assert S.get('engrave-ink').plate == st.ink
    assert S.get('engrave-ink').ink == st.plate


def test_the_hatch_keeps_the_print_angle_and_a_legible_spacing():
    st = S.get('engrave')
    assert st.hatch_angle == 132.0          # the angle measured on the wallpaper
    # 0.018 of the canvas is the print's own spacing; at 120 px that is 2.2 px, under the
    # 2 px gap rule in docs section 6, so the token stays above it at drawer size
    assert st.hatch_period * 120 >= 4.0
    assert st.hatch_width < st.hatch_period


def test_a_style_cannot_declare_half_a_hatch():
    with pytest.raises(S.StyleError):
        S.Style(name='half', version='1', plate=(0xE8, 0xE8, 0xE8), plate_alpha=255,
                ink=(0x08, 0x08, 0x08), tile_radius=0.2, frame_color=(0x08, 0x08, 0x08),
                hatch_period=0.042).validate()


def test_the_edge_is_cut_and_not_a_clean_rectangle():
    st = S.get('engrave')
    size = 256
    cut = E.cut_coverage(size, st.tile_radius, st.edge_rough)
    clean = E.cut_coverage(size, st.tile_radius, 0.0)
    differ = np.abs(cut - clean) > 0.5
    assert differ.mean() > 0.002            # a real, visible bite out of the ideal path
    assert differ.mean() < 0.08             # but still a tile, not a blob


def test_the_glyph_is_cut_through_where_it_is_thick():
    st = S.get('engrave')
    size = 512
    im = np.asarray(E.render('messages', st, size))
    ink = np.all(im[:, :, :3] == np.array(st.ink), axis=2)
    paper = np.all(im[:, :, :3] == np.array(st.plate), axis=2)
    centre = slice(size // 4, 3 * size // 4)
    assert ink[centre, centre].mean() > 0.05
    # paper inside the glyph's own box can only come from the cut, never from the plate
    box = im[centre, centre]
    assert np.all(box[:, :, :3] == np.array(st.plate), axis=2).mean() > 0.001


def test_the_render_is_identical_every_time():
    st = S.get('engrave')
    a = np.asarray(E.render('clock', st, 256))
    b = np.asarray(E.render('clock', st, 256))
    assert np.array_equal(a, b)


def test_the_tile_is_opaque_inside_and_transparent_outside():
    st = S.get('engrave')
    im = np.asarray(E.render('phone', st, 256))
    alpha = im[:, :, 3]
    assert alpha[128, 128] == 255
    assert alpha[0, 0] == 0                 # the cut bites the corner, so it is not a filled square


# --- real artwork ---------------------------------------------------------------------------

REAL = '/tmp/real/whatsapp.png'


@pytest.mark.skipif(not __import__('os').path.exists(REAL), reason='no source icon on this machine')
def test_a_real_source_icon_keeps_its_mark():
    st = S.get('engrave')
    im = E.render_art(Image.open(REAL), st, 256)
    a = np.asarray(im)
    ink = np.all(a[:, :, :3] == np.array(st.ink), axis=2) & (a[:, :, 3] > 200)
    paper = np.all(a[:, :, :3] == np.array(st.plate), axis=2) & (a[:, :, 3] > 200)
    assert ink.mean() > 0.02          # the mark is there
    assert paper.mean() > 0.10        # on a plate, not on nothing
    assert a[0, 0, 3] == 0            # and the corner is cut away


@pytest.mark.skipif(not __import__('os').path.exists(REAL), reason='no source icon on this machine')
def test_every_treatment_renders_and_stays_inside_the_tile():
    for name in ('engrave-bare', 'engrave-hatch', 'engrave-tonal', 'engrave-torn'):
        st = S.get(name)
        a = np.asarray(E.render_art(Image.open(REAL), st, 200))
        assert a[:, :, 3].max() > 200, name
        if st.plate_mode == 'none':
            assert a[2, 2, 3] == 0, name     # no plate, so no corner
        else:
            assert a[100, 100, 3] > 200, name


def test_a_knockout_mark_needs_a_plate():
    with pytest.raises(S.StyleError):
        S.Style(name='bad', version='1', plate=(0xE8, 0xE8, 0xE8), plate_alpha=255,
                ink=(0x08, 0x08, 0x08), tile_radius=0.2, frame_color=(0x08, 0x08, 0x08),
                plate_mode='none', mark='knockout').validate()
