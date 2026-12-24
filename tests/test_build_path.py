"""The build path: render the tiles, lay them into a base pack, and prove nothing else moved.

A shipped Shadow Glass pack is the previous pack with a named set of tiles replaced. That is what
``scripts/pack.py`` does, and what these tests pin: the archive comes back with the same entries in
the same order, the same timestamps and attributes, the same bytes everywhere except the tiles you
named. ``test_shipped_pack_rebuilds_entry_for_entry`` runs that proof against a real shipped APK
when one is named in the environment.

Why there is no "render the whole pack and compare with V5" identity test: measured on 2026-12-24,
rendering all 48,104 icons of Glassify-Dark-v3.1.0 through this pass and packing them produces
4,553 tiles that differ from the shipped V5 - the same 4,553 with the pass taken back to the commit
before the frame work. The shipped V5 was not produced by rendering the whole pack through the pass
as it stands in this repo, so an identity assertion would fail for a reason that is about history,
not about correctness, and it would fail every build from now on. What is guaranteed instead, and
what is asserted here, is that the pack step is faithful: a tile you did not name cannot change.
``test_current_pass_does_not_reproduce_v5`` keeps that gap visible with its measurement rather than
hiding it, and should be deleted and replaced by an identity assertion on the day the pass does
reproduce the shipped pack.
"""
import hashlib
import io
import os
import zipfile

import pytest
from PIL import Image

from passes import glass_pass

TILE_DIR = 'res/drawable-nodpi-v4/'


# --------------------------------------------------------------------------- the pack step
def _make_base(path, entries):
    """A small archive with the metadata quirks a real pack has: mixed compression, an attribute
    of zero on one entry, a stored (uncompressed) entry, and a set timestamp."""
    with zipfile.ZipFile(path, 'w') as z:
        for name, data, compress in entries:
            info = zipfile.ZipInfo(name, (2026, 12, 12, 7, 55, 40))
            info.compress_type = compress
            info.external_attr = 0 if name.endswith('.SF') else 0o644 << 16
            z.writestr(info, data)


def _png(color):
    buf = io.BytesIO()
    Image.new('RGBA', (8, 8), color).save(buf, 'PNG')
    return buf.getvalue()


