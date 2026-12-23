"""Check that real artwork renders in exactly the colours the style declares.

    python3 scripts/style_tokens_check.py <style> <artwork-dir> [count]

Preflight uses this: a style that reaches some icons and not others is a style whose tokens are
not what it says they are. It needs the pack engine that lives beside the pack build.
"""
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from iconsgen import gates  # noqa: E402


def main(style, art, count=8):
    files = sorted(f for f in os.listdir(art) if f.endswith('.png'))
    random.seed(7)
    picks = [os.path.join(art, f) for f in random.sample(files, min(count, len(files)))]
    ok, msg = gates.gate_style_tokens(style, picks)
    print(('OK  ' if ok else 'FAIL') + ' style-tokens: ' + msg)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2],
                  int(sys.argv[3]) if len(sys.argv) > 3 else 8))
