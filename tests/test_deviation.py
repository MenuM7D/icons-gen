"""Negative tests for the deviation gate.

Each `bad-*` fixture is a tile that shipped and was wrong. The gate must fail on it, and name the
finding: a gate that passes a tile we know is broken is not a gate. Each `good-*` fixture is a tile
from the corrected pack and must pass, so the gate cannot be made to pass by failing everything.

Where the fixtures came from is in tests/fixtures/deviation/README.md.
"""
import glob
import os

import pytest

from iconsgen import deviation as dev

HERE = os.path.join(os.path.dirname(__file__), 'fixtures', 'deviation')
PLATE = dev.load_plate()      # the plate recorded from the shipped pack: these are a handful of
                              # tiles, too few to have a median plate of their own


def rows(pattern):
    out = []
    for path in sorted(glob.glob(os.path.join(HERE, pattern))):
        with open(path, 'rb') as f:
            out += dev.measure_pairs([(os.path.basename(path), f.read())], PLATE)
    return out


def findings(pattern):
    got = rows(pattern)
    ok, lines = dev.check(got, {}, reference=dev.load_reference())
    return ok, [l for l in lines[1:]]


@pytest.mark.parametrize('name', ['bad-v3-dfast-clipped.png', 'bad-v3-instinct-patch.png',
                                  'bad-v2-192px.png'])
def test_a_known_bad_tile_fails_the_gate(name):
    with open(os.path.join(HERE, name), 'rb') as f:
        got = dev.measure_pairs([(name, f.read())], PLATE)
    ok, lines = dev.check(got, {}, reference=dev.load_reference())
    assert not ok, '%s passed the deviation gate; a gate that passes a broken tile is broken' % name
    assert any(name in l for l in lines), 'the finding does not name %s: %s' % (name, lines)


def test_the_192px_tile_is_named_for_its_size():
    with open(os.path.join(HERE, 'bad-v2-192px.png'), 'rb') as f:
        got = dev.measure_pairs([('bad-v2-192px.png', f.read())], PLATE)
    ok, lines = dev.check(got, {}, reference=dev.load_reference())
    assert any('size 192x192' in l for l in lines), lines


def test_the_andcode_frame_is_caught():
    """V4's andcode carried the source's bright halo as a faint rounded-rectangle frame round its
    mark. Against the pack's median plate that frame is two faint straight edges facing each other
    across the mark; the pack's own clean tiles produce no such pair at all."""
    with open(os.path.join(HERE, 'bad-v4-andcode-frame.png'), 'rb') as f:
        got = dev.measure_pairs([('bad-v4-andcode-frame.png', f.read())], PLATE)
    assert got[0]['frame'] >= dev.FRAME_MIN
    ok, lines = dev.check(got, {}, reference=dev.load_reference())
    assert not ok, 'the frame fixture passed: the rectangle detector is not enforcing'
    assert any('cut rectangle' in l for l in lines), lines


def test_a_solid_mark_is_not_a_frame():
    """A mark that is a filled square has a rectangular outline too. The rule must not read it as
    a frame: its edge is the mark's own, and it stands on ink rather than alone in the plate."""
    with open(os.path.join(HERE, 'good-v5-solid.png'), 'rb') as f:
        got = dev.measure_pairs([('good-v5-solid.png', f.read())], PLATE)
    assert got[0]['frame'] == 0.0, 'a solid square mark was read as a frame: %s' % (got[0],)


def test_the_recorded_plate_is_the_shipped_pack():
    """The plate the small sets are measured against has to be the one the pack itself has, or
    every finding it makes is about the wrong pixels."""
    import numpy as np
    assert PLATE is not None, 'deviation-plate.png is missing; rebuild it with scripts/deviation_plate.py'
    lum, alpha = PLATE
    assert lum.shape == (dev.SIZE, dev.SIZE)
    inside = alpha > 0.30
    assert abs(float(np.median(alpha[inside])) - 0.40) < 0.01
    assert abs(float(np.median(lum[inside])) - 249.0) < 1.0


def test_a_small_pack_is_not_failed_by_the_release_exceptions():
    """The pack test builds three tiles and runs every gate. The release's exceptions name tiles a
    three-tile pack cannot contain, and that is not a defect in the pack."""
    rows = []
    for name in ('good-v5-andcode.png', 'good-v5-dfast.png', 'good-v5-nexora.png'):
        with open(os.path.join(HERE, name), 'rb') as f:
            rows += dev.measure_pairs([(name, f.read())], PLATE)
    exceptions, _ = dev.load_exceptions()
    ok, lines = dev.check(rows, exceptions)
    assert ok, lines


def test_the_byte_check_catches_a_claim_that_never_happened(tmp_path):
    """`bad-v3-nexora-unchanged.png` is a tile V3's notes said was fixed and which was byte-identical
    to V2's. The tile gate cannot see that; the release check must."""
    import json
    import shutil
    import subprocess
    import sys
    import zipfile

    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    prev = tmp_path / 'prev.apk'
    new = tmp_path / 'new.apk'
    with zipfile.ZipFile(prev, 'w') as z:
        z.write(os.path.join(HERE, 'bad-v3-nexora-unchanged.png'),
                'res/drawable-nodpi/' + 'm7d_nexora.png')
    with zipfile.ZipFile(new, 'w') as z:
        z.write(os.path.join(HERE, 'bad-v3-nexora-unchanged.png'),
                'res/drawable-nodpi/' + 'm7d_nexora.png')
    claim = tmp_path / 'changed.json'
    claim.write_text(json.dumps(['m7d_nexora.png']))
    p = subprocess.run([sys.executable, os.path.join(here, 'scripts', 'tile_diff.py'),
                        '--prev', str(prev), '--new', str(new), '--changed', str(claim)],
                       capture_output=True, text=True)
    assert p.returncode != 0, p.stdout
    assert 'byte-identical' in p.stdout, p.stdout


def test_the_instinct_patch_is_named_for_reaching_the_edge():
    with open(os.path.join(HERE, 'bad-v3-instinct-patch.png'), 'rb') as f:
        got = dev.measure_pairs([('bad-v3-instinct-patch.png', f.read())], PLATE)
    ok, lines = dev.check(got, {}, reference=dev.load_reference())
    assert any('plate edge' in l for l in lines), lines


@pytest.mark.parametrize('name', sorted(os.path.basename(p) for p in
                                        glob.glob(os.path.join(HERE, 'good-*.png'))))
def test_a_good_tile_passes(name):
    with open(os.path.join(HERE, name), 'rb') as f:
        got = dev.measure_pairs([(name, f.read())], PLATE)
    ok, lines = dev.check(got, {}, reference=dev.load_reference())
    assert ok, '%s is a tile from the corrected pack and must pass: %s' % (name, lines)