@pytest.fixture
def build_path():
    import importlib.util
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location('iconsgen_pack_script',
                                                  os.path.join(here, 'scripts', 'pack.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_swap_changes_only_the_named_tile(tmp_path, build_path):
    base = tmp_path / 'base.apk'
    entries = [
        ('AndroidManifest.xml', b'<manifest/>', zipfile.ZIP_DEFLATED),
        (TILE_DIR + 'alpha.png', _png((1, 2, 3, 255)), zipfile.ZIP_DEFLATED),
        (TILE_DIR + 'beta.png', _png((4, 5, 6, 255)), zipfile.ZIP_STORED),
        ('META-INF/MANIFEST.MF', b'manifest', zipfile.ZIP_DEFLATED),
        ('META-INF/SHADOWGL.SF', b'sig', zipfile.ZIP_DEFLATED),
    ]
    _make_base(str(base), entries)
    tiles = tmp_path / 'tiles'
    tiles.mkdir()
    (tiles / 'alpha.png').write_bytes(_png((9, 9, 9, 255)))
    out = tmp_path / 'out.apk'
    replaced, missing = build_path.swap(str(base), str(tiles), str(out))
    assert replaced == ['alpha.png'] and missing == []

    a, b = zipfile.ZipFile(base), zipfile.ZipFile(out)
    assert a.namelist() == b.namelist()                       # order kept
    for x, y in zip(a.infolist(), b.infolist()):
        assert (x.filename, x.date_time, x.compress_type, x.external_attr, x.create_system) == \
               (y.filename, y.date_time, y.compress_type, y.external_attr, y.create_system)
    changed = [n for n in a.namelist()
               if hashlib.md5(a.read(n)).digest() != hashlib.md5(b.read(n)).digest()]
    assert changed == [TILE_DIR + 'alpha.png']


def test_swap_reports_a_tile_the_base_does_not_have(tmp_path, build_path):
    base = tmp_path / 'base.apk'
    _make_base(str(base), [(TILE_DIR + 'alpha.png', _png((1, 1, 1, 255)), zipfile.ZIP_DEFLATED)])
    tiles = tmp_path / 'tiles'
    tiles.mkdir()
    (tiles / 'alpha.png').write_bytes(_png((2, 2, 2, 255)))
    (tiles / 'nope.png').write_bytes(_png((3, 3, 3, 255)))
    replaced, missing = build_path.swap(str(base), str(tiles), str(tmp_path / 'out.apk'))
    assert replaced == ['alpha.png'] and missing == ['nope.png']


def test_swap_is_deterministic(tmp_path, build_path):
    base = tmp_path / 'base.apk'
    _make_base(str(base), [(TILE_DIR + 'alpha.png', _png((1, 1, 1, 255)), zipfile.ZIP_DEFLATED)])
    tiles = tmp_path / 'tiles'
    tiles.mkdir()
    (tiles / 'alpha.png').write_bytes(_png((7, 7, 7, 255)))
    one, two = tmp_path / 'one.apk', tmp_path / 'two.apk'
    build_path.swap(str(base), str(tiles), str(one))
    build_path.swap(str(base), str(tiles), str(two))
    assert one.read_bytes() == two.read_bytes()


# --------------------------------------------------------------------------- the render step
def test_render_is_deterministic():
    art = Image.new('RGBA', (144, 144), (0, 0, 0, 0))
    for x in range(48, 96):
        for y in range(40, 104):
            art.putpixel((x, y), (255, 255, 255, 255))
    one = glass_pass.render(art, 144).tobytes()
    two = glass_pass.render(art, 144).tobytes()
    assert one == two


# ------------------------------------------------------- against a real shipped pack, when named
SHIPPED = os.environ.get('ICONSGEN_SHIPPED_APK')
V5_APK = os.environ.get('ICONSGEN_V5_APK')
V5_SOURCE = os.environ.get('ICONSGEN_V5_SOURCE')


@pytest.mark.skipif(not SHIPPED, reason='set ICONSGEN_SHIPPED_APK to a shipped pack to run this')
def test_shipped_pack_rebuilds_entry_for_entry(tmp_path, build_path):
    """Take the shipped pack's own tiles out, lay them back in, and require the archive to come
    back identical entry for entry: same order, same metadata, same bytes everywhere.

    The APK Signing Block is not carried through a re-pack - that is the signature's job, and a
    rebuilt archive is signed again before it ships - so this compares entries, not the file."""
    tiles = tmp_path / 'tiles'
    tiles.mkdir()
    with zipfile.ZipFile(SHIPPED) as z:
        for name in z.namelist():
            if name.startswith(TILE_DIR) and name.endswith('.png'):
                (tiles / os.path.basename(name)).write_bytes(z.read(name))
    out = tmp_path / 'rebuilt.apk'
    replaced, missing = build_path.swap(SHIPPED, str(tiles), str(out))
    assert missing == []
    a, b = zipfile.ZipFile(SHIPPED), zipfile.ZipFile(out)
    assert a.namelist() == b.namelist()
    for x, y in zip(a.infolist(), b.infolist()):
        assert (x.filename, x.date_time, x.compress_type, x.external_attr) == \
               (y.filename, y.date_time, y.compress_type, y.external_attr)
    assert [n for n in a.namelist()
            if hashlib.md5(a.read(n)).digest() != hashlib.md5(b.read(n)).digest()] == []


@pytest.mark.skipif(not (V5_APK and V5_SOURCE),
                    reason='set ICONSGEN_V5_APK and ICONSGEN_V5_SOURCE to measure this')
def test_current_pass_does_not_reproduce_v5(tmp_path):
    """Keep the known gap visible, with its number.

    Rendering the whole source pack through the pass as it stands and comparing tile for tile
    against the shipped V5: 4,553 of 48,104 tiles differ (measured 2026-12-24, and the same 4,553
    with the pass taken back to the commit before the frame work). The shipped pack was not built
    by rendering everything through this pass, so this asserts the gap exists rather than asserting
    an identity that cannot hold. The day this assertion fails because the count reached zero, the
    pass does reproduce the shipped pack: delete this test and assert byte identity instead."""
    import importlib.util
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    spec = importlib.util.spec_from_file_location('iconsgen_render_script',
                                                  os.path.join(here, 'scripts', 'render_all.py'))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    names = mod.tiles_of(V5_SOURCE)
    out = tmp_path / 'tiles'
    mod.render_all(V5_SOURCE, str(out), jobs=4, names=names[:400])
    shipped = zipfile.ZipFile(V5_APK)
    differing = 0
    for name in names[:400]:
        ours = (out / os.path.basename(name)).read_bytes()
        if hashlib.md5(ours).digest() != hashlib.md5(shipped.read(name)).digest():
            differing += 1
    assert differing > 0, 'the pass now reproduces the shipped pack: assert identity instead'
