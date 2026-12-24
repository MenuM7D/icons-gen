#!/bin/bash
# Preflight: everything that must hold before a pack is worth building, and everything a built
# pack must pass before it ships. Usage: scripts/preflight.sh [style] [artwork-dir]
#
# The style comes from the styles/ registry, the fit is the shape that style draws in, and the
# gates below check both: the registry loads, every shipped fit is a shape a mark can live in,
# the style only claims fits it is right for, and the mark keeps its framing inside them.
#
# Then it builds a small pack from the registry and runs the five ship gates on it - signature,
# alignment, resource table, manifest and deviation - so a pack that would be refused at release
# time is refused here first. The deviation gate carries the frame rule (FRAME_MIN 20): a tile
# that paints a faint straight edge round its mark fails.
#
# Building a pack needs an Android SDK. If there is none, preflight stops and says so rather than
# quietly passing without the pack gates; set ICONSGEN_ALLOW_NO_SDK=1 for a style-only run.
set -e
STYLE=${1:-blush}
ART=${2:-}
cd "$(dirname "$0")/.."

echo "== unit tests"
python -m pytest -q

echo "== styles registry"
python -m iconsgen.cli styles

echo "== my-styles: every icon rebuilds from its own folder"
python scripts/my_styles_check.py

echo "== fits and the style's fit"
python scripts/fits_gate.py "$STYLE"

echo "== style $STYLE"
python -m iconsgen.cli style check "$STYLE"

if [ -n "$ART" ]; then
  echo "== framing gate"
  python3 scripts/framing_gate.py "$STYLE" "$ART" 24

  echo "== preview"
  python -m iconsgen.cli style preview "$STYLE" --src "$ART" --count 8 -o /tmp/preflight-preview.png

  echo "== style tokens on real artwork"
  python scripts/style_tokens_check.py "$STYLE" "$ART"
fi

echo "== pack gates on a built pack"
if ! python3 -c "import sys; sys.path.insert(0, 'scripts'); from iconsgen.pack import find_tool; find_tool('aapt2')" 2>/dev/null; then
  if [ "${ICONSGEN_ALLOW_NO_SDK:-0}" = "1" ]; then
    echo "   SKIPPED: no Android SDK, ICONSGEN_ALLOW_NO_SDK=1"
  else
    echo "   FAIL: no Android SDK, so the pack gates cannot run." >&2
    echo "   Set ANDROID_HOME to an SDK with build-tools and a platform." >&2
    exit 1
  fi
else
  KS=${KS:-/tmp/preflight.jks}
  if [ ! -f "$KS" ]; then
    keytool -genkeypair -keystore "$KS" -alias iconsgen -storepass testpass \
      -keypass testpass -dname "CN=icons-gen preflight" -keyalg RSA -keysize 2048 -validity 1000
  fi
  python -m iconsgen.cli pack /tmp/preflight-pack.apk --package dev.iconsgen.preflight \
    --label "icons-gen preflight" --keystore "$KS" --ks-pass testpass --key-alias iconsgen
  echo "-- signature, alignment, resource table, manifest, deviation"
  python -m iconsgen.cli gate /tmp/preflight-pack.apk --package dev.iconsgen.preflight
  echo "-- deviation gate on its own (structural rules: a 16-tile pack has no plate of its own)"
  python scripts/deviation_gate.py /tmp/preflight-pack.apk

  echo "-- the frame rule, against the plate recorded from the shipped pack"
  rm -rf /tmp/preflight-good /tmp/preflight-bad
  mkdir -p /tmp/preflight-good /tmp/preflight-bad
  cp tests/fixtures/deviation/good-*.png /tmp/preflight-good/
  cp tests/fixtures/deviation/bad-v4-andcode-frame.png /tmp/preflight-bad/
  python scripts/deviation_gate.py --plate /tmp/preflight-good
  if python scripts/deviation_gate.py --plate /tmp/preflight-bad; then
    echo "   FAIL: the known-bad frame tile passed the gate" >&2
    exit 1
  else
    echo "   the known-bad frame tile fails the gate, as it must"
  fi

  echo "-- the build path: the pack step gives the base back, entry for entry"
  rm -rf /tmp/preflight-tiles && mkdir -p /tmp/preflight-tiles
  python scripts/pack.py --base /tmp/preflight-pack.apk --tiles /tmp/preflight-tiles \
    --out /tmp/preflight-rebuilt.apk
  python - <<'STEPCHK'
import hashlib, zipfile
a = zipfile.ZipFile('/tmp/preflight-pack.apk')
b = zipfile.ZipFile('/tmp/preflight-rebuilt.apk')
assert a.namelist() == b.namelist(), 'the pack step changed the entry list'
diff = [n for n in a.namelist()
        if hashlib.md5(a.read(n)).digest() != hashlib.md5(b.read(n)).digest()]
assert not diff, diff
print('   %d entries, none moved' % len(a.namelist()))
STEPCHK
fi

echo "preflight passed"
