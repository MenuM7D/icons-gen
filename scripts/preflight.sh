#!/bin/bash
# Preflight: everything that must hold before a pack build is worth starting.
# Usage: scripts/preflight.sh [style] [artwork-dir]
set -e
STYLE=${1:-blush}
ART=${2:-}
cd "$(dirname "$0")/.."

echo "== unit tests"
python -m pytest -q

echo "== style $STYLE"
python -m iconsgen.cli style check "$STYLE"

if [ -n "$ART" ]; then
  echo "== framing gate"
  python3 scripts/framing_gate.py "$STYLE" "$ART" 24

  echo "== preview"
  python -m iconsgen.cli style preview "$STYLE" --src "$ART" --count 8 -o /tmp/preflight-preview.png
  echo "== style tokens on real artwork"
  python - "$STYLE" "$ART" <<'PY'
import sys, os, random
from iconsgen import gates
style, art = sys.argv[1], sys.argv[2]
files = sorted(f for f in os.listdir(art) if f.endswith('.png'))
random.seed(7)
picks = [os.path.join(art, f) for f in random.sample(files, min(8, len(files)))]
ok, msg = gates.gate_style_tokens(style, picks)
print(('OK  ' if ok else 'FAIL') + ' style-tokens: ' + msg)
sys.exit(0 if ok else 1)
PY
fi

echo "preflight passed"
