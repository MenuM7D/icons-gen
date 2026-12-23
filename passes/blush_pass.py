"""Blush style through the same engine: pale plate, dark ink, crimson dot."""
import os, sys, time
import numpy as np
from PIL import Image
sys.path.insert(0, '/workspace/glassify')
import engine
import pal_pass
sys.path.insert(0, '/workspace/icons-gen')
from iconsgen import style as S

SRC = '/downloads/work/apk/res/drawable-nodpi-v4'
NEW = '/downloads/work/final_blush'
PROG = '/downloads/work/blush_progress.txt'

# one source of truth: the style lives in icons-gen/iconsgen/style.py
STYLE = S.get('blush')
ST = STYLE.engine_style()
FRAME_B = STYLE.engine_frame()


def one(src, dst):
    im = Image.open(src)
    out = engine.render(im, ST, frame=FRAME_B)
    a = np.asarray(out).astype(np.float32)
    a[:, :, 3] = np.clip(a[:, :, 3] * (STYLE.plate_alpha / 255.0), 0, 255)
    data, _k = pal_pass.to_pal(Image.fromarray(a.astype(np.uint8), 'RGBA'))
    with open(dst, 'wb') as f:
        f.write(data)
    return True


def main(budget):
    os.makedirs(NEW, exist_ok=True)
    files = sorted(os.listdir(SRC))
    done = set(open(PROG).read().split()) if os.path.exists(PROG) else set()
    todo = [f for f in files if f not in done and not os.path.exists(os.path.join(NEW, f))]
    t0 = time.time()
    n = 0
    with open(PROG, 'a') as out:
        for f in todo:
            if time.time() - t0 > budget:
                break
            one(os.path.join(SRC, f), os.path.join(NEW, f))
            out.write(f + '\n')
            n += 1
            if n % 500 == 0:
                out.flush()
    print('rendered %d, remaining %d, %.1fs' % (n, len(todo) - n, time.time() - t0))


if __name__ == '__main__':
    main(float(sys.argv[1]) if len(sys.argv) > 1 else 100)
