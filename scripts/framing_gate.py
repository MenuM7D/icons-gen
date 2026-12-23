"""Fail when a rendered icon's mark no longer sits where its source put it.

    python3 scripts/framing_gate.py <style> <artwork-dir> [count]

Samples `count` source icons (default 24), renders each through the style, and compares the ink
bounding box and centre against the source's own mask. See docs/icon-design.md section 13.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from passes import engrave_pass  # noqa: E402

style = sys.argv[1] if len(sys.argv) > 1 else 'engrave-ink'
art = sys.argv[2]
count = int(sys.argv[3]) if len(sys.argv) > 3 else 24

files = sorted(f for f in os.listdir(art) if f.lower().endswith('.png'))
if not files:
    print('FAIL framing: no PNGs in %s' % art)
    sys.exit(1)
random.seed(11)
picks = [os.path.join(art, f) for f in random.sample(files, min(count, len(files)))]
ok, msg = engrave_pass.gate_framing(style, [(p, None) for p in picks])
print(('OK  ' if ok else 'FAIL') + ' framing: ' + msg)
sys.exit(0 if ok else 1)
