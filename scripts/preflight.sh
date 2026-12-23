#!/bin/bash
# Preflight: everything that must hold before a pack build is worth starting.
# Usage: scripts/preflight.sh [style] [artwork-dir]
#
# The style comes from the styles/ registry, the fit is the shape that style draws in, and the
# gates below check both: the registry loads, every shipped fit is a shape a mark can live in,
# the style only claims fits it is right for, and the mark keeps its framing inside them.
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

echo "preflight passed"
