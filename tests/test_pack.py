"""Pack-level tests. The APK tests need an Android SDK and are skipped without one."""
import os
import shutil
import subprocess

import pytest

from iconsgen import pack, gates


def sdk_available():
    try:
        pack.find_tool('aapt2')
        pack.find_android_jar()
        return True
    except Exception:
        return False


needs_sdk = pytest.mark.skipif(not sdk_available(), reason='Android SDK not available')


def test_set_writes_one_png_per_glyph(tmp_path):
    written = pack.build_set(str(tmp_path), ['phone', 'clock'], 'engraved', 144)
    assert [n for n, _ in written] == ['phone', 'clock']
    for _, path in written:
        assert os.path.getsize(path) > 200


@needs_sdk
def test_pack_builds_and_passes_every_gate(tmp_path):
    ks = str(tmp_path / 'test.jks')
    subprocess.run(['keytool', '-genkeypair', '-keystore', ks, '-alias', 'iconsgen',
                    '-storepass', 'testpass', '-keypass', 'testpass',
                    '-dname', 'CN=icons-gen test', '-keyalg', 'RSA', '-keysize', '2048',
                    '-validity', '1000'], check=True, capture_output=True)
    apk = str(tmp_path / 'pack.apk')
    facts = pack.build_pack(apk, ['phone', 'clock', 'maps'], package='dev.iconsgen.test',
                            keystore=ks, ks_pass='testpass', key_alias='iconsgen',
                            workdir=str(tmp_path / 'work'))
    assert facts['icons'] == 3
    results = dict(gates.run_all(apk, ['phone', 'clock', 'maps'], 'dev.iconsgen.test'))
    for name, (ok, msg) in results.items():
        assert ok, '%s: %s' % (name, msg)


@needs_sdk
def test_alignment_gate_catches_an_unaligned_apk(tmp_path):
    """The gate must fail on the thing that broke a release: an unaligned zip."""
    import zipfile
    apk = str(tmp_path / 'bad.apk')
    with zipfile.ZipFile(apk, 'w') as z:
        z.writestr('AndroidManifest.xml', b'x' * 33)
        z.writestr('resources.arsc', b'y' * 17)
    ok, msg = gates.gate_alignment(apk)
    assert not ok, msg
