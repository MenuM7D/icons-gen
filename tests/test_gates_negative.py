"""Every gate must fail when it should. A gate that only ever passes is a
comment with extra steps."""
import os
import subprocess
import zipfile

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


@pytest.fixture(scope='module')
def built(tmp_path_factory):
    d = tmp_path_factory.mktemp('gate')
    ks = str(d / 'k.jks')
    subprocess.run(['keytool', '-genkeypair', '-keystore', ks, '-alias', 'iconsgen',
                    '-storepass', 'testpass', '-keypass', 'testpass',
                    '-dname', 'CN=gate test', '-keyalg', 'RSA', '-keysize', '2048',
                    '-validity', '1000'], check=True, capture_output=True)
    apk = str(d / 'pack.apk')
    pack.build_pack(apk, ['phone', 'clock'], package='dev.iconsgen.gatetest',
                    keystore=ks, ks_pass='testpass', key_alias='iconsgen',
                    workdir=str(d / 'work'))
    return apk


@needs_sdk
def test_signature_gate_passes_on_a_signed_pack(built):
    ok, msg = gates.gate_signature(built)
    assert ok, msg


@needs_sdk
def test_signature_gate_fails_on_an_unsigned_pack(built, tmp_path):
    unsigned = str(tmp_path / 'unsigned.apk')
    with zipfile.ZipFile(built) as src, zipfile.ZipFile(unsigned, 'w') as out:
        for zi in src.infolist():
            out.writestr(zi, src.read(zi.filename), compress_type=zi.compress_type)
    ok, msg = gates.gate_signature(unsigned)
    assert not ok, msg


@needs_sdk
def test_alignment_gate_fails_on_an_unaligned_zip(tmp_path):
    bad = str(tmp_path / 'bad.apk')
    with zipfile.ZipFile(bad, 'w') as z:
        z.writestr('AndroidManifest.xml', b'x' * 33)
        z.writestr('resources.arsc', b'y' * 17)
    ok, msg = gates.gate_alignment(bad)
    assert not ok, msg


@needs_sdk
def test_resource_table_gate_fails_on_a_name_that_is_not_registered(built):
    ok, msg = gates.gate_resource_table(built, ['phone', 'clock'], )
    assert ok, msg
    ok, msg = gates.gate_resource_table(built, ['phone', 'not_a_drawable'])
    assert not ok, msg


@needs_sdk
def test_manifest_gate_fails_on_the_wrong_package(built):
    ok, _ = gates.gate_manifest(built, 'dev.iconsgen.gatetest')
    assert ok
    ok, _ = gates.gate_manifest(built, 'com.example.wrong')
    assert not ok
