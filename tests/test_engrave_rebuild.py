import numpy as np
from PIL import Image

from iconsgen import engrave, rebuild


def _sample(tmp_path, name='src.png'):
    """A plain white glyph on transparency, like a pack icon."""
    im = Image.new('RGBA', (144, 144), (0, 0, 0, 0))
    from PIL import ImageDraw
    d = ImageDraw.Draw(im)
    d.rounded_rectangle([18, 30, 126, 114], radius=12, fill=(255, 255, 255, 255))
    d.ellipse([54, 54, 90, 90], fill=(0, 0, 0, 0))
    p = tmp_path / name
    im.save(p)
    return str(p)


def test_engrave_keeps_the_source_size(tmp_path):
    src = _sample(tmp_path)
    out = engrave.engrave(Image.open(src))
    assert out.size == (144, 144)
    a = np.asarray(out)
    assert (a[:, :, 3] > 0).mean() > 0.55          # the plate
    assert (a[:, :, :3].mean(2) > 120).mean() > 0.02  # the glyph is inked


def test_engrave_uses_the_style_data(tmp_path):
    src = _sample(tmp_path)
    a = np.asarray(engrave.engrave(Image.open(src), 'engraved'))
    b = np.asarray(engrave.engrave(Image.open(src), 'engraved-coarse'))
    assert not np.array_equal(a, b)


def test_rebuild_accepts_an_identical_copy(tmp_path):
    import shutil
    src = _sample(tmp_path)
    apk = tmp_path / 'a.apk'
    import zipfile
    with zipfile.ZipFile(apk, 'w', zipfile.ZIP_STORED) as z:
        z.write(src, 'res/drawable-nodpi-v4/src.png')
        z.writestr('resources.arsc', b'0' * 64)
        z.writestr('AndroidManifest.xml', b'1' * 64)
    shutil.copyfile(apk, tmp_path / 'b.apk')
    checks = dict((n, ok) for n, ok, _ in rebuild.structure(str(apk), str(tmp_path / 'b.apk')))
    assert checks['order'] and checks['metadata'] and checks['arsc-stored']


def test_rebuild_flags_a_compressed_arsc(tmp_path):
    import zipfile
    a = tmp_path / 'a.apk'
    b = tmp_path / 'b.apk'
    with zipfile.ZipFile(a, 'w', zipfile.ZIP_STORED) as z:
        z.writestr('resources.arsc', b'0' * 512)
        z.writestr('AndroidManifest.xml', b'1' * 64)
    with zipfile.ZipFile(b, 'w', zipfile.ZIP_DEFLATED) as z:
        z.writestr('resources.arsc', b'0' * 512)
        z.writestr('AndroidManifest.xml', b'1' * 64)
    checks = dict((n, ok) for n, ok, _ in rebuild.structure(str(a), str(b)))
    assert not checks['arsc-stored']
    assert not checks['metadata']
